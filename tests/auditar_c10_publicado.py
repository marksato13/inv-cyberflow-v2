#!/usr/bin/env python3
"""Reevalúa C10 en las entradas históricas publicadas, sin modificar sus dictámenes originales."""
import json
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "operacion"))
import revisar_criterios as rc


def main():
    base = RAIZ / "evidencias" / "bloque1" / "entradas-r4"
    salida = {}
    for etiqueta in ("VD2", "VD3", "VD4", "VD6"):
        carpetas = sorted(base.glob("V2-%s-*" % etiqueta))
        if len(carpetas) != 1:
            raise RuntimeError("se esperaba exactamente una entrada publicada para " + etiqueta)
        raiz = carpetas[0]
        identificador = raiz.name
        P = raiz / "pruebas" / identificador
        CAP = raiz / "capturas" / identificador
        E, G = P / "registros", P / "generador" / identificador
        r = rc.c10(P, E, G, CAP)
        dc1 = [c for c in r["comprobaciones"] if c["que"].startswith("DC1-Sensor1")]
        salida[identificador] = {
            "ok": r["ok"], "falta_evidencia": r["falta_evidencia"],
            "pendiente_otra_comprobacion": r["pendiente_otra_comprobacion"],
            "dc1": dc1,
        }
    print(json.dumps(salida, ensure_ascii=False, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
