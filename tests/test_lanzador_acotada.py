"""Lanzador corregido contra el supervisor REAL (comprobacion_acotada), sin red ni root.

Casos pedidos: llamada anticipada, ventana valida, llamada tardia y preflight caducado.
Las condiciones del supervisor no se tocan: se usan precondiciones() y ejecutar() reales.
"""
import hashlib
import json
import sys
import tempfile
import unittest
from pathlib import Path

OP = Path(__file__).resolve().parents[1] / 'operacion'
sys.path.insert(0, str(OP))
import comprobacion_acotada as sup  # noqa: E402
import lanzador_acotada as lz  # noqa: E402
from calendario_acotado import TIPO, REGLA, NTP, DNS  # noqa: E402

T0 = 1_900_000_000


def preparar(base, edad_preflight_en_t0_menos_40):
    # epoch del preflight = T0-40-edad
    """Plan valido y precondiciones.json con todas las comprobaciones OK, fechado a voluntad."""
    plan = dict(tipo=TIPO, regla=REGLA, maximo_s=240, captura_s=[8, 200], ntp_s=list(NTP), dns_s=list(DNS),
                fin_tanda_s=168, cierre_s=210, tardanza_max_s=.05, reintentos=0, perfiles=False,
                continuar_hora=False, t0=T0)
    (base / 'plan.json').write_text(json.dumps(plan))
    comp = {}
    for n in sup.REQUISITOS:
        f = base / f'previa-{n}.json'
        f.write_text('{}')
        comp[n] = dict(ok=True, archivo=f.name, sha256=hashlib.sha256(f.read_bytes()).hexdigest())
    (base / 'precondiciones.json').write_text(json.dumps(dict(
        epoch=T0 - 40 - edad_preflight_en_t0_menos_40,
        plan_sha256=hashlib.sha256((base / 'plan.json').read_bytes()).hexdigest(), comprobaciones=comp)))
    return plan


class NoArrancar:
    def __init__(self, *a):
        raise AssertionError('el supervisor no debe arrancar procesos en estos casos')


class RelojFijo:
    def __init__(self, t):
        self.t = t

    def wall(self):
        return self.t

    def mono(self):
        return self.t

    def dormir(self, s):
        self.t += s

    def esperar(self, *a):
        raise AssertionError('no debe llegar a esperar T0')


class Lanzador(unittest.TestCase):
    def setUp(self):
        self.td = tempfile.TemporaryDirectory()
        self.base = Path(self.td.name)
        self.plan = preparar(self.base, 60)

    def tearDown(self):
        self.td.cleanup()

    def test_llamada_anticipada_rechazada_por_el_supervisor_sin_abrir_intento(self):
        # Reproduce el lanzamiento 1: preflight terminado en T0-104 y supervisor real invocado en T0-103.
        with tempfile.TemporaryDirectory() as td:
            b = Path(td)
            plan = preparar(b, 64)
            with self.assertRaisesRegex(ValueError, 't0_sin_margen_fijado'):
                sup.ejecutar(b, procesos_factory=NoArrancar, reloj=RelojFijo(T0 - 103))
            self.assertFalse((b / 'intento.lock').exists())
            self.assertEqual(lz.decidir(plan, b, T0 - 103, sup.precondiciones), ('esperar', 63))

    def test_ventana_valida_supervisor_acepta(self):
        self.assertEqual(lz.decidir(self.plan, self.base, T0 - 40, sup.precondiciones), ('invocar', None))
        sup.precondiciones(self.plan, self.base, T0 - 40)  # no lanza

    def test_llamada_tardia_no_inicia_y_el_supervisor_tambien_la_rechaza(self):
        self.assertEqual(lz.decidir(self.plan, self.base, T0 - 3, sup.precondiciones), ('no_iniciar', 'ventana_perdida'))
        with self.assertRaisesRegex(ValueError, 't0_sin_margen_fijado'):
            sup.precondiciones(self.plan, self.base, T0 - 3)

    def test_preflight_caducado_no_inicia(self):
        with tempfile.TemporaryDirectory() as td:
            b = Path(td)
            plan = preparar(b, 121)  # en T0-40 tiene 121 s (> 120)
            accion, motivo = lz.decidir(plan, b, T0 - 40, sup.precondiciones)
            self.assertEqual(accion, 'no_iniciar')
            self.assertIn('precondiciones_caducadas', motivo)

    def test_bucle_espera_hasta_t0_menos_40_e_invoca_una_vez(self):
        reloj = RelojFijo(T0 - 103)
        llamadas = []
        r = lz.esperar_e_invocar(self.plan, self.base, sup.precondiciones,
                                 lambda b: llamadas.append(reloj.t) or dict(aprobada=True), sup.guardar,
                                 reloj=reloj.wall, dormir=reloj.dormir)
        self.assertEqual(len(llamadas), 1)
        self.assertTrue(T0 - 40 <= llamadas[0] < T0 - 39.7)
        self.assertTrue(r['aprobada'])
        self.assertFalse((self.base / 'no-iniciada.json').exists())

    def test_bucle_ventana_perdida_no_mueve_t0_ni_invoca(self):
        reloj = RelojFijo(T0 - 2)
        llamadas = []
        r = lz.esperar_e_invocar(self.plan, self.base, sup.precondiciones, lambda b: llamadas.append(1), sup.guardar,
                                 reloj=reloj.wall, dormir=reloj.dormir)
        self.assertEqual(llamadas, [])
        self.assertFalse(r['iniciada'])
        x = json.loads((self.base / 'no-iniciada.json').read_text())
        self.assertEqual((x['motivo'], x['t0'], x['t0_desplazado'], x['relanzado'], x['intento_consumido']),
                         ('ventana_perdida', T0, False, False, False))
        self.assertEqual(json.loads((self.base / 'plan.json').read_text())['t0'], T0)


if __name__ == '__main__':
    unittest.main()
