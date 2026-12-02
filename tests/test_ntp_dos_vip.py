"""Regresión técnica del modo de dos VIP; no son datos de investigación."""
import importlib.util
import unittest
from pathlib import Path


RAIZ = Path(__file__).resolve().parents[1]


def modulo(nombre):
    ruta = RAIZ / "operacion" / (nombre + ".py")
    spec = importlib.util.spec_from_file_location(nombre, ruta)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


vip = modulo("validar_reloj_vips")
evaluador = modulo("evaluar_ntp_comun")
auditor = modulo("auditar_ntp_kernel")
serie = modulo("auditar_serie_ntp_c10")


def corte(t):
    def equipo(nombre, estado, pid):
        return {"envio_epoch": t - .1, "recepcion_epoch": t,
                "estado": {"hostname": f"pfsense-{nombre}.ninjasec.lab",
                           "boot_sec": 100 if nombre == "a" else 90,
                           "pid": pid, "inicio": "inicio", "comando": "ntpd",
                           "sockets": {"10.10.10.1": pid, "10.10.60.1": pid},
                           "interfaces": {
                               "10": {"ip": "10.10.10.1", "vhid": 120, "carp": estado},
                               "60": {"ip": "10.10.60.1", "vhid": 125, "carp": estado}}}}
    return {"wall_ns": int(t * 1e9), "equipo": "vips",
            "a": equipo("a", "MASTER", 10), "b": equipo("b", "BACKUP", 20)}


def host(ref, t, u=.08):
    muestras = []
    for i in range(8):
        tiempo = t + i * 4
        ns = int(tiempo * 1e9)
        muestras.append({"i": i, "mitad_local_epoch": tiempo,
                         "intervalo_offset_ms": [-u, u],
                         "incertidumbre_red_ms": u,
                         "stratum": 2, "refid_hex": "0a0a0a02",
                         "t1_usuario_ns": ns, "t1_raw_ns": ns})
    return {"referencia": ref, "muestras": muestras}


def vigilancia(equipo):
    return [{"equipo": equipo, "wall_ns": t * 10**9,
             "raw_ns": t * 10**9, "lectura_bracket_ns": 1000}
            for t in range(99, 253)]


class DosVip(unittest.TestCase):
    def setUp(self):
        self.cortes = [corte(t) for t in range(99, 254, 2)]
        self.identidad = vip.validar(self.cortes, 100, 252)
        self.sensor = host("10.10.60.1", 100)
        self.dc = host("10.10.10.1", 100)

    def test_identidad_valida_y_modo_anterior_intacto(self):
        self.assertEqual(self.identidad["estado"], "valido")
        with self.assertRaisesRegex(ValueError, "referencias NTP distintas"):
            evaluador.evaluar(self.sensor, self.dc)
        r = auditor.auditar(self.sensor, self.dc, modo="vip_mismo_reloj",
                            evidencia_vips=self.identidad)
        self.assertEqual(r["estado_tanda"], "precision_condicionada")
        self.assertAlmostEqual(r["comparacion"]["incertidumbre_total_ms"], .16)
        self.assertEqual(r["comparacion"]["par_elegido"],
                         {"sensor1_i": 0, "dc1_i": 0, "separacion_s": 0})

    def test_evidencia_ausente_y_serie_indeterminada(self):
        r = auditor.auditar(self.sensor, self.dc, modo="vip_mismo_reloj")
        self.assertEqual(r["comparacion"]["estado"], "indeterminado")
        tandas = [{"previsto_epoch": t, "sensor1": host("10.10.60.1", t),
                   "dc1": host("10.10.10.1", t)} for t in (100, 160, 220)]
        r = serie.auditar_serie(tandas, vigilancia("sensor1"), vigilancia("dc1"),
                                100, 220, modo="vip_mismo_reloj")
        self.assertEqual(r["estado"], "indeterminado")
        r = serie.auditar_serie(tandas, vigilancia("sensor1"), vigilancia("dc1"),
                                100, 220, modo="vip_mismo_reloj",
                                vigilancia_vips=self.cortes)
        self.assertEqual(r["estado"], "condicionada_no_certifica")
        self.assertEqual(len(r["tandas"]), 3)

    def test_relojes_distintos_o_socket_de_otro_daemon(self):
        cortes = [corte(99), corte(101)]
        cortes[1]["a"]["estado"]["sockets"]["10.10.60.1"] = 99
        identidad = vip.validar(cortes, 99, 101)
        self.assertEqual(identidad["estado"], "fallo")
        self.assertIn("VIP atendida por otro daemon en a", identidad["problemas"])
        r = evaluador.evaluar(self.sensor, self.dc, .02, 1000, True,
                               "vip_mismo_reloj", identidad)
        self.assertEqual(r["estado"], "reloj_distinto")
        self.dc["referencia"] = "10.10.70.1"
        self.assertEqual(evaluador.evaluar(self.sensor, self.dc, modo="vip_mismo_reloj")
                         ["estado"], "reloj_distinto")

    def test_cambio_identidad_y_carp(self):
        cortes = [corte(99), corte(101)]
        cortes[1]["a"]["estado"]["boot_sec"] = 101
        cortes[1]["a"]["estado"]["interfaces"]["60"]["carp"] = "BACKUP"
        r = vip.validar(cortes, 99, 101)
        self.assertEqual(r["estado"], "fallo")
        self.assertIn("reinicio o cambio de ntpd en a", r["problemas"])
        self.assertIn("CARP/IP cambió en a/60", r["problemas"])
        cortes[0]["b"]["error"] = "ssh_rc=255"
        r = vip.validar(cortes, 99, 101)
        self.assertEqual(r["estado"], "fallo")
        self.assertIn("consulta ilegible de b", r["insuficiencias"])

    def test_incertidumbre_superior_y_evidencia_faltante(self):
        self.sensor = host("10.10.60.1", 100, .16)
        self.dc = host("10.10.10.1", 100, .11)
        r = evaluador.evaluar(self.sensor, self.dc, .02, 1000, True,
                               "vip_mismo_reloj", None)
        self.assertEqual(r["estado"], "no_viable")
        self.assertAlmostEqual(r["incertidumbre_total_ms"], .27)
        self.assertIn("identidad/CARP/continuidad no aportada", r["hallazgos"])


if __name__ == "__main__":
    unittest.main()
