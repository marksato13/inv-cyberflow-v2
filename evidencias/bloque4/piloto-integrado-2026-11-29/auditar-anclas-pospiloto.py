#!/usr/bin/env python3
"""Audita las 8 combinaciones bajo mínimo y las 7 sin tx útil desde el extracto publicado."""
from __future__ import annotations

import argparse
import collections
import csv
import json
from pathlib import Path


def jsonl(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def resumir(paquete: Path, estatica: Path) -> dict:
    ident = paquete.name
    pruebas = paquete / "pruebas" / ident
    generador = pruebas / "generador" / ident
    programa = json.loads((generador / "programa.json").read_text(encoding="utf-8"))
    esperado = json.loads(estatica.read_text(encoding="utf-8"))
    with (pruebas / "extraccion" / "ventanas_meta.csv").open(newline="", encoding="utf-8") as f:
        ventanas = list(csv.DictReader(f))
    tx = {f"P{i}": jsonl(generador / f"transacciones-P{i}.jsonl") for i in range(1, 7)}
    eventos = {f"P{i}": jsonl(generador / f"eventos-P{i}.jsonl") for i in range(1, 7)}
    casos = []
    for anterior in esperado["por_bloque_perfil_nivel"]:
        bloque, perfil, nivel = (anterior[k] for k in ("bloque", "perfil", "nivel"))
        b = next(x for x in programa["bloques"] if x["id"] == bloque)
        filas = [v for v in ventanas if (v["bloque_id"], v["perfil"], v["nivel"]) == (bloque, perfil, nivel)]
        utiles = [v for v in filas if v["excluir_entrenamiento"].lower() == "false"
                  and v["cruza_nivel"].lower() == "false"]
        con_tx = [v for v in utiles if int(v["tx_en_ventana"]) > 0]
        bajo_min = len(utiles) < anterior["anclas_min"]
        sin_tx = not con_tx
        if not (bajo_min or sin_tx):
            continue
        transacciones = [x for x in tx[perfil] if x["bloque_id"] == bloque and x["nivel"] == nivel]
        activas = [v for v in filas if int(v["n_paquetes_ventana"]) + int(v["n_eventos_l7_ventana"]) > 0]
        motivos = collections.Counter(
            motivo for v in filas for motivo in v["motivos_exclusion"].split(";") if motivo)
        fases = []
        for n in programa["niveles"]:
            if n["perfiles"][perfil] != nivel:
                continue
            ini, fin = max(n["inicio_s"], b["inicio_s"]), min(n["fin_s"], b["fin_s"])
            if ini >= fin:
                continue
            vf = [v for v in filas if ini <= float(v["t_programa_s"]) < fin]
            uf = [v for v in utiles if ini <= float(v["t_programa_s"]) < fin]
            tf = [x for x in transacciones if ini <= float(x["inicio_t_s"]) < fin]
            af = [v for v in activas if ini <= float(v["t_programa_s"]) < fin]
            pausas = [e for e in eventos[perfil] if e.get("tipo") == "pausa_cortada"
                      and ini < float(e["t_s"]) <= fin]
            fases.append({"fase": n["id"], "desde_s": ini, "hasta_s": fin,
                          "duracion_s": fin - ini, "filas_emitidas": len(vf),
                          "filas_utiles": len(uf),
                          "filas_utiles_con_tx": sum(int(v["tx_en_ventana"]) > 0 for v in uf),
                          "filas_con_actividad": len(af),
                          "primera_actividad_s": min((float(v["t_programa_s"]) for v in af), default=None),
                          "ultima_actividad_s": max((float(v["t_programa_s"]) for v in af), default=None),
                          "tx_iniciadas": len(tf),
                          "primera_tx_s": min((float(x["inicio_t_s"]) for x in tf), default=None),
                          "ultima_tx_s": max((float(x["inicio_t_s"]) for x in tf), default=None),
                          "pausas_cortadas": len(pausas),
                          "pausa_max_s": max((float(e["espera_s"]) for e in pausas), default=None),
                          "anterior_tx_perfil_s": max((float(x["inicio_t_s"]) for x in tx[perfil]
                                                        if float(x["inicio_t_s"]) < ini), default=None),
                          "siguiente_tx_perfil_s": min((float(x["inicio_t_s"]) for x in tx[perfil]
                                                         if float(x["inicio_t_s"]) >= fin), default=None),
                          "p6_on_utiles": sum(v["p6_on"] == "on" for v in uf) if perfil == "P6" else None})
        casos.append({"bloque": bloque, "perfil": perfil, "nivel": nivel,
                      "bajo_minimo": bajo_min, "sin_tx_en_ventana_util": sin_tx,
                      "posiciones_estaticas_min": anterior["anclas_min"],
                      "posiciones_estaticas_max": anterior["anclas_max"],
                      "filas_emitidas": len(filas),
                      "filas_excluidas": sum(v["excluir_entrenamiento"].lower() == "true" for v in filas),
                      "filas_cruzan_nivel": sum(v["cruza_nivel"].lower() == "true" for v in filas),
                      "motivos_exclusion": dict(motivos), "filas_utiles": len(utiles),
                      "filas_utiles_con_tx": len(con_tx),
                      "filas_con_actividad": len(activas),
                      "filas_cero": len(filas) - len(activas),
                      "filas_excluidas_con_tx": sum(v["excluir_entrenamiento"].lower() == "true"
                                                   and int(v["tx_en_ventana"]) > 0 for v in filas),
                      "tx_iniciadas_en_combinacion": len(transacciones),
                      "primera_fila_s": min((float(v["t_programa_s"]) for v in filas), default=None),
                      "ultima_fila_s": max((float(v["t_programa_s"]) for v in filas), default=None),
                      "primera_util_s": min((float(v["t_programa_s"]) for v in utiles), default=None),
                      "ultima_util_s": max((float(v["t_programa_s"]) for v in utiles), default=None),
                      "p6_on_estaticas_min": anterior.get("p6_on_min"),
                      "p6_on_utiles": sum(v["p6_on"] == "on" for v in utiles) if perfil == "P6" else None,
                      "fases": fases})
    return {"id": ident, "fuentes": ["auditoria-anclas-estatica.json", "extraccion/ventanas_meta.csv",
                                      "generador/programa.json", "generador/transacciones-P*.jsonl",
                                      "generador/eventos-P*.jsonl"],
            "metodo": "Las posiciones son posibilidades del reloj de 10 s; el extractor emite filas desde la primera hasta la última observación de cada IP, incluso ceros en pausas. Las pausas no excluyen; E1 y cruces sí. tx_en_ventana procede de ventanas_meta.csv.",
            "casos_bajo_minimo": sum(c["bajo_minimo"] for c in casos),
            "casos_sin_tx_util": sum(c["sin_tx_en_ventana_util"] for c in casos),
            "casos_union": len(casos), "casos": casos}


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--paquete", required=True, type=Path)
    p.add_argument("--estatica", required=True, type=Path)
    p.add_argument("--salida", required=True, type=Path)
    a = p.parse_args()
    resultado = resumir(a.paquete, a.estatica)
    a.salida.write_text(json.dumps(resultado, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps({k: resultado[k] for k in ("casos_bajo_minimo", "casos_sin_tx_util", "casos_union")}))


if __name__ == "__main__":
    main()
