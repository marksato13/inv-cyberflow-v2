#!/usr/bin/env python3
"""Compara el diagnóstico de 14 bloques con la rama larga del evaluador.

Solo activa esa rama en memoria para auditar la fórmula; no escribe criterios,
dictámenes ni archivos de la ejecución del piloto.
"""
import argparse
import json
import sys
from pathlib import Path
from unittest.mock import patch

REPO = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(REPO / "operacion"))
import revisar_criterios as evaluador


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--paquete", type=Path, required=True)
    p.add_argument("--diagnostico", type=Path, required=True)
    p.add_argument("--salida", type=Path, required=True)
    a = p.parse_args()
    ident = a.paquete.name
    pruebas = a.paquete / "pruebas" / ident
    captura = a.paquete / "capturas" / ident
    diagnostico = json.loads(a.diagnostico.read_text(encoding="utf-8"))
    if diagnostico["id"] != ident:
        raise ValueError("diagnóstico de otra ejecución")
    # La duración del piloto sigue intacta. La sustitución local permite ejercer
    # únicamente el bucle por bloque que el evaluador reserva a 49 h.
    with patch.object(evaluador, "ejecucion_larga", return_value=True):
        comprobaciones, insuficiencia = evaluador.desfase_dc1_ejecucion(
            pruebas, pruebas / "registros", pruebas / "generador" / ident, captura)
    if insuficiencia or not comprobaciones or len(comprobaciones) != 15:
        raise ValueError(f"evaluador insuficiente o incompleto: {insuficiencia}")
    comparacion = []
    for bloque, comprobacion in zip(diagnostico["bloques"], comprobaciones[1:]):
        valor = comprobacion["valor"]
        coincide = (bloque["id"] in comprobacion["que"] and
                    valor["transacciones"] == bloque["transacciones"] and
                    abs(valor["mediana_absoluta_s"] * 1000 - bloque["mediana_abs_ms"]) <= 0.001001 and
                    comprobacion["ok"] == (bloque["mediana_abs_ms"] <= 5))
        comparacion.append({"bloque": bloque["id"], "transacciones": valor["transacciones"],
                            "mediana_evaluador_ms_redondeada": valor["mediana_absoluta_s"] * 1000,
                            "mediana_diagnostico_ms": bloque["mediana_abs_ms"],
                            "ok_evaluador": comprobacion["ok"], "coincide": coincide})
    salida = {"id": ident, "nota": "Rama por bloque activada solo en memoria; dictamen histórico sin cambios",
              "global_ok_evaluador": comprobaciones[0]["ok"],
              "bloques": comparacion, "todos_coinciden": all(x["coincide"] for x in comparacion)}
    a.salida.write_text(json.dumps(salida, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    if not salida["todos_coinciden"]:
        raise SystemExit(2)
    print(json.dumps({"bloques": len(comparacion),
                      "sobre_5_ms": [x["bloque"] for x in comparacion if x["ok_evaluador"] is False]}))


if __name__ == "__main__":
    main()
