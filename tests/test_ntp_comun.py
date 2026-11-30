import importlib.util
import unittest
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]


def modulo(nombre, ruta):
    spec = importlib.util.spec_from_file_location(nombre, RAIZ / ruta)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


sonda = modulo("sonda_ntp", "operacion/sondar_ntp_comun.py")
evaluador = modulo("evaluador_ntp", "operacion/evaluar_ntp_comun.py")


class NTPComun(unittest.TestCase):
    def test_kod_y_originate_distinto_se_rechazan(self):
        p = bytearray(48)
        p[40:48] = sonda.sello(1_796_000_000_000_000_000)
        r = bytearray(48)
        r[0], r[1] = 0x24, 0
        r[24:32] = p[40:48]
        r[32:40] = sonda.sello(1_796_000_000_001_000_000)
        r[40:48] = sonda.sello(1_796_000_000_002_000_000)
        with self.assertRaisesRegex(ValueError, "KoD"):
            sonda.validar_respuesta(p, r, ("10.10.60.1", 123), "10.10.60.1")
        r[1] = 2
        r[24:32] = bytes(8)
        with self.assertRaisesRegex(ValueError, "originate"):
            sonda.validar_respuesta(p, r, ("10.10.60.1", 123), "10.10.60.1")

    def test_fallo_de_precision_no_se_convierte_en_aprobacion(self):
        def muestra(i, centro, u, t):
            return {"i": i, "mitad_local_epoch": t,
                    "intervalo_offset_ms": [centro-u, centro+u],
                    "incertidumbre_red_ms": u, "retardo_red_ms": 2*u}
        s = {"referencia": "10.10.60.1", "muestras": [muestra(0, 0, .2, 100)]}
        d = {"referencia": "10.10.60.1", "muestras": [muestra(0, 4.5, .2, 101)]}
        r = evaluador.evaluar(s, d)
        self.assertEqual(r["estado"], "no_viable")
        self.assertAlmostEqual(r["dc1_menos_sensor_aprox_ms"], -4.5)
        self.assertAlmostEqual(r["incertidumbre_red_minima_ms"], .4)
        self.assertIsNone(r["incertidumbre_separacion_temporal_ms"])
        d["muestras"][0]["mitad_local_epoch"] = 103
        self.assertEqual(evaluador.evaluar(s, d)["estado"], "insuficiente")


if __name__ == "__main__":
    unittest.main()
