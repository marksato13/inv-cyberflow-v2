#!/usr/bin/env python3
"""Separa señales de reloj y recorrido en pares DNS publicados del piloto."""
import argparse
import datetime as dt
import hashlib
import json
import math
import statistics
from pathlib import Path


def mediana(valores):
    return round(statistics.median(valores), 6) if valores else None


def analizar(calidad, bloques, ruta_fuente):
    grupo = []
    descartados = 0
    for r in calidad["por_transaccion"]:
        if r.get("estado") != "comprobado":
            descartados += 1
            continue
        i = r.get("instantes") or {}
        nombres = ("generador_inicio", "dc1_consulta", "sensor1_consulta_primera",
                   "dc1_respuesta", "sensor1_respuesta_primera")
        if not all(isinstance(i.get(k), (int, float)) and math.isfinite(i[k])
                   for k in nombres):
            descartados += 1
            continue
        q = (i["dc1_consulta"] - i["sensor1_consulta_primera"]) * 1000
        a = (i["dc1_respuesta"] - i["sensor1_respuesta_primera"]) * 1000
        q2, r2 = i.get("sensor1_consulta_segunda"), i.get("sensor1_respuesta_segunda")
        grupo.append({"t": i["dc1_consulta"], "consulta_ms": q,
                      "respuesta_ms": a, "delta_rtt_ms": a - q,
                      "copia_consulta_ms":
                      (q2 - i["sensor1_consulta_primera"]) * 1000 if q2 is not None else None,
                      "copia_respuesta_ms":
                      (r2 - i["sensor1_respuesta_primera"]) * 1000 if r2 is not None else None,
                      "dc_antes_generador": i["dc1_consulta"] < i["generador_inicio"],
                      "sensor_antes_generador":
                      i["sensor1_consulta_primera"] < i["generador_inicio"],
                      "dc_antes_sensor": i["dc1_consulta"] < i["sensor1_consulta_primera"],
                      "generador_menos_dc_ms":
                      (i["generador_inicio"] - i["dc1_consulta"]) * 1000,
                      "sensor_menos_generador_ms":
                      (i["sensor1_consulta_primera"] - i["generador_inicio"]) * 1000})
    por_bloque = []
    for b in bloques["bloques"]:
        inicio = dt.datetime.fromisoformat(b["desde_utc"]).timestamp()
        fin = dt.datetime.fromisoformat(b["hasta_utc"]).timestamp()
        g = [x for x in grupo if inicio <= x["t"] < fin]
        por_bloque.append({"bloque": b["id"], "transacciones": len(g),
                          "mediana_consulta_ms": mediana([x["consulta_ms"] for x in g]),
                          "mediana_respuesta_ms": mediana([x["respuesta_ms"] for x in g]),
                          "mediana_delta_rtt_ms": mediana([x["delta_rtt_ms"] for x in g]),
                          "dc_antes_generador": sum(x["dc_antes_generador"] for x in g)})
    return {"fuente": str(ruta_fuente.name),
            "fuente_sha256": hashlib.sha256(ruta_fuente.read_bytes()).hexdigest(),
            "id": bloques["id"], "transacciones_validas": len(grupo),
            "descartados": descartados,
            "dc_consulta_antes_inicio_generador": sum(x["dc_antes_generador"] for x in grupo),
            "sensor_consulta_antes_inicio_generador": sum(x["sensor_antes_generador"] for x in grupo),
            "dc_consulta_antes_sensor": sum(x["dc_antes_sensor"] for x in grupo),
            "mediana_generador_menos_dc_ms": mediana([x["generador_menos_dc_ms"] for x in grupo]),
            "mediana_sensor_menos_generador_ms": mediana(
                [x["sensor_menos_generador_ms"] for x in grupo]),
            "mediana_delta_rtt_ms": mediana([x["delta_rtt_ms"] for x in grupo]),
            "copias_sensor1_consulta": sum(x["copia_consulta_ms"] is not None for x in grupo),
            "copias_sensor1_respuesta": sum(x["copia_respuesta_ms"] is not None for x in grupo),
            "mediana_gap_copias_consulta_ms": mediana(
                [x["copia_consulta_ms"] for x in grupo if x["copia_consulta_ms"] is not None]),
            "mediana_gap_copias_respuesta_ms": mediana(
                [x["copia_respuesta_ms"] for x in grupo if x["copia_respuesta_ms"] is not None]),
            "mediana_consulta_ms": mediana([x["consulta_ms"] for x in grupo]),
            "mediana_respuesta_ms": mediana([x["respuesta_ms"] for x in grupo]),
            "bloques": por_bloque,
            "limite": "Delta RTT elimina offset constante durante cada transacción, pero mezcla recorrido y marcado. Dos copias Sensor1 comparten reloj, pero la salida conserva primera/segunda sin asignación de VLAN. Los relojes de tres equipos no fueron comparados simultáneamente durante el piloto; no se puede restar offset a C10."}


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("calidad", type=Path)
    p.add_argument("bloques", type=Path)
    p.add_argument("salida", type=Path)
    a = p.parse_args()
    resultado = analizar(json.loads(a.calidad.read_text(encoding="utf-8-sig")),
                         json.loads(a.bloques.read_text(encoding="utf-8-sig")), a.calidad)
    a.salida.write_text(json.dumps(resultado, ensure_ascii=False, indent=2) + "\n",
                        encoding="utf-8", newline="\n")
