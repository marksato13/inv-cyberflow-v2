#!/usr/bin/env python3
"""Diagnóstico por bloque del C10 del piloto; no reevalúa su dictamen formal."""
from __future__ import annotations

import argparse
import datetime as dt
import json
import math
import statistics
from pathlib import Path


def mediana_ms(valores: list[float]) -> float | None:
    return round(statistics.median(valores) * 1000, 6) if valores else None


def utc(epoch: float) -> str:
    return dt.datetime.fromtimestamp(epoch, dt.timezone.utc).isoformat()


def calcular(paquete: Path) -> dict:
    ident = paquete.name
    p = paquete / "pruebas" / ident
    c = paquete / "capturas" / ident
    g = p / "generador" / ident
    informe = json.loads((p / "calidad-contraste-dns.json").read_text(encoding="utf-8"))
    man = json.loads((c / "manifiesto.json").read_text(encoding="utf-8"))
    lanzamiento = json.loads((p / "registros" / "lanzamiento.json").read_text(encoding="utf-8"))
    programa = json.loads((g / "programa.json").read_text(encoding="utf-8"))
    if man["ejecucion"] != ident or informe["parametros"].get("pcap_dc1") is not True or informe["parametros"].get("registro_v1") is not False:
        raise ValueError("fuentes C10 ajenas a esta ejecución o sin PCAP independiente de DC1")
    inicio = dt.datetime.fromisoformat(man["inicio"].replace("Z", "+00:00")).timestamp()
    fin = dt.datetime.fromisoformat(man["fin"].replace("Z", "+00:00")).timestamp()
    t0 = float(lanzamiento["real"]["generador_inicio_epoch"])
    pares = []
    descartados = {"estado": 0, "instantes": 0, "id": 0}
    for r in informe["por_transaccion"]:
        if r.get("ejecucion_id") != ident:
            descartados["id"] += 1
            continue
        if r.get("estado") != "comprobado":
            descartados["estado"] += 1
            continue
        i = r.get("instantes") or {}
        v = [i.get(k) for k in ("dc1_consulta", "sensor1_consulta_primera", "dc1_respuesta", "sensor1_respuesta_primera")]
        if not all(isinstance(x, (int, float)) and not isinstance(x, bool) and math.isfinite(x)
                   and inicio <= x <= fin for x in v):
            descartados["instantes"] += 1
            continue
        pares.append({"t": v[0], "consulta_s": v[0] - v[1], "respuesta_s": v[2] - v[3]})
    bloques = []
    for b in programa["bloques"]:
        desde, hasta = t0 + b["inicio_s"], t0 + b["fin_s"]
        grupo = [r for r in pares if desde <= r["t"] < hasta]
        consulta = [r["consulta_s"] for r in grupo]
        respuesta = [r["respuesta_s"] for r in grupo]
        ambos = [abs(v) for r in grupo for v in (r["consulta_s"], r["respuesta_s"])]
        dur = hasta - desde
        q1 = [abs(v) for r in grupo if r["t"] < desde + dur / 4 for v in (r["consulta_s"], r["respuesta_s"])]
        q4 = [abs(v) for r in grupo if r["t"] >= desde + 3 * dur / 4 for v in (r["consulta_s"], r["respuesta_s"])]
        bloques.append({"id": b["id"], "desde_s": b["inicio_s"], "hasta_s": b["fin_s"],
                        "desde_utc": utc(desde), "hasta_utc": utc(hasta),
                        "transacciones": len(grupo), "pares": len(ambos),
                        "primera_consulta_utc": utc(min(r["t"] for r in grupo)) if grupo else None,
                        "ultima_consulta_utc": utc(max(r["t"] for r in grupo)) if grupo else None,
                        "cubre_primer_ultimo_cuarto": bool(grupo) and
                        min(r["t"] for r in grupo) <= desde + dur / 4 and
                        max(r["t"] for r in grupo) >= desde + 3 * dur / 4,
                        "mediana_abs_ms": mediana_ms(ambos),
                        "mediana_firmada_ms": mediana_ms(consulta + respuesta),
                        "mediana_consulta_firmada_ms": mediana_ms(consulta),
                        "mediana_respuesta_firmada_ms": mediana_ms(respuesta),
                        "mediana_abs_primer_cuarto_ms": mediana_ms(q1),
                        "mediana_abs_ultimo_cuarto_ms": mediana_ms(q4),
                        "transacciones_primer_cuarto": sum(r["t"] < desde + dur / 4 for r in grupo),
                        "transacciones_ultimo_cuarto": sum(r["t"] >= desde + 3 * dur / 4 for r in grupo),
                        "supera_umbral_5ms_solo_diagnostico": bool(ambos) and statistics.median(ambos) > 0.005})
    globales = [abs(v) for r in pares for v in (r["consulta_s"], r["respuesta_s"])]
    return {"id": ident, "tipo": "diagnostico_por_bloque_del_piloto_no_dictamen_c10",
            "fuentes": ["calidad-contraste-dns.json", "capturas/manifiesto.json",
                        "registros/lanzamiento.json", "generador/programa.json"],
            "regla_muestreo": "Mismo filtro de pares comprobados, finitos y dentro de captura que desfase_dc1_ejecucion(); bloques [t0+inicio_s,t0+fin_s) por instante de consulta DC1. Se informan medianas absolutas de consulta y respuesta juntas. La exigencia por bloque aplica solo a 49 h.",
            "inicio_generador_epoch": t0, "inicio_captura_epoch": inicio,
            "fin_captura_epoch": fin, "transacciones_validas": len(pares),
            "pares_validos": len(globales), "mediana_abs_global_ms": mediana_ms(globales),
            "descartados": descartados, "bloques": bloques}


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--paquete", type=Path, required=True)
    p.add_argument("--salida", type=Path, required=True)
    a = p.parse_args()
    resultado = calcular(a.paquete)
    a.salida.write_text(json.dumps(resultado, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"global_ms": resultado["mediana_abs_global_ms"],
                      "primeros_cuatro_ms": [b["mediana_abs_ms"] for b in resultado["bloques"][:4]],
                      "bloques_mayores_5ms": [b["id"] for b in resultado["bloques"] if b["supera_umbral_5ms_solo_diagnostico"]]}))


if __name__ == "__main__":
    main()
