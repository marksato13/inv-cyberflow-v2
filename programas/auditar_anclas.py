#!/usr/bin/env python3
"""Audita las ventanas que E1 y metadatos dejan utilizables antes de generar tráfico."""
import argparse
import json
import math
import sys
from collections import defaultdict
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "extraccion"))
import extraer_v2 as ex


def tramo(tramos, t):
    return next((r for r in tramos if r["inicio_s"] <= t < r["fin_s"]), None)


def auditar(prog):
    """Cuenta por bloque, perfil y nivel para cada fase del reloj de 10 s."""
    resultados = []
    for fase in range(10):
        inicio = float(fase)
        fronteras = [inicio + b["inicio_s"] for b in prog["bloques"][1:]]
        cuentas = defaultdict(int)
        total_e1 = 0
        anchor = (math.floor(inicio / 10) + 1) * 10
        while anchor <= inicio + prog["duracion_s"]:
            # cerrar_v2.sh usa el modo continuo predeterminado del extractor.
            indice, motivo, _ = ex.marcar(anchor, inicio, fronteras)
            trel = anchor - inicio
            bloque = tramo(prog["bloques"], trel - 5)
            dentro = 0 <= trel - 10 and trel <= prog["duracion_s"]
            if motivo or not dentro or bloque is None or indice != prog["bloques"].index(bloque):
                total_e1 += bool(motivo)
                anchor += 10
                continue
            for perfil in prog["perfiles"]:
                nivel = tramo(prog["niveles"], trel - 5)["perfiles"][perfil]
                nivel_ini = tramo(prog["niveles"], max(trel - 10, 0))["perfiles"][perfil]
                if nivel != nivel_ini:
                    continue
                cuentas[(bloque["id"], perfil, nivel)] += 1
                if perfil == "P6" and (trel - 5) % 180 < 60:
                    cuentas[(bloque["id"], perfil, nivel, "on")] += 1
            anchor += 10
        resultados.append({"fase_s": fase, "marcadas_e1": total_e1,
                           "cuentas": cuentas})
    filas = []
    for bloque in prog["bloques"]:
        for perfil in prog["perfiles"]:
            niveles = sorted({n["perfiles"][perfil] for n in prog["niveles"]
                             if n["inicio_s"] < bloque["fin_s"] and n["fin_s"] > bloque["inicio_s"]})
            for nivel in niveles:
                fila = {"bloque": bloque["id"], "perfil": perfil, "nivel": nivel,
                        "anclas_min": min(r["cuentas"][(bloque["id"], perfil, nivel)] for r in resultados),
                        "anclas_max": max(r["cuentas"][(bloque["id"], perfil, nivel)] for r in resultados)}
                if perfil == "P6":
                    fila["p6_on_min"] = min(r["cuentas"][(bloque["id"], perfil, nivel, "on")]
                                             for r in resultados)
                filas.append(fila)
    return {"programa_id": prog["programa_id"], "duracion_s": prog["duracion_s"],
            "guarda_e1_s": ex.GUARDA_ESTADO_S, "paso_s": 10,
            "fases_probadas_s": list(range(10)), "por_bloque_perfil_nivel": filas,
            "min_anclas": min(f["anclas_min"] for f in filas),
            "min_p6_on": min(f["p6_on_min"] for f in filas if f["perfil"] == "P6")}


def main():
    p = argparse.ArgumentParser()
    p.add_argument("programa", type=Path)
    p.add_argument("--salida", type=Path)
    a = p.parse_args()
    resultado = auditar(json.loads(a.programa.read_text(encoding="utf-8")))
    salida = json.dumps(resultado, indent=2, ensure_ascii=False) + "\n"
    if a.salida:
        a.salida.write_text(salida, encoding="utf-8")
    else:
        print(salida, end="")


if __name__ == "__main__":
    main()
