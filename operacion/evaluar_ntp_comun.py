#!/usr/bin/env python3
"""Evalúa cota de red de dos sondas NTP a una referencia común."""
import argparse
import json
from pathlib import Path


def evaluar(sensor, dc1, max_separacion_s=2):
    if sensor["referencia"] != dc1["referencia"]:
        raise ValueError("referencias NTP distintas")
    s = [x for x in sensor["muestras"] if "error" not in x]
    d = [x for x in dc1["muestras"] if "error" not in x]
    pares = [(a, b) for a in s for b in d
             if abs(a["mitad_local_epoch"] - b["mitad_local_epoch"]) <= max_separacion_s]
    if not pares:
        return {"referencia": sensor["referencia"], "pares": 0,
                "estado": "insuficiente", "motivo": "sin sondas válidas próximas"}
    a, b = min(pares, key=lambda p: p[0]["incertidumbre_red_ms"] +
               p[1]["incertidumbre_red_ms"])
    inferior = a["intervalo_offset_ms"][0] - b["intervalo_offset_ms"][1]
    superior = a["intervalo_offset_ms"][1] - b["intervalo_offset_ms"][0]
    red = a["incertidumbre_red_ms"] + b["incertidumbre_red_ms"]
    return {"referencia": sensor["referencia"], "pares": len(pares),
            "muestras_validas": {"sensor1": len(s), "dc1": len(d)},
            "par_elegido": {"sensor1_i": a["i"], "dc1_i": b["i"],
                             "separacion_s": abs(a["mitad_local_epoch"] - b["mitad_local_epoch"])},
            "dc1_menos_sensor_aprox_ms": (inferior + superior) / 2,
            "intervalo_sin_deriva_ms": [inferior, superior],
            "incertidumbre_red_minima_ms": red,
            "incertidumbre_separacion_temporal_ms": None,
            "objetivo_diagnostico_ms": 0.25,
            "estado": "no_viable" if red >= 0.25 else "deriva_pendiente",
            "motivo": "cota de red sola excede 0,25 ms" if red >= 0.25 else
                      "falta acotar deriva entre las dos sondas"}


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("sensor", type=Path)
    p.add_argument("dc1", type=Path)
    p.add_argument("salida", type=Path)
    a = p.parse_args()
    datos = evaluar(json.loads(a.sensor.read_text(encoding="utf-8-sig")),
                    json.loads(a.dc1.read_text(encoding="utf-8-sig")))
    a.salida.write_text(json.dumps(datos, ensure_ascii=False, indent=2) + "\n",
                        encoding="utf-8")
