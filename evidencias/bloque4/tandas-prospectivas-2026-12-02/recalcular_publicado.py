#!/usr/bin/env python3
"""Recalcula las tandas guardadas desde la capa saneada, sin nuevas sondas."""
import argparse
import json
from pathlib import Path
import statistics
import sys

REPO = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(REPO / "operacion"))
import auditar_ntp_kernel as ntp  # noqa: E402
import regla_temporal_prospectiva as regla  # noqa: E402
import validar_reloj_vips as vip  # noqa: E402


def cargar(p):
    return json.loads(p.read_text(encoding="utf-8-sig"))


def calcular(base):
    control, fallo = cargar(base / "control.json"), cargar(base / "fallo.json")
    vips = [json.loads(x) for x in (base / "vigilante-vips.jsonl").read_text(
        encoding="utf-8-sig").splitlines() if x.strip()]
    tandas = []
    for t in control["tandas"]:
        rs, rd = (base / f"tanda-{t}-sensor.json", base / f"tanda-{t}-dc1.json")
        if not rs.is_file() or not rd.is_file():
            tandas.append({"previsto_epoch": t, "estado": "ausente"})
            continue
        s, d = cargar(rs), cargar(rd)
        identidad = vip.validar(vips, t, t + 30)
        auditoria = ntp.auditar(s, d, modo="vip_mismo_reloj", evidencia_vips=identidad)
        operativa = regla.evaluar_tanda(auditoria, s, d)
        oficial = base / f"tanda-{t}-auditoria.json"
        original = cargar(oficial) if oficial.is_file() else None
        campos = ("intervalo_sin_deriva_ms", "incertidumbre_total_ms",
                  "par_elegido", "pares", "estado")
        coincide = (original["estado_tanda"] == auditoria["estado_tanda"] and
                    all(original["comparacion"].get(k) == auditoria["comparacion"].get(k)
                        for k in campos) and
                    all(original[k] == auditoria[k] for k in ("sensor1", "dc1")) and
                    original["comparacion"]["identidad_vips"]["estado"] == identidad["estado"]
                    if original else None)
        tandas.append({"previsto_epoch": t,
                       "estado": "auditada_original" if original else "recalculada_post_aborto",
                       "muestras_sensor": len(s["muestras"]),
                       "muestras_dc1": len(d["muestras"]),
                       "identidad_vips": identidad["estado"],
                       "pares": auditoria["comparacion"].get("pares"),
                       "incertidumbre_total_ms": auditoria["comparacion"].get(
                           "incertidumbre_total_ms"),
                       "intervalo_dc1_menos_sensor_ms": auditoria["comparacion"].get(
                           "intervalo_sin_deriva_ms"),
                       "estado_puerta_025_calculado": auditoria["estado_tanda"],
                       "estado_operativo_calculado": operativa["estado"],
                       "uso": ("auditoría original de esa tanda; no aprueba la serie" if original
                               else "pares recalculados tras aborto; no aprueba la tanda ni la serie"),
                       "coincide_auditoria_original_en_campos_estables": coincide})
    sensor = [json.loads(x) for x in (base / "vigilante-sensor.jsonl").read_text(
        encoding="utf-8-sig").splitlines() if x.strip()]
    lecturas = [x["lectura_bracket_ns"] for x in sensor]
    alertas = [{"wall_ns": x["wall_ns"], "lectura_bracket_ns": x["lectura_bracket_ns"],
                "alerta": x["alerta"]} for x in sensor if x.get("alerta")]
    return {"id": control["id"], "regla": control["regla"],
            "estado": "no_apta" if alertas else "indeterminada", "motivo": fallo["motivo"],
            "tandas": tandas,
            "vigilante_sensor": {"lecturas": len(sensor),
                                 "mediana_bracket_ns": statistics.median(lecturas),
                                 "max_bracket_ns": max(lecturas), "alertas": alertas},
            "historica_025_completa": "no_aprobada; tercera tanda ausente y aborto de vigilancia",
            "c10_formal": "no_evaluado_ni_modificado",
            "atribucion_causal": "no_evaluada; cotas de laboratorio ausentes",
            "limite": "segunda tanda calculada después del aborto; no es una auditoría oficial"}


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("capa_saneada", type=Path)
    p.add_argument("salida", type=Path)
    a = p.parse_args()
    if a.salida.exists():
        p.error("salida ya existe")
    a.salida.write_text(json.dumps(calcular(a.capa_saneada), ensure_ascii=False,
                                  indent=2) + "\n", encoding="utf-8", newline="\n")
