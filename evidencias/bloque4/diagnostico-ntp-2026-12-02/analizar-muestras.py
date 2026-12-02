#!/usr/bin/env python3
"""Recalcula aportes de red sin alterar el evaluador ni sus umbrales."""
import json
import statistics
from pathlib import Path

base = Path(__file__).resolve().parent
raiz = base.parents[2]
anteriores = raiz / "evidencias/bloque4/fuente-comun-dc1-2026-12-02"


def leer(ruta):
    return json.loads(ruta.read_text(encoding="utf-8-sig"))


def resumen(ruta):
    datos = leer(ruta)
    muestras = datos["muestras"]
    validas = [x for x in muestras if "error" not in x]
    incertidumbres = [x["incertidumbre_red_ms"] for x in validas]
    return {"ruta": str(ruta.relative_to(raiz)).replace("\\", "/"),
            "validas": len(validas), "total": len(muestras),
            "errores": [x.get("error") for x in muestras if "error" in x],
            "incertidumbre_por_muestra_ms": incertidumbres,
            "incertidumbre_min_med_max_ms": [min(incertidumbres),
                                                statistics.median(incertidumbres),
                                                max(incertidumbres)],
            "strata": sorted({x["stratum"] for x in validas}),
            "refids": sorted({x["refid_hex"] for x in validas})}


intentos = {}
for numero, marca in ((1, 1796187180), (2, 1796187720)):
    carpeta = anteriores / f"intento{numero}"
    s = carpeta / f"tanda-{marca}-sensor.json"
    d = carpeta / f"tanda-{marca}-dc1.json"
    intentos[f"intento{numero}"] = {"sensor": resumen(s), "dc1": resumen(d)}

s = leer(anteriores / "intento2/tanda-1796187720-sensor.json")["muestras"]
d = leer(anteriores / "intento2/tanda-1796187720-dc1.json")["muestras"]
pares = []
for a in s:
    for b in d:
        separacion = abs(a["mitad_local_epoch"] - b["mitad_local_epoch"])
        if separacion > .02:
            continue
        deriva = separacion * 2  # dos relojes × 1000 ppm, en ms
        pares.append({"sensor_i": a["i"], "dc1_i": b["i"],
                      "sensor_red_ms": a["incertidumbre_red_ms"],
                      "dc1_red_ms": b["incertidumbre_red_ms"],
                      "separacion_s": separacion, "deriva_ms": deriva,
                      "total_ms": a["incertidumbre_red_ms"] +
                                  b["incertidumbre_red_ms"] + deriva})
intentos["intento2"]["pares_20ms"] = pares

rutas = {nombre: resumen(base / "rutas" / f"{nombre}.json")
         for nombre in ("sensor-vip60", "sensor-vip10", "dc1-vip10")}
resultado = {"tipo": "sondas técnicas reales; fuera del conjunto de investigación",
             "limite_diagnostico_ms": .25, "deriva_asumida_ppm_por_reloj": 1000,
             "intentos_conservados": intentos, "serie_acotada": rutas,
             "tx_software": {nombre: leer(base / "rutas" / f"{nombre}-txsoftware.json")
                             for nombre in ("sensor", "dc1")}}
(base / "analisis-muestras.json").write_bytes(
    (json.dumps(resultado, ensure_ascii=False, indent=2) + "\n").encode("utf-8"))
print("pares intento2:", len(pares), "mínimo:", min(x["total_ms"] for x in pares))
