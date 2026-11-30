#!/usr/bin/env python3
"""Contrasta anclas observadas del extractor con la auditoría estática E1.

Una ancla es utilizable si el metadato no la excluye y no cruza una frontera
de nivel. Las ventanas sin transacción se cuentan aparte y nunca se inventan.
"""
from __future__ import annotations

import argparse
import collections
import csv
import json
from pathlib import Path


def si(valor: str) -> bool:
    return valor.lower() in {"true", "1", "si", "sí"}


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--auditoria", type=Path, required=True)
    p.add_argument("--ventanas", type=Path, required=True)
    p.add_argument("--salida", type=Path, required=True)
    a = p.parse_args()
    auditoria = json.loads(a.auditoria.read_text(encoding="utf-8"))
    cuentas = collections.defaultdict(lambda: collections.Counter())
    motivos = collections.Counter()
    total = 0
    with a.ventanas.open(newline="", encoding="utf-8") as f:
        for fila in csv.DictReader(f):
            total += 1
            clave = (fila["bloque_id"], fila["perfil"], fila["nivel"])
            c = cuentas[clave]
            c["todas"] += 1
            if si(fila["excluir_entrenamiento"]):
                c["excluidas"] += 1
                motivos.update(filter(None, fila["motivos_exclusion"].split(";")))
                continue
            if si(fila["cruza_nivel"]):
                c["cruzan_nivel"] += 1
                continue
            c["utilizables"] += 1
            if int(fila["tx_en_ventana"]) > 0:
                c["con_transaccion"] += 1
            if fila["perfil"] == "P6" and fila["p6_on"] == "on":
                c["p6_on"] += 1
    filas = []
    for esperado in auditoria["por_bloque_perfil_nivel"]:
        clave = (esperado["bloque"], esperado["perfil"], esperado["nivel"])
        c = cuentas[clave]
        meta = {"bloque": clave[0], "perfil": clave[1], "nivel": clave[2],
                "anclas_min_estaticas": esperado["anclas_min"],
                "anclas_utilizables": c["utilizables"], "con_transaccion": c["con_transaccion"],
                "excluidas": c["excluidas"], "cruzan_nivel": c["cruzan_nivel"],
                "cumple_minimo": c["utilizables"] >= esperado["anclas_min"]}
        if "p6_on_min" in esperado:
            meta.update(p6_on_min_estaticas=esperado["p6_on_min"], p6_on_observadas=c["p6_on"],
                        cumple_p6_on=c["p6_on"] >= esperado["p6_on_min"])
        filas.append(meta)
    salida = {"programa_id": auditoria["programa_id"], "ventanas_totales": total,
              "combinaciones": len(filas),
              "combinaciones_con_minimo": sum(x["cumple_minimo"] for x in filas),
              "combinaciones_p6_on": sum("cumple_p6_on" in x for x in filas),
              "combinaciones_p6_on_cumplen": sum(x.get("cumple_p6_on", False) for x in filas),
              "motivos_exclusion": dict(motivos), "por_combinacion": filas}
    a.salida.write_text(json.dumps(salida, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return 0 if all(x["cumple_minimo"] and x.get("cumple_p6_on", True) for x in filas) else 2


if __name__ == "__main__":
    raise SystemExit(main())
