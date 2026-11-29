#!/usr/bin/env python3
"""Genera una nueva capa de referencias vigentes desde las entradas publicadas; conserva las anteriores.

    python -X utf8 operacion/generar_referencias_c10.py --salida evidencias/bloque4/referencias-prolongadas-v2-vigentes

La carpeta de salida debe estar vacía. No accede al laboratorio ni modifica fuentes.
"""
from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

from reproducir_dictamen import ESPERADAS, REPO

BASE = REPO / "evidencias" / "bloque1" / "entradas-r4"
COMPLEMENTOS = [REPO / "evidencias" / "bloque1" / x for x in
                ("suricata-r5", "suricata-r6", "suricata-r7")] + [
                    REPO / "evidencias" / "bloque3" / "deduplicacion"]
REFERENCIAS = ("criterios-revisados.json", "resultado-global.json", "dictamen-casos.json")
CODIGO = ("operacion/revisar_criterios.py", "operacion/estado_global.py",
          "operacion/dictamen_casos.py", "operacion/suricata_stats.py",
          "operacion/generar_referencias_c10.py", "operacion/criterios_prolongados.py",
          "operacion/vigia_v2.py", "captura/archivar_v2.py", "operacion/reproducir_dictamen.py")


def sha(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for trozo in iter(lambda: f.read(1024 * 1024), b""):
            h.update(trozo)
    return h.hexdigest()


def ficha(path: Path) -> dict:
    return {"ruta": path.relative_to(REPO).as_posix(), "sha256": sha(path), "bytes": path.stat().st_size}


def entradas(carpeta: Path) -> list[Path]:
    return sorted(p for sub in ("pruebas", "capturas")
                  for p in (carpeta / sub).rglob("*") if p.is_file())


def ejecutar(args: list[str]) -> None:
    r = subprocess.run([sys.executable, "-I", "-X", "utf8", *args],
                       capture_output=True, text=True, encoding="utf-8", errors="replace")
    if r.returncode:
        raise RuntimeError("%s: rc=%s\n%s\n%s" % (args[0], r.returncode, r.stdout, r.stderr))


def generar(salida: Path) -> dict:
    if salida.exists() and any(salida.iterdir()):
        raise FileExistsError("la carpeta de referencias debe estar vacía: " + str(salida))
    salida.mkdir(parents=True, exist_ok=True)
    version = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=REPO, text=True).strip()
    manifiesto = {
        "esquema": 1, "tipo": "reevaluacion_criterios_prolongados_desde_entradas_publicadas",
        "generado_utc": dt.datetime.now(dt.timezone.utc).isoformat(),
        "codigo_commit": version, "codigo": [ficha(REPO / p) for p in CODIGO],
        "orden_capas": ["evidencias/bloque1/entradas-r4", *
                         [c.relative_to(REPO).as_posix() for c in COMPLEMENTOS]],
        "ejecuciones": {},
        "nota": ("Referencias de la revisión vigente; no sustituyen ni modifican las referencias "
                 "históricas de r4/r5/r6/r7/B3. generado_utc varía al repetir; se comparan "
                 "campos de dictamen, criterios y casos."),
    }
    for identificador in ESPERADAS:
        origen = BASE / identificador
        capas = [origen, *[c / identificador for c in COMPLEMENTOS]]
        fuentes = [p for capa in capas for p in entradas(capa)]
        with tempfile.TemporaryDirectory() as temporal:
            t = Path(temporal)
            P, CAP = t / "pruebas" / identificador, t / "capturas" / identificador
            shutil.copytree(origen / "pruebas" / identificador, P)
            shutil.copytree(origen / "capturas" / identificador, CAP)
            for capa in capas[1:]:
                for sub, destino in (("pruebas", P), ("capturas", CAP)):
                    fuente = capa / sub / identificador
                    if fuente.is_dir():
                        shutil.copytree(fuente, destino, dirs_exist_ok=True)
            op = REPO / "operacion"
            ejecutar([str(op / "revisar_criterios.py"), "--pruebas", str(P), "--capturas", str(CAP)])
            ejecutar([str(op / "estado_global.py"), identificador, "--pruebas", str(P),
                      "--ejecucion-dir", str(P / "registros"), "--captura-dir", str(CAP)])
            casos = t / "casos"
            ejecutar([str(op / "dictamen_casos.py"), identificador, "--pruebas", str(P),
                      "--capturas", str(CAP), "--salida", str(casos)])
            destino = salida / identificador / "referencia"
            destino.mkdir(parents=True)
            for nombre, fuente in ((REFERENCIAS[0], P / REFERENCIAS[0]),
                                   (REFERENCIAS[1], P / REFERENCIAS[1]),
                                   (REFERENCIAS[2], casos / REFERENCIAS[2])):
                shutil.copy2(fuente, destino / nombre)
            antes = capas[-1] / "referencia"
            manifiesto["ejecuciones"][identificador] = {
                "entradas": [ficha(p) for p in fuentes],
                "referencia_historica_b3": [ficha(p) for p in sorted(antes.iterdir()) if p.is_file()],
                "referencia_vigente": [
                    {"ruta": (destino / p).relative_to(salida).as_posix(),
                     "sha256": sha(destino / p), "bytes": (destino / p).stat().st_size}
                    for p in REFERENCIAS],
                "dictamen_vigente": json.loads((destino / "resultado-global.json").read_text(encoding="utf-8"))["global"],
                "c10_vigente": json.loads((destino / "criterios-revisados.json").read_text(encoding="utf-8"))["criterios"]["C10"]["ok"],
            }
    (salida / "MANIFIESTO.json").write_text(json.dumps(manifiesto, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return manifiesto


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--salida", required=True, type=Path)
    a = ap.parse_args()
    m = generar(a.salida.resolve())
    print(json.dumps({k: {"dictamen": v["dictamen_vigente"], "C10": v["c10_vigente"],
                          "entradas": len(v["entradas"])} for k, v in m["ejecuciones"].items()}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
