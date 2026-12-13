"""Pruebas nuevas: cuota, bloqueo, espacio y timeout; sin laboratorio."""
import importlib.util
import json
import os
from pathlib import Path
import sqlite3
import sys
import tempfile
import unittest
from unittest.mock import patch
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "captura"))
from particiones_extremo import Particiones
spec = importlib.util.spec_from_file_location("lim", ROOT / "operacion/cotejo_acotado.py")
lim = importlib.util.module_from_spec(spec); spec.loader.exec_module(lim)

class Cotas(unittest.TestCase):
    def test_sqlite_agota_cota_y_conserva_parcial(self):
        with tempfile.TemporaryDirectory() as d:
            with patch.dict(os.environ, CF_SQLITE_MAX_BYTES=str(65536)):
                with self.assertRaises(sqlite3.Error):
                    with Particiones(d) as p:
                        p.db.execute("CREATE TABLE grande (dato BLOB)")
                        for _ in range(100):
                            p.db.execute("INSERT INTO grande VALUES (?)", (b"x"*8192,))
            dbs = list(Path(d).glob("*/particiones.sqlite"))
            self.assertEqual(len(dbs), 1)
            self.assertLessEqual(dbs[0].stat().st_size, 65536)
            self.assertLessEqual(sum(f.stat().st_size for f in Path(d).rglob("*") if f.is_file()), 3*65536)

    def test_candado_rechaza_segundo_proceso(self):
        import fcntl
        with tempfile.TemporaryDirectory() as d, lim.LOCK.open("rb") as f:
            fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
            rc = lim.ejecutar(d, 196608, 0, Path(d)/"log", [sys.executable, "-c", "raise RuntimeError()"])
            self.assertEqual(rc, 75)
            self.assertEqual(list(Path(d).iterdir()), [])

    def test_umbral_de_espacio_antes_y_despues(self):
        import collections
        U = collections.namedtuple("U", "total used free")
        with tempfile.TemporaryDirectory() as d:
            for free, esperado in [(196617,74),(196618,0)]:
                with patch.object(lim.shutil,"disk_usage",return_value=U(999999,0,free)), patch.object(lim.subprocess,"run") as r:
                    r.return_value.returncode=0
                    self.assertEqual(lim.ejecutar(d,196608,10,Path(d)/"log",[sys.executable,"nunca"]),esperado)
                    self.assertEqual(r.called, esperado==0)

    def test_timeout_se_conserva_como_124(self):
        import subprocess
        with tempfile.TemporaryDirectory() as d:
            with patch.object(lim.subprocess,"run",side_effect=subprocess.TimeoutExpired("tecnico",1800)):
                self.assertEqual(lim.ejecutar(d,196608,0,Path(d)/"log",["nunca"]),124)
            self.assertEqual(json.loads((Path(d)/"log").read_text())["rc"],124)
