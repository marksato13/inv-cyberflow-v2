#!/usr/bin/env python3
"""Pruebas longitudinales C7/C9/C11/C12/C13 sobre evidencia de una ejecución, sin inferirla de su tipo.

La duración y los catorce bloques son una condición de suficiencia; nunca sustituyen los registros.
Cada función devuelve comprobaciones demostrables y faltantes por separado para conservar la
precedencia de un fallo incluso si otro tramo carece de evidencia.
"""
from __future__ import annotations

import hashlib
import math
from pathlib import Path

import suricata_stats

DURACION_49H_S = 49 * 3600
PERIODO_SUPERVISION_MAX_S = 360  # 300 s nominales + 60 s de holgura documentada
PERFILES = {"P1", "P2", "P3", "P4", "P5", "P6"}


def numero(x):
    return isinstance(x, (int, float)) and not isinstance(x, bool) and math.isfinite(x)


def comp(que, ok, valor=None, fuente=None):
    return {"que": que, "ok": ok, "valor": valor, "fuente": fuente}


def datos(P, E, G, CAP, leer):
    programa, lz, man = (leer(p) for p in (G / "programa.json", E / "lanzamiento.json",
                                          CAP / "manifiesto.json"))
    programa = programa if isinstance(programa, dict) else {}
    lz = lz if isinstance(lz, dict) else {}
    man = man if isinstance(man, dict) else {}
    pd, ld = programa.get("duracion_s"), lz.get("duracion_s")
    if max(pd if numero(pd) else 0, ld if numero(ld) else 0) < DURACION_49H_S and \
            lz.get("tipo_ejecucion") != "captura_definitiva":
        return None  # la ejecución corta no certifica una condición longitudinal
    faltan, comprobaciones = [], []
    bloques = programa.get("bloques")
    dur = pd
    if not numero(dur) or not isinstance(bloques, list):
        faltan.append("programa de 49 h con 14 bloques")
        bloques = []
    else:
        limites = [(b.get("inicio_s"), b.get("fin_s")) for b in bloques if isinstance(b, dict)]
        correcto = (dur == DURACION_49H_S and len(limites) == 14 and
                    all(numero(a) and numero(b) and b > a for a, b in limites) and
                    limites[0][0] == 0 and limites[-1][1] == dur and
                    all(x[1] == y[0] for x, y in zip(limites, limites[1:])))
        comprobaciones.append(comp("programa íntegro de 49 h y 14 bloques contiguos", correcto,
                                   {"duracion_s": dur, "bloques": len(bloques)}, "generador/programa.json"))
        if not correcto:
            bloques = []  # el resto de la auditoría no indexa bloques inválidos
    real = lz.get("real") or {}
    t0, t1 = real.get("generador_inicio_epoch"), real.get("generador_fin_epoch")
    if numero(t0) and numero(t1):
        comprobaciones.append(comp("generación efectiva cubre 49 h", t1 - t0 >= DURACION_49H_S - 60,
                                   round(t1 - t0, 3), "registros/lanzamiento.json"))
    else:
        faltan.append("inicio y fin reales del generador")
        t0 = t1 = None
    try:
        inicio, fin = (suricata_stats.epoch(man[k]) for k in ("inicio", "fin"))
    except (KeyError, TypeError, ValueError):
        inicio = fin = None
        faltan.append("inicio y fin del manifiesto de captura")
    if numero(inicio) and numero(fin) and t0 is not None:
        comprobaciones.append(comp("captura contiene la generación completa", inicio <= t0 and fin >= t1,
                                   {"captura": [inicio, fin], "generacion": [t0, t1]}, "capturas/manifiesto.json"))
    if man and man.get("ejecucion") != P.name:
        comprobaciones.append(comp("manifiesto del mismo ID", False, man.get("ejecucion"),
                                   "capturas/manifiesto.json"))
    return {"bloques": bloques, "t0": t0, "t1": t1, "inicio": inicio, "fin": fin,
            "man": man, "lz": lz, "comprobaciones": comprobaciones, "falta": faltan}


def cobertura(ctx, txs, cob):
    cs, falta = [], []
    if not isinstance(cob, dict):
        return cs, ["cobertura/cobertura.json"]
    filas = cob.get("por_transaccion")
    if not isinstance(filas, list):
        return cs, ["cobertura/por_transaccion"]
    if any(not isinstance(r, dict) for r in filas):
        falta.append("cobertura/por_transaccion contiene filas inválidas")
    por_id = {r.get("transaccion_id"): r for r in filas if isinstance(r, dict)}
    if any(not isinstance(t, dict) for t in txs):
        falta.append("generador/transacciones contiene filas inválidas")
    txs = [t for t in txs if isinstance(t, dict)]
    if not ctx["bloques"]:
        return cs, ["bloques de programa para cobertura"]
    if ctx["t0"] is None:
        return cs, ["inicio real para ubicar transacciones por bloque"]
    for b in ctx["bloques"]:
        bid = b.get("id")
        for perfil in sorted(PERFILES):
            grupo = [t for t in txs if t.get("bloque_id") == bid and t.get("perfil") == perfil and
                     t.get("clase") == "ok"]
            if not grupo:
                falta.append("C7: transacciones válidas de %s/%s" % (bid, perfil))
                continue
            marcas = []
            for t in grupo:
                try:
                    marcas.append(suricata_stats.epoch(t["inicio_utc"]))
                except (KeyError, TypeError, ValueError):
                    falta.append("C7: marca válida de %s/%s" % (bid, perfil))
            if marcas:
                desde, hasta = ctx["t0"] + b["inicio_s"], ctx["t0"] + b["fin_s"]
                cs.append(comp("C7 %s/%s: transacciones dentro del bloque" % (bid, perfil),
                               all(desde <= t < hasta for t in marcas), [min(marcas), max(marcas)],
                               "generador/transacciones, programa.json, lanzamiento.json"))
                if min(marcas) > desde + (hasta - desde) / 4 or max(marcas) < desde + 3 * (hasta - desde) / 4:
                    falta.append("C7: %s/%s sin transacciones al inicio y fin del bloque" % (bid, perfil))
            filas = [por_id.get(t.get("transaccion_id")) for t in grupo]
            if any(r is None for r in filas):
                cs.append(comp("C7 %s/%s: todas las transacciones cubiertas" % (bid, perfil), False,
                               {"esperadas": len(grupo), "presentes": sum(r is not None for r in filas)},
                               "generador/transacciones, cobertura.json"))
                continue
            mal = [r.get("transaccion_id") for r in filas if
                   (r.get("protocolo") in ("http", "https", "tcp") and not r.get("conexion")) or
                   (r.get("protocolo") in ("http", "https", "tcp", "dns") and
                    (not r.get("peticion") or not r.get("respuesta"))) or
                   (r.get("fraccion") is not None and r["fraccion"] < .95)]
            cs.append(comp("C7 %s/%s: cobertura y bytes >=95%%" % (bid, perfil), not mal,
                           {"transacciones": len(grupo), "fallidas": mal[:10]},
                           "generador/transacciones, cobertura.json"))
    return cs, falta


def supervision(ctx, filas, invalidaciones):
    cs, falta = [], []
    suficiencia = {"cobertura_temporal": False, "espacio_completo": False}
    if invalidaciones:
        cs.append(comp("C9: sin invalidaciones", False, len(invalidaciones),
                       "registros/invalidaciones.jsonl"))
    if filas is None:
        return cs, ["registros/supervision.jsonl"], suficiencia
    if any(not isinstance(r, dict) for r in filas):
        falta.append("supervisión contiene filas inválidas")
    filas = [r for r in filas if isinstance(r, dict)]
    inicio, fin = ctx["inicio"], ctx["fin"]
    if not numero(inicio) or not numero(fin):
        return cs, ["intervalo de captura para supervisión"], suficiencia
    sin_marca = any(not numero(r.get("hasta_epoch")) for r in filas)
    if sin_marca:
        falta.append("supervisión: hasta_epoch válido en cada muestra")
    filas = [r for r in filas if numero(r.get("hasta_epoch")) and
             inicio - PERIODO_SUPERVISION_MAX_S <= r["hasta_epoch"] <= fin + PERIODO_SUPERVISION_MAX_S]
    tiempos = [r["hasta_epoch"] for r in filas]
    if not tiempos:
        return cs, falta + ["muestras longitudinales de supervisión"], suficiencia
    cobertura = (tiempos[0] <= inicio + PERIODO_SUPERVISION_MAX_S and
                 tiempos[-1] >= fin - PERIODO_SUPERVISION_MAX_S and
                 all(0 < b - a <= PERIODO_SUPERVISION_MAX_S for a, b in zip(tiempos, tiempos[1:])))
    suficiencia["cobertura_temporal"] = cobertura and not sin_marca
    suficiencia["espacio_completo"] = (not sin_marca and
                                       all(numero(r.get("libre_gb")) for r in filas))
    if not suficiencia["cobertura_temporal"]:
        falta.append("supervisión sin cobertura continua de captura (<=360 s)")
    cs.append(comp("C9: supervisión con marcas crecientes", all(a < b for a, b in zip(tiempos, tiempos[1:])),
                   len(filas), "registros/supervision.jsonl"))
    for campo in ("output_drops", "kernel_drops", "suricata_uptime_s", "eve_huecos", "pcap_huecos", "libre_gb"):
        valores = [r.get(campo) for r in filas]
        indices = [i for i, v in enumerate(valores) if numero(v)]
        if len(indices) != len(valores):
            falta.append("supervisión: %s conocido en todas las muestras" % campo)
        pares = [(valores[i], valores[j], tiempos[i], tiempos[j])
                 for i, j in zip(indices, indices[1:])]
        internos = [(a, b, x, y) for a, b, x, y in pares if inicio <= x < y <= fin]
        cruces = [(a, b, x, y) for a, b, x, y in pares
                  if x < inicio <= y or x <= fin < y]
        if campo in ("output_drops", "kernel_drops", "eve_huecos", "pcap_huecos"):
            if any(a != b for a, b, _, _ in cruces):
                falta.append("supervisión: cambio de %s en intervalo que cruza límite de captura" % campo)
            fallo = any(b != a for a, b, _, _ in internos)
            if campo in ("eve_huecos", "pcap_huecos"):
                fallo |= any(valores[i] > 0 for i in indices if inicio <= tiempos[i] <= fin)
            if indices:
                cs.append(comp("C9: sin aumento de %s" % campo, not fallo,
                               {"muestras_conocidas": len(indices), "primero": valores[indices[0]],
                                "ultimo": valores[indices[-1]]}, "registros/supervision.jsonl"))
        elif campo == "suricata_uptime_s":
            if any(abs((b - a) - (y - x)) > suricata_stats.TOLERANCIA_UPTIME_S
                   for a, b, x, y in cruces):
                falta.append("supervisión: uptime incierto en intervalo que cruza límite de captura")
            fallo = any(abs((b - a) - (y - x)) > suricata_stats.TOLERANCIA_UPTIME_S
                        for a, b, x, y in internos)
            if indices:
                cs.append(comp("C9: uptime continuo", not fallo, len(indices),
                               "registros/supervision.jsonl"))
        elif campo == "libre_gb":
            if indices:
                minimo = min(valores[i] for i in indices)
                cs.append(comp("C12: espacio >=4 GB", minimo >= 4, minimo,
                               "registros/supervision.jsonl"))
    estados = [r.get("kernel_drops_estado") for r in filas]
    if any(x is None for x in estados):
        falta.append("supervisión: estado del contador Suricata en cada muestra")
    else:
        cs.append(comp("C9: contador Suricata presente en cada muestra",
                       all(x == "presente" for x in estados), estados.count("presente"),
                       "registros/supervision.jsonl"))
    edades = [r.get("stats_antiguedad_s") for r in filas]
    if any(not numero(x) for x in edades):
        falta.append("supervisión: antigüedad de stats en cada muestra")
    else:
        cs.append(comp("C9: stats recientes en cada muestra",
                       all(0 <= x <= suricata_stats.ANTIGUEDAD_MAXIMA_S for x in edades),
                       max(edades), "registros/supervision.jsonl"))
    return cs, falta, suficiencia


def orden_eve(ctx, CAP, resumen):
    cs, falta = [], []
    man = ctx["man"]
    for campo in ("eve_huecos", "eve_corruptas", "eve_completo"):
        if campo not in man:
            falta.append("manifiesto: %s" % campo)
        else:
            cs.append(comp("C11: %s" % campo,
                           man[campo] is True if campo == "eve_completo" else man[campo] == 0,
                           man[campo], "capturas/manifiesto.json"))
    ev = CAP / "eve" / ("eve-%s.json" % CAP.name)
    if not ev.exists() or not man.get("eve_sha256") or not numero(man.get("eve_bytes")):
        falta.append("EVE archivada con hash y tamaño en manifiesto")
    else:
        h = hashlib.sha256()
        with ev.open("rb") as f:
            for bloque in iter(lambda: f.read(1 << 20), b""):
                h.update(bloque)
        cs.append(comp("C11: EVE archivada íntegra", h.hexdigest() == man["eve_sha256"] and
                       ev.stat().st_size == man["eve_bytes"],
                       {"bytes": ev.stat().st_size, "sha256": h.hexdigest()},
                       "capturas/eve, manifiesto.json"))
    if not isinstance(resumen, dict) or not isinstance(resumen.get("orden_eve"), dict):
        falta.append("extraccion/resumen.json: orden_eve")
    else:
        if "ejecucion" not in resumen:
            falta.append("extraccion/resumen.json: ID de ejecución")
        else:
            cs.append(comp("C11: resumen del mismo ID", resumen["ejecucion"] == CAP.name,
                           resumen["ejecucion"], "extraccion/resumen.json"))
        n = resumen["orden_eve"].get("tardios_descartados")
        if not numero(n):
            falta.append("orden_eve.tardios_descartados")
        else:
            cs.append(comp("C11: cero eventos EVE tardíos descartados", n == 0, n,
                           "extraccion/resumen.json"))
    huecos = CAP / "eve" / "huecos.jsonl"
    if huecos.exists():
        import json
        try:
            eventos = [json.loads(l) for l in huecos.read_text(encoding="utf-8").splitlines() if l.strip()]
        except ValueError:
            falta.append("eve/huecos.jsonl legible")
        else:
            cs.append(comp("C11: sustituciones/truncados sin bytes perdidos", all(
                e.get("bytes_perdidos_estimados") == 0 and e.get("lineas_perdidas_estimadas") == 0 and
                e.get("tipo") in ("inodo_cambiado", "retirado_vaciado", "copytruncate_recuperado", "eve_reaparecido")
                for e in eventos), len(eventos), "capturas/eve/huecos.jsonl"))
    return cs, falta


def volumen(ctx, CAP, filas):
    cs, falta = [], []
    man, inicio, fin = ctx["man"], ctx["inicio"], ctx["fin"]
    if filas is None:
        return cs, ["capturas/volumen.jsonl"]
    if any(not isinstance(r, dict) for r in filas):
        falta.append("volumen.jsonl contiene filas inválidas")
    filas = [r for r in filas if isinstance(r, dict)]
    if not numero(inicio) or not numero(fin):
        return cs, ["intervalo de captura para volumen"]
    por_minuto = {r.get("minuto_epoch"): r for r in filas}
    esperados = set(range(int(inicio // 60) * 60, int(fin // 60) * 60 + 1, 60))
    presentes = set(por_minuto) & esperados
    if presentes != esperados or len(por_minuto) != len(filas):
        falta.append("volumen por cada minuto de captura sin duplicados")
    for campo in ("pcap_bytes", "eve_bytes"):
        if campo not in man or any(not numero(r.get(campo)) or r[campo] < 0 for r in filas):
            falta.append("%s medido en manifiesto y cada minuto" % campo)
        else:
            total = sum(r[campo] for r in filas)
            cs.append(comp("C12: %s conciliados con manifiesto" % campo, total == man[campo],
                           [total, man[campo]], "volumen.jsonl, manifiesto.json"))
    return cs, falta


def aislamiento_revision_c13(plan, serie, filas):
    """Recalcular la cadena de muestras del banco sin reinterpretar aislamiento_v1."""
    import revision_c13 as banco
    d = banco.evaluar(plan, serie, "final", completo=True)
    faltas = d["faltas"]
    if not isinstance(filas, list) or len(filas) != 2:
        faltas.append("vigia/denominador")
    else:
        previo = None
        for i, fila in enumerate(filas, 1):
            try:
                hora = fila["hasta_epoch"]
                r = fila["revision_c13"]
                esperado = banco.evaluar(plan, serie[:i+1], "vigia")
                d["fallos"].extend(x for x in esperado["fallos"] if x not in d["fallos"])
                if (not numero(hora) or not plan["inicio"] <= hora <= plan["fin"]
                        or hora != serie[i]["datos"]["inicio"]
                        or fila["desde_epoch"] != (previo if previo is not None else hora)
                        or not 0 <= hora-(previo or plan["inicio"]) <= PERIODO_SUPERVISION_MAX_S
                        or (previo is not None and hora-previo < 300)
                        or (i == 2 and plan["fin"]-hora > PERIODO_SUPERVISION_MAX_S)
                        or banco.huella(r["recibo"]) != banco.huella(serie[i])
                        or banco.huella(r["decision"]) != banco.huella(esperado)
                        or esperado["estado"] != "compatible"):
                    faltas.append("vigia/%d" % i)
                previo = hora
            except (IndexError, KeyError, TypeError, ValueError, OverflowError):
                faltas.append("vigia/%d" % i)
    d["estado"] = "fallo" if d["fallos"] else "insuficiente" if faltas else "compatible"
    return d


def aislamiento(ctx, filas):
    cs, falta = [], []
    if filas is None:
        return cs, ["registros/supervision.jsonl con aislamiento_v1"]
    if any(not isinstance(r, dict) for r in filas):
        falta.append("C13: supervisión contiene filas inválidas")
    filas = [r for r in filas if isinstance(r, dict)]
    inicio, fin = ctx["inicio"], ctx["fin"]
    if not numero(inicio) or not numero(fin):
        return cs, ["intervalo de captura para aislamiento"]
    filas = [r for r in filas if numero(r.get("hasta_epoch")) and
             inicio - PERIODO_SUPERVISION_MAX_S <= r["hasta_epoch"] <= fin + PERIODO_SUPERVISION_MAX_S]
    ts = [r["hasta_epoch"] for r in filas]
    if not ts or ts[0] > inicio + PERIODO_SUPERVISION_MAX_S or ts[-1] < fin - PERIODO_SUPERVISION_MAX_S or \
            any(b - a > PERIODO_SUPERVISION_MAX_S for a, b in zip(ts, ts[1:])):
        falta.append("C13: aislamiento muestreado durante toda la captura (<=360 s)")
    for campo in ("srvdmz_limitados", "srvdmz_bloqueados", "agente_aplicar", "dc1_nft_lineas"):
        vals = [(r.get("aislamiento_v1") or {}).get(campo) for r in filas]
        conocidos = [v for v in vals if numero(v)]
        if len(conocidos) != len(vals) or not vals:
            falta.append("C13: %s conocido en cada muestra" % campo)
        if conocidos:
            cs.append(comp("C13: %s siempre cero" % campo, all(v == 0 for v in conocidos),
                           {"muestras_conocidas": len(conocidos), "maximo": max(conocidos)},
                           "registros/supervision.jsonl"))
    return cs, falta


def evaluar(P, E, G, CAP, txs, leer, leer_jsonl):
    ctx = datos(P, E, G, CAP, leer)
    if ctx is None:
        return None
    sup = leer_jsonl(E / "supervision.jsonl")
    inv = leer_jsonl(E / "invalidaciones.jsonl")
    sc, sf, suficiencia = supervision(ctx, sup, inv)
    vc, vf = volumen(ctx, CAP, leer_jsonl(CAP / "volumen.jsonl"))
    import c13_operativo
    if c13_operativo.presente(E):
        d = c13_operativo.auditar(E, P.name, ctx, sup)
        c13 = ([comp("C13: aislamiento y continuidad de la fuente", False if d["fallos"] else
                     None if d["faltas"] else True, d, "registros/c13-serie.jsonl")], d["faltas"])
    else:
        c13 = aislamiento(ctx, sup)
    mapas = {
        "C7": cobertura(ctx, txs, leer(P / "cobertura" / "cobertura.json")),
        "C9": ([x for x in sc if x["que"].startswith("C9:")], sf),
        "C11": orden_eve(ctx, CAP, leer(P / "extraccion" / "resumen.json")),
        "C12": (vc + [x for x in sc if x["que"].startswith("C12:")],
                vf + ([] if suficiencia["cobertura_temporal"] else
                      ["supervisión de espacio sin cobertura temporal de captura"]) +
                ([] if suficiencia["espacio_completo"] else
                 ["supervisión: espacio medido en cada muestra"])),
        "C13": c13,
    }
    return {k: {"comprobaciones": ctx["comprobaciones"] + cs,
                "falta": ctx["falta"] + falta} for k, (cs, falta) in mapas.items()}
