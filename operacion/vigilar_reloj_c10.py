#!/usr/bin/env python3
"""Registra el reloj local frente a MONOTONIC_RAW entre tandas NTP."""
import argparse
from contextlib import nullcontext
import json
import socket
import sys
import time
from pathlib import Path


def muestra():
    antes = time.clock_gettime_ns(time.CLOCK_MONOTONIC_RAW)
    wall = time.time_ns()
    despues = time.clock_gettime_ns(time.CLOCK_MONOTONIC_RAW)
    return {"equipo": socket.gethostname(), "wall_ns": wall,
            "raw_ns": (antes + despues) // 2,
            "lectura_bracket_ns": despues - antes}


def vigilar(hasta_epoch, salida: Path, intervalo_s=1.0,
            max_gap_s=1.2, max_ppm=100):
    if intervalo_s <= 0 or hasta_epoch <= time.time():
        raise ValueError("intervalo y hasta_epoch deben ser futuros y positivos")
    siguiente = time.monotonic()
    anterior = None
    destino = nullcontext(sys.stdout) if salida == Path("-") else salida.open(
        "x", encoding="utf-8", newline="\n")
    with destino as f:
        while True:
            dato = muestra()
            alertas = []
            if dato["lectura_bracket_ns"] > 50_000:
                alertas.append("lectura local demasiado lenta")
            if anterior is not None:
                raw = dato["raw_ns"] - anterior["raw_ns"]
                wall = dato["wall_ns"] - anterior["wall_ns"]
                if raw <= 0 or wall <= 0:
                    alertas.append("marca no creciente")
                else:
                    if raw / 1e9 > max_gap_s:
                        alertas.append("hueco entre lecturas")
                    if abs(wall - raw) * 1_000_000 / raw > max_ppm:
                        alertas.append("salto o deriva superior a cota")
            if alertas:
                dato["alerta"] = alertas
            f.write(json.dumps(dato, ensure_ascii=False) + "\n")
            f.flush()
            if alertas:
                return 3
            if dato["wall_ns"] / 1e9 >= hasta_epoch:
                break
            anterior = dato
            siguiente += intervalo_s
            time.sleep(max(0, siguiente - time.monotonic()))
    return 0


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("salida", type=Path)
    p.add_argument("--hasta-epoch", type=float, required=True)
    p.add_argument("--intervalo-s", type=float, default=1.0)
    a = p.parse_args()
    sys.exit(vigilar(a.hasta_epoch, a.salida, a.intervalo_s))
