#!/usr/bin/env python3
"""Deriva anclas diagnósticas de tandas NTP conservando su dictamen original."""
import argparse
import hashlib
import json
import math
from pathlib import Path


def ancla(auditoria, dc1, origen_auditoria, origen_dc1):
    c = auditoria.get("comparacion") or {}
    identidad = c.get("identidad_vips") or {}
    valido = (auditoria.get("sensor1", {}).get("continua") is True and
              auditoria.get("dc1", {}).get("continua") is True and
              all(auditoria.get(n, {}).get(k) == 8 for n in ("sensor1", "dc1")
                  for k in ("validas", "total")) and
              c.get("continuidad_relojes_comprobada") is True and
              ((c.get("modo") == "vip_mismo_reloj" and identidad.get("estado") == "valido") or
               (c.get("modo") in (None, "misma_ip") and
                c.get("referencia") == c.get("referencia_dc1", c.get("referencia")))))
    i = c.get("intervalo_sin_deriva_ms")
    deriva = c.get("incertidumbre_separacion_temporal_ms")
    elegido = (c.get("par_elegido") or {}).get("dc1_i")
    if (not valido or not isinstance(i, list) or len(i) != 2 or
            not all(isinstance(x, (int, float)) and math.isfinite(x) for x in i) or
            i[0] > i[1] or not isinstance(deriva, (int, float)) or
            not math.isfinite(deriva) or deriva < 0):
        raise ValueError("tanda NTP sin intervalo o continuidad acreditados")
    muestras = [x for x in dc1.get("muestras", [])
                if x.get("i") == elegido and "error" not in x]
    if (len(dc1.get("muestras", [])) != 8 or len(muestras) != 1 or
            not isinstance(muestras[0].get("mitad_local_epoch"), (int, float))):
        raise ValueError("muestra DC1 elegida ausente o ambigua")
    return {"t_dc1_epoch": muestras[0]["mitad_local_epoch"],
            "delta_dc1_menos_sensor_ms": [i[0] - deriva, i[1] + deriva],
            "origen_auditoria_sha256": hashlib.sha256(origen_auditoria.read_bytes()).hexdigest(),
            "origen_dc1_sha256": hashlib.sha256(origen_dc1.read_bytes()).hexdigest(),
            "estado_puerta_original": auditoria.get("estado_tanda"),
            "uso": "ancla_diagnostica; no reevalúa la puerta original"}


def preparar(manifiesto):
    base = manifiesto.parent
    origen = json.loads(manifiesto.read_text(encoding="utf-8-sig"))
    if origen.get("estado", "completo") != "completo":
        raise ValueError("manifiesto de tandas incompleto")
    entradas = origen["tandas"]
    anclas = []
    for e in entradas:
        ra, rd = base / e["auditoria"], base / e["dc1"]
        a = json.loads(ra.read_text(encoding="utf-8-sig"))
        d = json.loads(rd.read_text(encoding="utf-8-sig"))
        anclas.append(ancla(a, d, ra, rd))
    anclas.sort(key=lambda x: x["t_dc1_epoch"])
    if len(anclas) < 2 or any(b["t_dc1_epoch"] <= a["t_dc1_epoch"]
                              for a, b in zip(anclas, anclas[1:])):
        raise ValueError("anclas insuficientes o duplicadas")
    return {"tipo": "anclas_diagnosticas", "anclas": anclas,
            "manifiesto_sha256": hashlib.sha256(manifiesto.read_bytes()).hexdigest(),
            "limite": "los dictámenes de las tandas originales no se modifican"}


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("manifiesto", type=Path)
    p.add_argument("salida", type=Path)
    a = p.parse_args()
    r = preparar(a.manifiesto)
    a.salida.write_text(json.dumps(r, ensure_ascii=False, indent=2) + "\n",
                        encoding="utf-8", newline="\n")
