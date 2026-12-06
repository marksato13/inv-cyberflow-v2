#!/usr/bin/env python3
"""Enumera todas las tandas programadas de preflight y hora, sin selección."""
import argparse
import hashlib
import json
import math
import os
from pathlib import Path


def crear(control, directorio, salida):
    if control.get("regla") not in ("prospectiva_v1", "observacion_intervalos_v2", "diagnostico_adquisicion_v3") or control.get("modo") != "vip_mismo_reloj":
        raise ValueError("control no usa la regla prospectiva de dos VIP")
    valores = [control[k] for k in
               ("preflight_desde_epoch", "desde_epoch", "hasta_epoch")]
    if any(not isinstance(x, (int, float)) or isinstance(x, bool) or
           not math.isfinite(x) or x != int(x) for x in valores):
        raise ValueError("anclas UTC no enteras")
    pre, desde, hasta = map(int, valores)
    if any(x % 60 for x in (pre, desde, hasta)) or (
            pre + 120 >= desde or hasta - desde != 3600):
        raise ValueError("calendario de tres tandas y una hora inválido")
    tiempos = [pre, pre + 60, pre + 120] + list(range(desde, hasta + 1, 60))
    entradas, faltantes = [], []
    for t in tiempos:
        a = directorio / f"tanda-{t}-auditoria.json"
        d = directorio / f"tanda-{t}-dc1.json"
        if not a.is_file() or not d.is_file():
            faltantes.append(t)
        entradas.append({"previsto_epoch": t,
                         "auditoria": os.path.relpath(a, salida.parent),
                         "dc1": os.path.relpath(d, salida.parent)})
    return {"estado": "completo" if not faltantes else "indeterminado",
            "tandas_esperadas": len(tiempos), "faltantes": faltantes,
            "control_sha256": hashlib.sha256((directorio / "control.json").read_bytes()).hexdigest(),
            "tandas": entradas}


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("directorio_control", type=Path)
    p.add_argument("salida", type=Path)
    a = p.parse_args()
    if a.salida.exists():
        p.error("salida existente: no sobrescribir evidencia")
    control = json.loads((a.directorio_control / "control.json").read_text(encoding="utf-8-sig"))
    r = crear(control, a.directorio_control, a.salida)
    a.salida.write_text(json.dumps(r, ensure_ascii=False, indent=2) + "\n",
                        encoding="utf-8", newline="\n")
    raise SystemExit(0 if r["estado"] == "completo" else 3)
