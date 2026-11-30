#!/usr/bin/env python3
"""Explica las anclas observadas al final de J7-B2 con el paquete saneado."""
import argparse
import csv
import json
from pathlib import Path


def leer_jsonl(ruta):
    return [json.loads(l) for l in ruta.read_text(encoding="utf-8").splitlines() if l.strip()]


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--paquete", type=Path, required=True)
    p.add_argument("--salida", type=Path, required=True)
    a = p.parse_args()
    id_ = a.paquete.name
    pruebas = a.paquete / "pruebas" / id_
    gen = pruebas / "generador" / id_
    with (pruebas / "extraccion/ventanas_meta.csv").open(newline="", encoding="utf-8") as f:
        ventanas = list(csv.DictReader(f))
    fases = (("N017", "reducido", 9360, 9720),
             ("N018", "base", 9720, 9900),
             ("N019", "reducido", 9900, 10080))
    tabla = []
    for i in range(1, 7):
        perfil = f"P{i}"
        tx = leer_jsonl(gen / f"transacciones-{perfil}.jsonl")
        for fase, nivel, desde, hasta in fases:
            t = [x for x in tx if desde <= float(x["inicio_t_s"]) < hasta]
            v = [x for x in ventanas if x["bloque_id"] == "J7-B2" and x["perfil"] == perfil
                 and x["nivel"] == nivel and desde <= float(x["t_programa_s"]) < hasta]
            utiles = [x for x in v if x["excluir_entrenamiento"].lower() == "false"
                      and x["cruza_nivel"].lower() == "false"]
            tabla.append({"fase": fase, "perfil": perfil, "nivel": nivel,
                          "transacciones": len(t), "ventanas_observadas": len(v),
                          "anclas_utiles": len(utiles),
                          "anclas_on_p6": sum(x["p6_on"] == "on" for x in utiles) if perfil == "P6" else None,
                          "anclas_con_tx": sum(int(x["tx_en_ventana"]) > 0 for x in utiles)})
    eventos_p6 = leer_jsonl(gen / "eventos-P6.jsonl")
    salida = {"id": id_, "bloque": "J7-B2", "fases": tabla,
              "p6_final": [e for e in eventos_p6 if float(e.get("t_s", e.get("borde_s", -1))) >= 9900],
              "interpretacion": "La auditoría estática cuenta posiciones de reloj posibles; el extractor emite filas solo con actividad observada. En N019/P6 la pausa reducida supera los 60 s ON, se corta en el borde y luego hay 120 s OFF: cero transacciones y cero filas de esa fase."}
    a.salida.write_text(json.dumps(salida, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps({"fases": len(tabla), "p6_n019": next(x for x in tabla if x["fase"] == "N019" and x["perfil"] == "P6")}, ensure_ascii=False))


if __name__ == "__main__":
    main()
