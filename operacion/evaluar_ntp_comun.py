#!/usr/bin/env python3
"""Evalúa cota de red de dos sondas NTP a una referencia común."""
import argparse
import json
from pathlib import Path


def evaluar(sensor, dc1, max_separacion_s=2, deriva_max_ppm=None,
            sin_saltos_comprobado=False):
    if sensor["referencia"] != dc1["referencia"]:
        raise ValueError("referencias NTP distintas")
    s = [x for x in sensor["muestras"] if "error" not in x]
    d = [x for x in dc1["muestras"] if "error" not in x]
    pares = [(a, b) for a in s for b in d
             if abs(a["mitad_local_epoch"] - b["mitad_local_epoch"]) <= max_separacion_s]
    if not pares:
        return {"referencia": sensor["referencia"], "pares": 0,
                "estado": "insuficiente", "motivo": "sin sondas válidas próximas"}
    def incertidumbre_total(par):
        a, b = par
        red = a["incertidumbre_red_ms"] + b["incertidumbre_red_ms"]
        if deriva_max_ppm is None:
            return red
        separacion = abs(a["mitad_local_epoch"] - b["mitad_local_epoch"])
        return red + separacion * 2 * deriva_max_ppm / 1000

    a, b = min(pares, key=incertidumbre_total)
    inferior = a["intervalo_offset_ms"][0] - b["intervalo_offset_ms"][1]
    superior = a["intervalo_offset_ms"][1] - b["intervalo_offset_ms"][0]
    red = a["incertidumbre_red_ms"] + b["incertidumbre_red_ms"]
    separacion = abs(a["mitad_local_epoch"] - b["mitad_local_epoch"])
    # Cada reloj puede derivar en sentido opuesto: la cota relativa es la suma.
    deriva = (separacion * 2 * deriva_max_ppm / 1000
              if deriva_max_ppm is not None else None)
    total = incertidumbre_total((a, b)) if deriva is not None else None
    if red >= 0.25 or total is not None and total >= 0.25:
        estado, motivo = "no_viable", "cota total excede 0,25 ms"
    elif deriva is None or not sin_saltos_comprobado:
        estado, motivo = "deriva_pendiente", "falta cota de deriva o continuidad de relojes"
    else:
        estado, motivo = "viable_condicionado", "cota bajo 0,25 ms si se mantiene continuidad"
    return {"referencia": sensor["referencia"], "pares": len(pares),
            "muestras_validas": {"sensor1": len(s), "dc1": len(d)},
            "par_elegido": {"sensor1_i": a["i"], "dc1_i": b["i"],
                             "separacion_s": separacion},
            "dc1_menos_sensor_aprox_ms": (inferior + superior) / 2,
            "intervalo_sin_deriva_ms": [inferior, superior],
            "incertidumbre_red_minima_ms": red,
            "deriva_max_ppm_por_reloj_asumida": deriva_max_ppm,
            "deriva_relativa_max_ppm": (2 * deriva_max_ppm
                                        if deriva_max_ppm is not None else None),
            "continuidad_relojes_comprobada": sin_saltos_comprobado,
            "incertidumbre_separacion_temporal_ms": deriva,
            "incertidumbre_total_ms": total,
            "objetivo_diagnostico_ms": 0.25,
            "estado": estado, "motivo": motivo}


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("sensor", type=Path)
    p.add_argument("dc1", type=Path)
    p.add_argument("salida", type=Path)
    p.add_argument("--max-separacion-s", type=float, default=2)
    p.add_argument("--deriva-max-ppm", type=float)
    p.add_argument("--sin-saltos-comprobado", action="store_true")
    a = p.parse_args()
    if a.deriva_max_ppm is not None and a.deriva_max_ppm <= 0:
        p.error("deriva-max-ppm debe ser positiva")
    datos = evaluar(json.loads(a.sensor.read_text(encoding="utf-8-sig")),
                    json.loads(a.dc1.read_text(encoding="utf-8-sig")),
                    a.max_separacion_s, a.deriva_max_ppm,
                    a.sin_saltos_comprobado)
    a.salida.write_text(json.dumps(datos, ensure_ascii=False, indent=2) + "\n",
                        encoding="utf-8")
