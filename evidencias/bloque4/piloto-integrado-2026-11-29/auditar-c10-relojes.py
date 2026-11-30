#!/usr/bin/env python3
"""Contrasta el desplazamiento C10 con las dos instantáneas NTP conservadas.

Las instantáneas usan servidores y herramientas distintos; sus offsets no se
restan para declarar una causa ni para corregir el criterio de 5 ms.
"""
import argparse
import json
import re
from pathlib import Path


def unico(patron, texto, fuente):
    encontrado = re.search(patron, texto, re.M)
    if encontrado is None:
        raise ValueError(f"falta {patron} en {fuente}")
    return encontrado


def leer(pruebas, momento, equipo):
    nombre = f"relojes-{momento}-{equipo}.txt"
    texto = (pruebas / "registros" / nombre).read_text(encoding="utf-8")
    sinc = unico(r"^NTPSynchronized=(\w+)", texto, nombre).group(1)
    if equipo == "sensor1":
        servidor = unico(r"^\s*Server: (.+)$", texto, nombre).group(1)
        offset_us = int(unico(r"^\s*Offset: ([+-]?\d+)us$", texto, nombre).group(1))
        return {"fuente": nombre, "sincronizado": sinc == "yes", "referencia": servidor,
                "offset_informado_us": offset_us}
    referencia = unico(r"^Reference ID\s*:\s*(.+)$", texto, nombre).group(1)
    medida = unico(r"^System time\s*:\s*([0-9.]+) seconds (slow|fast) of NTP time$", texto, nombre)
    micros = float(medida.group(1)) * 1_000_000
    if medida.group(2) == "slow":
        micros = -micros
    return {"fuente": nombre, "sincronizado": sinc == "yes", "referencia": referencia,
            "system_time_vs_ntp_us": round(micros, 3)}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--paquete", type=Path, required=True)
    p.add_argument("--c10", type=Path, required=True)
    p.add_argument("--salida", type=Path, required=True)
    a = p.parse_args()
    pruebas = a.paquete / "pruebas" / a.paquete.name
    c10 = json.loads(a.c10.read_text(encoding="utf-8"))
    assert c10["id"] == a.paquete.name and len(c10["bloques"]) == 14
    primero, ultimo = c10["bloques"][0], c10["bloques"][-1]
    inicial = {e: leer(pruebas, "inicio", e) for e in ("sensor1", "10.10.10.20")}
    final = {e: leer(pruebas, "fin", e) for e in ("sensor1", "10.10.10.20")}
    resultado = {"id": a.paquete.name,
                 "nota": "Instantáneas NTP no simultáneas y de referencias distintas; no identifican por sí solas el origen del desfase aparente ni permiten restar un offset.",
                 "relojes_inicio": inicial, "relojes_fin": final,
                 "cambio_instantaneas_us": {
                     "sensor1_offset_informado": final["sensor1"]["offset_informado_us"] - inicial["sensor1"]["offset_informado_us"],
                     "dc1_system_time_vs_ntp": round(final["10.10.10.20"]["system_time_vs_ntp_us"] - inicial["10.10.10.20"]["system_time_vs_ntp_us"], 3)},
                 "desplazamiento_mediana_firmada_ms": {
                     "consulta_j1b1": primero["mediana_consulta_firmada_ms"],
                     "consulta_j7b2": ultimo["mediana_consulta_firmada_ms"],
                     "consulta_cambio": round(ultimo["mediana_consulta_firmada_ms"] - primero["mediana_consulta_firmada_ms"], 6),
                     "respuesta_j1b1": primero["mediana_respuesta_firmada_ms"],
                     "respuesta_j7b2": ultimo["mediana_respuesta_firmada_ms"],
                     "respuesta_cambio": round(ultimo["mediana_respuesta_firmada_ms"] - primero["mediana_respuesta_firmada_ms"], 6),
                     "respuesta_menos_consulta_j1b1": round(primero["mediana_respuesta_firmada_ms"] - primero["mediana_consulta_firmada_ms"], 6),
                     "respuesta_menos_consulta_j7b2": round(ultimo["mediana_respuesta_firmada_ms"] - ultimo["mediana_consulta_firmada_ms"], 6)}}
    a.salida.write_text(json.dumps(resultado, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps(resultado["desplazamiento_mediana_firmada_ms"]))


if __name__ == "__main__":
    main()
