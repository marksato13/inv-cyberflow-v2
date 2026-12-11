#!/usr/bin/env python3
"""Recalcula la tanda publicada, su identidad y la comparación histórica."""
import argparse
import json
from pathlib import Path

import auditar_ntp_kernel as auditor
import validar_reloj_vips as vip
from comprimir_cierre import abrir


def leer(ruta):
    return json.loads(ruta.read_text(encoding="utf-8-sig"))


def recalcular(base, historico=None):
    control = leer(base / "control.json")
    t0 = control["t0"]
    s, d = (leer(base / f"tanda-{t0}-{n}.json") for n in ("sensor", "dc1"))
    with abrir(base / "vigilante-vips.jsonl", encoding="utf-8-sig") as f:   # o su .gz tras el cierre
        cortes = [json.loads(x) for x in f.read().splitlines() if x.strip()]
    identidad = vip.validar(cortes, t0, t0 + 30)
    resultado = auditor.auditar(s, d, modo="vip_mismo_reloj",
                                evidencia_vips=identidad)
    publicado = leer(base / f"tanda-{t0}-auditoria.json")
    if json.loads(json.dumps(resultado)) != publicado:
        raise RuntimeError("auditoría recalculada distinta de la publicada")
    pares = []
    for a in s["muestras"]:
        for b in d["muestras"]:
            if "error" in a or "error" in b:
                continue
            separacion = abs(a["mitad_local_epoch"] - b["mitad_local_epoch"])
            if separacion <= .02:
                pares.append({"sensor_i": a["i"], "dc1_i": b["i"],
                              "sensor_red_ms": a["incertidumbre_red_ms"],
                              "dc1_red_ms": b["incertidumbre_red_ms"],
                              "deriva_ms": separacion * 2,
                              "total_ms": a["incertidumbre_red_ms"] +
                                          b["incertidumbre_red_ms"] + separacion * 2})
    if len(s["muestras"]) != 8 or len(d["muestras"]) != 8 or len(pares) != 8:
        raise RuntimeError("muestras o parejas incompletas")
    previo = None
    if historico:
        h_s = leer(historico / "tanda-1796187720-sensor.json")
        h_d = leer(historico / "tanda-1796187720-dc1.json")
        previo = auditor.auditar(h_s, h_d)["comparacion"]
    return {"t0": t0, "identidad": identidad,
            "estado": resultado["comparacion"]["estado"],
            "incertidumbre_total_ms": resultado["comparacion"]["incertidumbre_total_ms"],
            "parejas": pares, "historico_misma_ip": previo,
            "limite_ms": .25, "certifica_c10": False}


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("evidencia", type=Path)
    p.add_argument("salida", type=Path)
    p.add_argument("--historico", type=Path)
    a = p.parse_args()
    a.salida.write_text(json.dumps(recalcular(a.evidencia, a.historico),
                                   ensure_ascii=False, indent=2) + "\n",
                        encoding="utf-8")
