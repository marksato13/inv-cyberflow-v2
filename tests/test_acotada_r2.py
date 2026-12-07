"""Identidad r2 de la captura acotada: auxiliar y candado nuevos, sin rearmar los historicos."""
import ast
import hashlib
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

OP = Path(__file__).resolve().parents[1] / 'operacion'
sys.path.insert(0, str(OP))
import cf_captura_acotada as viejo  # noqa: E402
import cf_captura_acotada_r2 as r2  # noqa: E402
import cf_preparacion_captura as prep  # noqa: E402
import trabajador_acotada as trabajador  # noqa: E402


def constante(nombre_fichero, nombre):
    arbol = ast.parse((OP / nombre_fichero).read_text(encoding='utf-8'))
    for n in arbol.body:
        if isinstance(n, ast.Assign) and any(getattr(t, 'id', None) == nombre for t in n.targets):
            return ast.literal_eval(n.value)
    raise KeyError(nombre)


class R2(unittest.TestCase):
    def test_estado_propio_sin_rearmar(self):
        self.assertEqual(r2.STATE.as_posix(), '/var/lib/cyberflow-acotada-captura-r2')
        self.assertEqual(len({x.STATE.as_posix() for x in (r2, viejo, prep)}), 3)

    def test_mismo_comando_fijo_con_immediate_mode(self):
        self.assertEqual(r2.comando(192), viejo.comando(192))
        self.assertIn('--immediate-mode', r2.comando(192))
        self.assertEqual(r2.FILTER, viejo.FILTER)
        self.assertEqual(r2.MAX, 192.0)

    def test_auxiliar_lf_con_shebang_aislado(self):
        raw = (OP / 'cf_captura_acotada_r2.py').read_bytes()
        self.assertTrue(raw.startswith(b'#!/usr/bin/python3 -I\n'))
        self.assertNotIn(b'\r', raw)

    def test_trabajador_y_preflight_usan_r2(self):
        self.assertEqual(trabajador.AUXILIAR_SENSOR, '/usr/local/sbin/cf-captura-acotada-r2')
        for f in ('trabajador_acotada.py', 'preflight_acotada.py'):
            self.assertNotIn("'/usr/local/sbin/cf-captura-acotada'", (OP / f).read_text(encoding='utf-8'))

    def test_intento_consumido_r2_bloquea(self):
        with tempfile.TemporaryDirectory() as td:
            p = Path(td)
            (p / 'intento.json').write_text('{}')
            with patch.object(r2, 'STATE', p), patch.object(r2.os, 'geteuid', return_value=0, create=True), \
                    patch.object(r2.Path, 'exists', return_value=True), patch.object(r2.subprocess, 'run') as run:
                with self.assertRaises(RuntimeError):
                    r2.main(['comprobar'])
                run.assert_not_called()

    def test_plan_fija_sha_del_auxiliar(self):
        import crear_plan_acotada as cp
        real = Path.read_bytes

        def leer(self):  # libcf_reloj.so se compila en Linux; no esta en el repositorio
            return b'' if self.name == 'libcf_reloj.so' else real(self)
        with tempfile.TemporaryDirectory() as td, patch.object(Path, 'read_bytes', leer):
            plan = cp.crear(Path(td) / 'ACOTADA-R2-PRUEBA', 2000000000)
        self.assertEqual(plan['auxiliar_sensor'], dict(
            ruta='/usr/local/sbin/cf-captura-acotada-r2',
            sha256=hashlib.sha256((OP / 'cf_captura_acotada_r2.py').read_bytes()).hexdigest()))

    def test_instalador_espera_los_hashes_publicados(self):
        self.assertEqual(constante('instalar_acotada_r2_sensor.py', 'AUX_SHA'),
                         hashlib.sha256((OP / 'cf_captura_acotada_r2.py').read_bytes()).hexdigest())
        self.assertEqual(constante('instalar_acotada_r2_sensor.py', 'FUENTES_SHA'),
                         hashlib.sha256((OP / 'preparar_fuentes_acotada.py').read_bytes().replace(b'\r\n', b'\n')).hexdigest())
        self.assertEqual(constante('instalar_acotada_r2_sensor.py', 'REGLA'),
                         'm4rk ALL=(root) NOPASSWD: /usr/local/sbin/cf-captura-acotada-r2\n')
        self.assertEqual(constante('instalar_acotada_r2_sensor.py', 'ID'), 'ACOTADA-R2-20261207')


if __name__ == '__main__':
    unittest.main()
