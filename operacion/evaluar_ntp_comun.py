#!/usr/bin/env python3
"""Evalúa cota de red de dos sondas NTP a una referencia común."""
import argparse
import json
from pathlib import Path


def evaluar(sensor, dc1, max_separacion_s=2, deriva_max_ppm=None,
            sin_saltos_comprobado=False, modo="misma_ip", evidencia_vips=None):
    if modo not in ("misma_ip", "vip_mismo_reloj"):
        raise ValueError("modo NTP desconocido")
    if modo == "misma_ip" and sensor["referencia"] != dc1["referencia"]:
        raise ValueError("referencias NTP distintas")
    if modo == "vip_mismo_reloj" and (sensor["referencia"], dc1["referencia"]) != (
            "10.10.60.1", "10.10.10.1"):
        return {"estado": "reloj_distinto", "motivo": "par de VIP inesperado",
                "referencias": [sensor["referencia"], dc1["referencia"]]}
    if modo == "vip_mismo_reloj" and not evidencia_vips:
        evidencia_vips = {"estado": "indeterminado", "problemas": [],
                          "insuficiencias": ["identidad/CARP/continuidad no aportada"]}
    s = [x for x in sensor["muestras"] if "error" not in x]
    d = [x for x in dc1["muestras"] if "error" not in x]
    pares = [(a, b) for a in s for b in d
             if abs(a["mitad_local_epoch"] - b["mitad_local_epoch"]) <= max_separacion_s]
    if not pares:
        estado = ("reloj_distinto" if modo == "vip_mismo_reloj" and
                  evidencia_vips.get("estado") == "fallo" else "indeterminado" if
                  modo == "vip_mismo_reloj" else "insuficiente")
        return {"referencia": sensor["referencia"], "referencia_dc1": dc1["referencia"], "pares": 0,
                "estado": estado, "motivo": "sin sondas válidas próximas",
                "identidad_vips": evidencia_vips if modo == "vip_mismo_reloj" else None}
    def incertidumbre_total(par):
        a, b = par
        red = a["incertidumbre_red_ms"] + b["incertidumbre_red_ms"]
        if deriva_max_ppm is None:
            return red
        separacion = abs(a["mitad_local_epoch"] - b["mitad_local_epoch"])
        return red + separacion * 2 * deriva_max_ppm / 1000

    a, b = min(pares, key=incertidumbre_total)
    inferior = a["intervalo_offset_ms"][0] - b["intervalo_offset_ms"][1]
    superior = a["intervalo_offset_ms"][1] - b["intervalo_offset_ms"][0]
    red = a["incertidumbre_red_ms"] + b["incertidumbre_red_ms"]
    separacion = abs(a["mitad_local_epoch"] - b["mitad_local_epoch"])
    # Cada reloj puede derivar en sentido opuesto: la cota relativa es la suma.
    deriva = (separacion * 2 * deriva_max_ppm / 1000
              if deriva_max_ppm is not None else None)
    total = incertidumbre_total((a, b)) if deriva is not None else None
    if red >= 0.25 or total is not None and total >= 0.25:
        estado, motivo = "no_viable", "cota total excede 0,25 ms"
    elif deriva is None or not sin_saltos_comprobado:
        estado, motivo = "deriva_pendiente", "falta cota de deriva o continuidad de relojes"
    else:
        estado, motivo = "viable_condicionado", "cota bajo 0,25 ms si se mantiene continuidad"
    hallazgos = []
    if modo == "vip_mismo_reloj":
        if evidencia_vips.get("estado") != "valido":
            hallazgos.extend(evidencia_vips.get("problemas", []))
            hallazgos.extend(evidencia_vips.get("insuficiencias", []))
            if evidencia_vips.get("estado") == "fallo":
                estado, motivo = "reloj_distinto", "identidad o CARP cambió"
            elif estado != "no_viable":
                estado, motivo = "indeterminado", "reloj común insuficientemente acreditado"
    return {"referencia": sensor["referencia"], "referencia_dc1": dc1["referencia"],
            "modo": modo, "identidad_vips": evidencia_vips if modo == "vip_mismo_reloj" else None,
            "hallazgos": hallazgos, "pares": len(pares),
            "muestras_validas": {"sensor1": len(s), "dc1": len(d)},
            "par_elegido": {"sensor1_i": a["i"], "dc1_i": b["i"],
                             "separacion_s": separacion},
            "dc1_menos_sensor_aprox_ms": (inferior + superior) / 2,
            "intervalo_sin_deriva_ms": [inferior, superior],
            "incertidumbre_red_minima_ms": red,
            "deriva_max_ppm_por_reloj_asumida": deriva_max_ppm,
            "deriva_relativa_max_ppm": (2 * deriva_max_ppm
                                        if deriva_max_ppm is not None else None),
            "continuidad_relojes_comprobada": sin_saltos_comprobado,
            "incertidumbre_separacion_temporal_ms": deriva,
            "incertidumbre_total_ms": total,
            "objetivo_diagnostico_ms": 0.25,
            "estado": estado, "motivo": motivo}


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("sensor", type=Path)
    p.add_argument("dc1", type=Path)
    p.add_argument("salida", type=Path)
    p.add_argument("--max-separacion-s", type=float, default=2)
    p.add_argument("--deriva-max-ppm", type=float)
    p.add_argument("--sin-saltos-comprobado", action="store_true")
    p.add_argument("--modo", choices=("misma_ip", "vip_mismo_reloj"), default="misma_ip")
    p.add_argument("--evidencia-vips", type=Path)
    a = p.parse_args()
    if a.deriva_max_ppm is not None and a.deriva_max_ppm <= 0:
        p.error("deriva-max-ppm debe ser positiva")
    datos = evaluar(json.loads(a.sensor.read_text(encoding="utf-8-sig")),
                    json.loads(a.dc1.read_text(encoding="utf-8-sig")),
                    a.max_separacion_s, a.deriva_max_ppm,
                    a.sin_saltos_comprobado, a.modo,
                    json.loads(a.evidencia_vips.read_text(encoding="utf-8-sig"))
                    if a.evidencia_vips else None)
    a.salida.write_text(json.dumps(datos, ensure_ascii=False, indent=2) + "\n",
                        encoding="utf-8")
