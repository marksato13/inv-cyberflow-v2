import importlib.util
import json
from pathlib import Path


def test_delta_rtt_separa_offset_constante(tmp_path):
    ruta = Path(__file__).resolve().parents[1] / "operacion/diagnosticar_c10_componentes.py"
    spec = importlib.util.spec_from_file_location("componentes", ruta)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    fuente = tmp_path / "calidad.json"
    calidad = {"por_transaccion": [{"estado": "comprobado", "instantes": {
        "generador_inicio": 100.010, "dc1_consulta": 100.006,
        "sensor1_consulta_primera": 100.011,
        "dc1_respuesta": 100.0065, "sensor1_respuesta_primera": 100.0119}}]}
    fuente.write_text(json.dumps(calidad), encoding="utf-8")
    bloques = {"id": "X", "bloques": [{"id": "B1",
               "desde_utc": "1970-01-01T00:01:40+00:00",
               "hasta_utc": "1970-01-01T00:01:41+00:00"}]}
    r = mod.analizar(calidad, bloques, fuente)
    assert r["transacciones_validas"] == 1
    assert r["dc_consulta_antes_inicio_generador"] == 1
    assert r["sensor_consulta_antes_inicio_generador"] == 0
    assert abs(r["mediana_delta_rtt_ms"] + .4) < .001
    assert r["bloques"][0]["transacciones"] == 1
