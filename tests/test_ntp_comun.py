import importlib.util
import json
import subprocess
import sys
import tempfile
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
auditor = modulo("auditor_ntp", "operacion/auditar_ntp_kernel.py")
serie = modulo("serie_ntp", "operacion/auditar_serie_ntp_c10.py")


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

    def test_cota_temporal_y_continuidad_explicitas(self):
        muestra = lambda i, t, u: {"i": i, "mitad_local_epoch": t,
                                     "intervalo_offset_ms": [-u, u],
                                     "incertidumbre_red_ms": u,
                                     "retardo_red_ms": 2*u}
        s = {"referencia": "10.10.10.1", "muestras": [muestra(0, 100, .12)]}
        d = {"referencia": "10.10.10.1", "muestras": [muestra(0, 100.001, .11)]}
        self.assertEqual(evaluador.evaluar(s, d, .02, 1000)["estado"],
                         "deriva_pendiente")
        r = evaluador.evaluar(s, d, .02, 1000, True)
        self.assertEqual(r["estado"], "viable_condicionado")
        self.assertAlmostEqual(r["incertidumbre_total_ms"], .232)
        self.assertEqual(r["deriva_relativa_max_ppm"], 2000)
        d["muestras"][0]["mitad_local_epoch"] = 100.03
        self.assertEqual(evaluador.evaluar(s, d, .02, 1000, True)["estado"],
                         "insuficiente")

    def test_seleccion_usa_deriva_de_ambos_relojes(self):
        def muestra(i, t, u):
            return {"i": i, "mitad_local_epoch": t,
                    "intervalo_offset_ms": [-u, u],
                    "incertidumbre_red_ms": u, "retardo_red_ms": 2*u}
        s = {"referencia": "10.10.10.1", "muestras": [muestra(0, 100, .05)]}
        d = {"referencia": "10.10.10.1", "muestras": [
            muestra(0, 100.1, .05), muestra(1, 100, .18)]}
        # Puntuación antigua: 0,20 < 0,23 ms; fórmula completa: 0,30 > 0,23.
        r = evaluador.evaluar(s, d, .2, 1000, True)
        self.assertEqual(r["par_elegido"]["dc1_i"], 1)
        self.assertAlmostEqual(r["incertidumbre_total_ms"], .23)
        self.assertEqual(r["estado"], "viable_condicionado")

    def test_salto_de_reloj_no_certifica_cota(self):
        def serie(salto_ns=0):
            return {"referencia": "10.10.10.1", "muestras": [
                {"i": 0, "stratum": 2, "t1_usuario_ns": 10**12,
                 "t1_raw_ns": 10**9, "mitad_local_epoch": 100,
                 "intervalo_offset_ms": [-.1, .1],
                 "incertidumbre_red_ms": .1, "retardo_red_ms": .2},
                {"i": 1, "stratum": 2,
                 "t1_usuario_ns": 10**12 + 10**9 + salto_ns,
                 "t1_raw_ns": 2*10**9, "mitad_local_epoch": 101,
                 "intervalo_offset_ms": [-.1, .1],
                 "incertidumbre_red_ms": .1, "retardo_red_ms": .2}]}
        self.assertTrue(auditor.continuidad(serie())["continua"])
        self.assertFalse(auditor.continuidad(serie(2_000_000))["continua"])
        r = auditor.auditar(serie(), serie())
        self.assertEqual(r["estado_tanda"], "precision_condicionada")
        self.assertEqual(r["puerta_intervalo"], "pendiente")

    def test_vigilancia_entre_tandas_y_fallos(self):
        def equipo(t):
            muestras = []
            for i in range(2):
                ns = int((t + i) * 1e9)
                muestras.append({"i": i, "stratum": 2, "refid_hex": "01020304",
                                 "mitad_local_epoch": t + i,
                                 "t1_usuario_ns": ns, "t1_raw_ns": ns,
                                 "intervalo_offset_ms": [-.1, .1],
                                 "incertidumbre_red_ms": .1})
            return {"referencia": "10.10.10.1", "muestras": muestras}
        tandas = [{"previsto_epoch": t, "sensor1": equipo(t), "dc1": equipo(t)}
                  for t in (100, 160)]
        vig = [{"equipo": "sensor1", "wall_ns": t * 10**9,
                "raw_ns": t * 10**9, "lectura_bracket_ns": 1000}
               for t in range(99, 194)]
        vig_dc = [dict(x, equipo="dc1") for x in vig]
        r = serie.auditar_serie(tandas, vig, vig_dc, 100, 160, muestras_por_tanda=2)
        self.assertEqual(r["estado"], "condicionada_no_certifica")
        self.assertEqual(r["problemas"], [])
        self.assertEqual(serie.auditar_serie(tandas[:1], vig, vig_dc, 100, 160,
                                             muestras_por_tanda=2)["estado"], "no_pasa")
        self.assertIn("hueco entre lecturas", serie.auditar_serie(
            tandas, vig[:20] + vig[22:], vig_dc, 100, 160,
            muestras_por_tanda=2)["vigilancia"]["sensor1"]["problemas"])
        self.assertIn("cobertura temporal incompleta", serie.auditar_serie(
            tandas, vig[:-3], vig_dc, 100, 160,
            muestras_por_tanda=2)["vigilancia"]["sensor1"]["problemas"])
        vig_salto = [dict(x) for x in vig]
        vig_salto[20]["wall_ns"] += 500_000
        self.assertIn("salto o deriva superior a cota", serie.auditar_serie(
            tandas, vig_salto, vig_dc, 100, 160,
            muestras_por_tanda=2)["vigilancia"]["sensor1"]["problemas"])
        tandas[1]["dc1"]["muestras"][1]["refid_hex"] = "05060708"
        self.assertIn("referencia, stratum o refid ausente/cambiante",
                      serie.auditar_serie(tandas, vig, vig_dc, 100, 160,
                                          muestras_por_tanda=2)["problemas"])

    def test_cli_tanda_fallida_conserva_salida_y_senaliza(self):
        carpeta = RAIZ / "evidencias/bloque4/ntp-c10-preparacion-2026-11-30"
        with tempfile.TemporaryDirectory() as tmp:
            salida = Path(tmp) / "auditoria.json"
            r = subprocess.run([sys.executable, str(RAIZ / "operacion/auditar_ntp_kernel.py"),
                                str(carpeta / "kernel-sensor-alineado-intento17.json"),
                                str(carpeta / "kernel-dc1-alineado-intento17.json"),
                                str(salida), "--exigir-tanda"],
                               stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                               stderr=subprocess.DEVNULL)
            self.assertEqual(r.returncode, 3)
            self.assertEqual(json.loads(salida.read_text(encoding="utf-8"))["estado_tanda"],
                             "no_pasa")


if __name__ == "__main__":
    unittest.main()
