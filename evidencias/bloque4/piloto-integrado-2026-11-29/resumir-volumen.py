#!/usr/bin/env python3
"""Tasas observadas del piloto y proyección técnica por patrón de niveles.

No certifica la captura de 49 h. Solo usa minutos completos dentro de una fase
del generador; conserva los demás en la conciliación del manifiesto.
"""
from __future__ import annotations

import argparse
import collections
import json
import math
from pathlib import Path


def cargar(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def patron(fase: dict) -> str:
    return ",".join(f"{p}:{nivel}" for p, nivel in sorted(fase["perfiles"].items()))


def percentil95(valores: list[int]) -> int:
    return sorted(valores)[math.ceil(0.95 * len(valores)) - 1]


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--volumen", type=Path, required=True)
    ap.add_argument("--manifiesto", type=Path, required=True)
    ap.add_argument("--lanzamiento", type=Path, required=True)
    ap.add_argument("--piloto", type=Path, required=True)
    ap.add_argument("--definitivo", type=Path, required=True)
    ap.add_argument("--salida", type=Path, required=True)
    a = ap.parse_args()
    filas = [json.loads(l) for l in a.volumen.read_text(encoding="utf-8").splitlines() if l.strip()]
    man, lan, piloto, definitivo = (cargar(p) for p in
                                    (a.manifiesto, a.lanzamiento, a.piloto, a.definitivo))
    inicio = lan["real"]["generador_inicio_epoch"]
    minutos = [int(f["minuto_epoch"]) for f in filas]
    esperados = list(range(min(minutos), max(minutos) + 1, 60)) if minutos else []
    sumas = {campo: sum(int(f[campo]) for f in filas) for campo in ("pcap_bytes", "eve_bytes")}
    conciliacion = {campo: {"volumen_b": sumas[campo], "manifiesto_b": man.get(campo),
                           "coincide": sumas[campo] == man.get(campo)}
                    for campo in sumas}
    muestras = collections.defaultdict(list)
    mixtos = 0
    for f in filas:
        t0, t1 = int(f["minuto_epoch"]) - inicio, int(f["minuto_epoch"]) + 60 - inicio
        fase = next((n for n in piloto["niveles"] if n["inicio_s"] <= t0 and t1 <= n["fin_s"]), None)
        if fase is None:
            mixtos += 1
            continue
        muestras[patron(fase)].append(f)
    duraciones = collections.Counter()
    for fase in definitivo["niveles"]:
        duraciones[patron(fase)] += fase["fin_s"] - fase["inicio_s"]
    proyeccion = {"pcap_bytes": 0, "eve_bytes": 0}
    patrones = []
    for nombre, segundos in sorted(duraciones.items()):
        grupo = muestras[nombre]
        tasas = {}
        for campo in proyeccion:
            valores = [int(f[campo]) for f in grupo]
            if not valores:
                tasas[campo] = None
                continue
            media = sum(valores) / len(valores)
            p95 = percentil95(valores)
            cota_minuto = max(p95, math.ceil(1.25 * media))
            proyeccion[campo] += math.ceil(cota_minuto * segundos / 60)
            tasas[campo] = {"media_b_min": round(media, 1), "p95_b_min": p95,
                            "max_b_min": max(valores), "cota_b_min": cota_minuto}
        patrones.append({"patron": nombre, "duracion_49h_s": segundos,
                         "minutos_puros_piloto": len(grupo), "muestra_corta": len(grupo) < 10,
                         "tasas": tasas})
    salida = {"procedencia": {"volumen": str(a.volumen), "manifiesto": str(a.manifiesto),
                              "lanzamiento": str(a.lanzamiento), "piloto": str(a.piloto),
                              "definitivo": str(a.definitivo)},
              "inicio_generador_epoch": inicio, "minutos_registrados": len(filas),
              "minutos_mixtos_o_margenes": mixtos,
              "minutos_faltantes": sorted(set(esperados) - set(minutos)),
              "minutos_duplicados": sorted(k for k, v in collections.Counter(minutos).items() if v > 1),
              "conciliacion": conciliacion, "patrones": patrones,
              "proyeccion_49h_b": proyeccion,
              "metodo": "Minutos enteros por patrón; cota por minuto=max(P95, 1,25×media), ponderada por duración definitiva. Es una proyección técnica, no continuidad de 49 h."}
    a.salida.write_text(json.dumps(salida, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    completo = (all(v["coincide"] for v in conciliacion.values())
                and not salida["minutos_faltantes"] and not salida["minutos_duplicados"]
                and all(p["tasas"][campo] is not None for p in patrones for campo in proyeccion))
    return 0 if completo else 2


if __name__ == "__main__":
    raise SystemExit(main())
