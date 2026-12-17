import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unittest.mock import patch
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "operacion"))
import presupuesto_vivo as pv
from vigia_v2 import Vigia


class ReservaViva(unittest.TestCase):
    def setUp(self):
        carpeta = TemporaryDirectory()
        self.addCleanup(carpeta.cleanup)
        self.ahora = 1000
        self.vigia = Vigia(SimpleNamespace(registro=str(Path(carpeta.name) / "vigia.jsonl")),
                           reloj=lambda: self.ahora, monotono=lambda: self.ahora)
        self.m = dict(id="srvdmz", ruta="/", host="srvdmz", dispositivo=1,
                      libre_inicial=25_700_000_000, reserva_minima=5_148_365_620,
                      max_consumo_bytes_s=1_000_000, restante=100, temporales=300_000_000,
                      drenaje=0, fondo_no_atribuido=268_434_297,
                      partidas=[dict(id="pcap", ruta="/captura", inicial=0, provision=100)])
        self.plan = dict(montajes=[self.m], max_hueco_s=60, politica_fases=10)

    def muestra(self, libre, consumo=0, previo=None, epoch=None):
        actual = dict(libre=libre, dispositivo=1, epoch=self.ahora if epoch is None else epoch,
                      consumos=dict(pcap=consumo))
        with patch.object(pv, "validar"):
            return pv.evaluar(self.plan, {"srvdmz": actual}, previo, self.ahora, vivo=True)

    def aplicar(self, resultado, libre_posremediacion):
        with patch.object(pv, "remediar", return_value={"bytes_liberados": 150_000_000}) as remediar, \
             patch.object(pv, "medir_libre", return_value=libre_posremediacion):
            resultado = self.vigia.presupuesto_vivo(self.plan, resultado)
        return resultado, remediar.call_count

    def test_r4_supera_fondo_y_remedia_sin_parar(self):
        libre = self.m["libre_inicial"] - 271_753_216
        resultado, llamadas = self.aplicar(self.muestra(libre), libre + 150_000_000)
        self.assertEqual(llamadas, 1)
        self.assertTrue(resultado["ok"])
        alerta = next(a for a in resultado["alertas"] if a["motivo"] == "crecimiento_no_atribuido")
        self.assertEqual(alerta["no_atribuido"], 271_753_216)

    def test_rafaga_y_provision_solo_alertan(self):
        for caida in (15_953_920, 60_000_000, 130_000_000):
            with self.subTest(caida=caida):
                self.m["max_consumo_bytes_s"] = 100_000
                libre = self.m["libre_inicial"]
                previo = {"srvdmz": dict(libre=libre, epoch=985, consumos={"pcap": 0})}
                resultado, llamadas = self.aplicar(self.muestra(libre - caida, 101, previo), libre)
                motivos = {a["motivo"] for a in resultado["alertas"]}
                self.assertTrue({"crecimiento_excesivo", "provision_excedida"} <= motivos)
                self.assertTrue(resultado["ok"])
                self.assertEqual(llamadas, 0)

    def test_lleno_real_depende_de_la_medicion_posterior(self):
        reserva = self.m["reserva_minima"]
        resultado, llamadas = self.aplicar(self.muestra(reserva - 1), reserva - 1)
        self.assertEqual(llamadas, 1)
        self.assertEqual(resultado["razones"], ["srvdmz:reserva_real_insuficiente"])
        resultado, llamadas = self.aplicar(self.muestra(reserva - 1), reserva)
        self.assertEqual(llamadas, 1)
        self.assertTrue(resultado["ok"])

    def test_gracia_se_reinicia_con_una_muestra_valida(self):
        def sin_dato():
            return self.aplicar(self.muestra(0, epoch=self.ahora - 61), None)[0]

        self.assertTrue(sin_dato()["ok"])
        self.ahora += 600
        self.assertTrue(sin_dato()["ok"])
        self.ahora += 1
        self.assertEqual(sin_dato()["razones"], ["srvdmz:medicion_vencida"])
        self.assertTrue(self.aplicar(self.muestra(self.m["libre_inicial"]), None)[0]["ok"])
        self.assertTrue(sin_dato()["ok"])
