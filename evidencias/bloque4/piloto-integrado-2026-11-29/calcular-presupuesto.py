#!/usr/bin/env python3
"""Presupuesto técnico de 49 h a partir del piloto; no autoriza la captura."""
import argparse
import json
import math
from pathlib import Path


def leer(ruta):
    return json.loads(Path(ruta).read_text(encoding="utf-8"))


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--evidencias", type=Path, required=True)
    p.add_argument("--fuente-eve-b", type=int, required=True)
    p.add_argument("--fuente-eve-inodo", type=int, required=True)
    p.add_argument("--libre-b", type=int, required=True)
    p.add_argument("--generador-b", type=int, required=True)
    p.add_argument("--salida", type=Path, required=True)
    a = p.parse_args()
    e = a.evidencias
    v = leer(e / "volumen/proyeccion-49h.json")
    m = leer(e / "volumen/manifiesto.json")
    l = leer(e / "volumen/lanzamiento.json")
    r = leer(e / "operacion/resumen-sondeo-referencias.json")
    c = leer(e / "operacion/resumen-cierre.json")
    duracion_49h = 176400
    duracion_captura = r["sondeo"]["hasta"] - r["sondeo"]["desde"]
    duracion_generacion = l["real"]["generador_fin_epoch"] - l["real"]["generador_inicio_epoch"]
    pc = v["proyeccion_49h_b"]["pcap_bytes"]  # sin compresión: cota más conservadora que bytes_gz
    eve = v["proyeccion_49h_b"]["eve_bytes"]
    srv = math.ceil(r["referencias"]["por_equipo"]["srvdmz"]["bytes_fin"]
                    * duracion_49h / duracion_captura * 1.25)
    dc1 = math.ceil(r["referencias"]["por_equipo"]["dc1"]["bytes_fin"]
                    * duracion_49h / duracion_captura * 1.25)
    generador = math.ceil(a.generador_b * duracion_49h / duracion_generacion * 1.25)
    # Márgenes explícitos de 150 s anteriores y 120 s posteriores al programa.
    margenes_captura = math.ceil((m["pcap_bytes"] + m["eve_bytes"]) * 270 / duracion_captura)
    base = pc + eve + eve + srv + dc1 + generador + margenes_captura
    margen_variable = math.ceil(base * 0.25)
    temporales = max(15_000_000_000, c["espacio"]["max_descenso_desde_inicio_b"])
    reserva = 4_000_000_000
    requerido = base + margen_variable + temporales + reserva
    salida = {
        "tipo": "proyeccion_tecnica_no_captura_49h",
        "fuentes": ["volumen/proyeccion-49h.json", "volumen/manifiesto.json",
                    "volumen/lanzamiento.json", "operacion/resumen-sondeo-referencias.json",
                    "operacion/resumen-cierre.json"],
        "duracion_49h_s": duracion_49h,
        "observado": {"captura_s": round(duracion_captura, 3),
                      "generacion_s": round(duracion_generacion, 3),
                      "pcap_sin_comprimir_b": m["pcap_bytes"],
                      "eve_archivada_b": m["eve_bytes"],
                      "pico_descenso_libre_cierre_b": c["espacio"]["max_descenso_desde_inicio_b"],
                      "eve_fuente_actual_b": a.fuente_eve_b,
                      "eve_fuente_inodo": a.fuente_eve_inodo,
                      "libre_actual_b": a.libre_b},
        "partidas_adicionales_requeridas_b": {
            "pcap_cota_sin_comprimir": pc, "eve_fuente_crecimiento": eve,
            "eve_copia_archivada": eve, "referencia_srvdmz": srv,
            "referencia_dc1": dc1, "generador_y_registros": generador,
            "margenes_captura_270_s": margenes_captura,
            "margen_variable_25_pct": margen_variable,
            "trabajo_temporal_cierre": temporales, "reserva_parada": reserva},
        "requerido_b": requerido, "holgura_b": a.libre_b - requerido,
        "cabe_en_capacidad_observada": a.libre_b >= requerido,
        "limites": ["Tasas por patrón medidas solo durante 2 h 48 min; el patrón más corto tiene cuatro minutos puros.",
                    "La EVE fuente existente ya consume espacio y no se suma otra vez al libre actual; se reserva su crecimiento.",
                    "El trabajo temporal conserva la cota previa de 15 GB, aunque el descenso máximo observado fue menor.",
                    "El espacio, la continuidad y las tasas de 49 h se deben comprobar durante esa ejecución; requiere otra autorización."]}
    a.salida.write_text(json.dumps(salida, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({k: salida[k] for k in ("requerido_b", "holgura_b", "cabe_en_capacidad_observada")}))
    return 0 if salida["cabe_en_capacidad_observada"] else 2


if __name__ == "__main__":
    raise SystemExit(main())
