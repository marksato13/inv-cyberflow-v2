#!/usr/bin/env python3
"""Comprueba continuidad local y cota relativa de dos tandas NTP alineadas."""
import argparse
import importlib.util
import json
import sys
from pathlib import Path


def cargar_evaluador():
    ruta = Path(__file__).with_name("evaluar_ntp_comun.py")
    spec = importlib.util.spec_from_file_location("evaluar_ntp_comun", ruta)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def continuidad(datos, max_ppm=1000):
    muestras = datos["muestras"]
    validas = [x for x in muestras if "error" not in x]
    if len(validas) != len(muestras) or len(validas) < 2:
        return {"continua": False, "motivo": "muestra fallida o insuficiente",
                "validas": len(validas), "total": len(muestras)}
    if len({x["stratum"] for x in validas}) != 1:
        return {"continua": False, "motivo": "stratum cambió"}
    ppm = []
    for a, b in zip(validas, validas[1:]):
        wall = b["t1_usuario_ns"] - a["t1_usuario_ns"]
        raw = b["t1_raw_ns"] - a["t1_raw_ns"]
        if raw <= 0 or wall <= 0:
            return {"continua": False, "motivo": "marcas no crecientes"}
        ppm.append(abs(wall - raw) * 1_000_000 / raw)
    max_observado = max(ppm)
    return {"continua": max_observado < max_ppm,
            "motivo": "sin salto observado" if max_observado < max_ppm else
                      "salto o deriva superior a cota",
            "validas": len(validas), "total": len(muestras),
            "max_ppm_observado": max_observado,
            "max_ppm_admitido": max_ppm}


def auditar(sensor, dc1, max_ppm=1000, max_separacion_s=.02,
            modo="misma_ip", evidencia_vips=None):
    cs, cd = continuidad(sensor, max_ppm), continuidad(dc1, max_ppm)
    ok = cs["continua"] and cd["continua"]
    comparacion = cargar_evaluador().evaluar(sensor, dc1, max_separacion_s,
                                             max_ppm, ok, modo, evidencia_vips)
    return {"sensor1": cs, "dc1": cd, "comparacion": comparacion,
            "estado_tanda": "precision_condicionada" if
            comparacion["estado"] == "viable_condicionado" else "no_pasa",
            "puerta_intervalo": "pendiente",
            "limite": "una tanda no demuestra continuidad entre tandas ni del servidor"}


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("sensor", type=Path)
    p.add_argument("dc1", type=Path)
    p.add_argument("salida", type=Path)
    p.add_argument("--exigir-tanda", action="store_true",
                   help="sale 3 si la tanda no tiene precisión íntegra; conserva JSON")
    p.add_argument("--modo", choices=("misma_ip", "vip_mismo_reloj"), default="misma_ip")
    p.add_argument("--evidencia-vips", type=Path)
    a = p.parse_args()
    s = json.loads(a.sensor.read_text(encoding="utf-8-sig"))
    d = json.loads(a.dc1.read_text(encoding="utf-8-sig"))
    evidencia = json.loads(a.evidencia_vips.read_text(encoding="utf-8-sig")) if a.evidencia_vips else None
    resultado = auditar(s, d, modo=a.modo, evidencia_vips=evidencia)
    a.salida.write_text(json.dumps(resultado, ensure_ascii=False, indent=2)
                        + "\n", encoding="utf-8")
    if a.exigir_tanda and resultado["estado_tanda"] != "precision_condicionada":
        sys.exit(3)
