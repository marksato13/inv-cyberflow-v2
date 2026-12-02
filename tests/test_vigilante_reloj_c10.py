"""Casos sintéticos y lectura histórica publicada; nunca consultan el laboratorio."""
import importlib.util
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

RAIZ = Path(__file__).resolve().parents[1]


def modulo(nombre):
    ruta = RAIZ / "operacion" / (nombre + ".py")
    spec = importlib.util.spec_from_file_location(nombre, ruta)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


vigilante = modulo("vigilar_reloj_c10")
serie = modulo("auditar_serie_ntp_c10")


def lectura(t, bracket=4_000, salto=0):
    raw = t * 1_000_000_000
    return {"equipo": "sensor1", "wall_ns": 100_000_000_000 + raw + salto,
            "raw_ns": raw, "lectura_bracket_ns": bracket}


class VigilanteReloj(unittest.TestCase):
    def test_adquisicion_guarda_extremos_raw(self):
        with patch.object(vigilante.time, "CLOCK_MONOTONIC_RAW", 4, create=True), \
                patch.object(vigilante.time, "clock_gettime_ns",
                             side_effect=[1_000_000, 1_004_000], create=True), \
                patch.object(vigilante.time, "time_ns", return_value=9_000_000):
            dato = vigilante.muestra()
        self.assertEqual((dato["raw_antes_ns"], dato["raw_ns"],
                          dato["raw_despues_ns"], dato["lectura_bracket_ns"]),
                         (1_000_000, 1_002_000, 1_004_000, 4_000))

    def test_lectura_historica_lenta_es_insuficiente_sin_salto_demostrado(self):
        ruta = (RAIZ / "evidencias/bloque4/tandas-prospectivas-2026-12-02/"
                "resultado-saneado/vigilante-sensor.jsonl")
        muestras = [json.loads(x) for x in ruta.read_text().splitlines()]
        anterior, lenta = muestras[-2:]
        r = vigilante.evaluar_lectura(lenta, anterior)
        self.assertEqual(r["estado"], "insuficiente")
        self.assertIn("lectura local demasiado lenta", r["alertas"])
        self.assertNotIn("salto o deriva superior a cota", r["alertas"])
        c = serie.continuidad_entre_tandas(muestras[-3:],
                                            muestras[-3]["wall_ns"] / 1e9,
                                            lenta["wall_ns"] / 1e9)
        self.assertFalse(c["ok"])

    def test_salto_real_sigue_demostrado_incluso_con_lectura_lenta(self):
        a, b = lectura(1), lectura(2, bracket=67_107, salto=500_000)
        r = vigilante.evaluar_lectura(b, a)
        self.assertEqual(r["estado"], "discontinuidad_demostrada")
        self.assertIn("salto o deriva superior a cota", r["alertas"])
        self.assertIn("lectura local demasiado lenta", r["alertas"])
        self.assertEqual(vigilante.evaluar_lectura(
            lectura(2, salto=500_000), a)["estado"], "discontinuidad_demostrada")
        self.assertFalse(serie.continuidad_entre_tandas(
            [a, b], a["wall_ns"] / 1e9, b["wall_ns"] / 1e9)["ok"])

    def test_ambiguedad_y_lectura_valida(self):
        a, b = lectura(1), lectura(2)
        self.assertEqual(vigilante.evaluar_lectura(b, a)["estado"], "valida")
        a, b = lectura(1, bracket=40_000), lectura(2, bracket=40_000,
                                                   salto=130_000)
        r = vigilante.evaluar_lectura(b, a)
        self.assertEqual(r["estado"], "insuficiente")
        self.assertIn("comparación temporal indeterminada", r["alertas"])

    def test_hueco_o_evidencia_ilegible_no_aprueban(self):
        a, b = lectura(1), lectura(3)
        self.assertIn("hueco entre lecturas", vigilante.evaluar_lectura(b, a)["alertas"])
        self.assertFalse(serie.continuidad_entre_tandas(
            [a, b], a["wall_ns"] / 1e9, b["wall_ns"] / 1e9)["ok"])
        ilegible = dict(b)
        ilegible.pop("lectura_bracket_ns")
        self.assertEqual(vigilante.evaluar_lectura(ilegible, a)["estado"],
                         "insuficiente")
        self.assertFalse(serie.continuidad_entre_tandas(
            [a, ilegible], a["wall_ns"] / 1e9, b["wall_ns"] / 1e9)["ok"])
        self.assertFalse(serie.continuidad_entre_tandas(
            [a, None], a["wall_ns"] / 1e9, b["wall_ns"] / 1e9)["ok"])
        self.assertFalse(serie.continuidad_entre_tandas(
            [a], a["wall_ns"] / 1e9, b["wall_ns"] / 1e9)["ok"])

    def test_vigilante_guarda_la_lenta_y_aborta_sin_reintento(self):
        a, b = lectura(1), lectura(2, bracket=67_107)
        with tempfile.TemporaryDirectory() as tmp, \
                patch.object(vigilante, "muestra", side_effect=[a, b]) as leer, \
                patch.object(vigilante.time, "time", return_value=0), \
                patch.object(vigilante.time, "monotonic", return_value=0), \
                patch.object(vigilante.time, "sleep"):
            salida = Path(tmp) / "vigilancia.jsonl"
            self.assertEqual(vigilante.vigilar(200, salida), 3)
            registros = [json.loads(x) for x in salida.read_text().splitlines()]
            self.assertEqual(len(registros), 2)
            self.assertEqual(registros[-1]["estado_lectura"], "insuficiente")
            self.assertEqual(leer.call_count, 2)


if __name__ == "__main__":
    unittest.main()
