#!/usr/bin/env python3
"""Puerta operativa prospectiva para comparación temporal, separada de C10.

No decide precisión de 0,25 ms ni atribución causal. Esas puertas históricas
conservan sus resultados. Una tanda incompleta nunca se convierte en apta.
"""
import argparse
import json
import math
from pathlib import Path

import auditar_serie_ntp_c10 as serie
from observacion_intervalos import MODO, auditar
import diagnostico_ntp as diagnostico


def estado_apto(regla):
    if regla == diagnostico.MODO:
        return diagnostico.APTO
    return "apta_observacional" if regla == MODO else "apta_para_diagnostico"


def finito(x):
    return isinstance(x, (int, float)) and not isinstance(x, bool) and math.isfinite(x)


def evaluar_tanda(auditoria, sensor, dc1, regla="prospectiva_v1"):
    if regla not in ("prospectiva_v1", MODO, diagnostico.MODO):
        raise ValueError("regla desconocida")
    if regla == diagnostico.MODO:
        c = auditoria.get("comparacion") or {}
        return diagnostico.auditar(sensor, dc1, c.get("identidad_vips"), c.get("modo"))
    fallos, insuficiencias = [], []
    c = auditoria.get("comparacion") or {}
    identidad = c.get("identidad_vips") or {}
    if identidad.get("estado") == "fallo" or c.get("estado") == "reloj_distinto":
        fallos.append("identidad/CARP o reloj común cambió")
    elif identidad.get("estado") != "valido":
        insuficiencias.append("identidad/CARP no acreditados")
    if c.get("modo") != "vip_mismo_reloj" or (c.get("referencia"), c.get("referencia_dc1")) != (
            "10.10.60.1", "10.10.10.1"):
        fallos.append("modo o fuentes NTP distintos del protocolo")
    if c.get("continuidad_relojes_comprobada") is not True:
        insuficiencias.append("continuidad local no acreditada")
    for nombre, bruto in (("sensor1", sensor), ("dc1", dc1)):
        estado = auditoria.get(nombre) or {}
        muestras = bruto.get("muestras") if isinstance(bruto, dict) else None
        if (not isinstance(muestras, list) or len(muestras) != 8 or
                any(not isinstance(m, dict) or "error" in m for m in muestras) or
                estado.get("validas") != 8 or estado.get("total") != 8):
            insuficiencias.append(nombre + ": ocho muestras íntegras ausentes")
        if regla in (MODO, diagnostico.MODO):
            from auditar_ntp_kernel import continuidad_estructurada
            comprobacion = continuidad_estructurada(bruto)
            fallos.extend(nombre + ": " + x for x in comprobacion["fallos"])
            insuficiencias.extend(nombre + ": " + x for x in comprobacion["insuficiencias"])
            if estado.get("continua") is not True:
                insuficiencias.append(nombre + ": comparacion local de la sonda no acreditada")
        elif estado.get("continua") is not True:
            motivo = str(estado.get("motivo", "")).lower()
            if any(x in motivo for x in ("salto", "deriva superior", "stratum cambió",
                                         "marcas no crecientes")):
                fallos.append(nombre + ": salto o deriva observados")
            else:
                insuficiencias.append(nombre + ": continuidad local no acreditada")
    intervalo = c.get("intervalo_sin_deriva_ms")
    total = c.get("incertidumbre_total_ms")
    red = c.get("incertidumbre_red_minima_ms")
    separacion_temporal = c.get("incertidumbre_separacion_temporal_ms")
    deriva = c.get("deriva_relativa_max_ppm")
    elegido = c.get("par_elegido") or {}
    if (not isinstance(intervalo, list) or len(intervalo) != 2 or
            not all(finito(x) for x in intervalo) or intervalo[0] > intervalo[1] or
            not all(finito(x) and x >= 0 for x in (total, red, separacion_temporal, deriva)) or
            abs(total - red - separacion_temporal) > 1e-6 or
            not isinstance(c.get("pares"), int) or
            c["pares"] < 1 or not finito(elegido.get("separacion_s")) or
            elegido["separacion_s"] > .02 or elegido["separacion_s"] < 0):
        insuficiencias.append("comparación pareada finita y recalculable ausente")
    estado = "fallo" if fallos else "indeterminado" if insuficiencias else estado_apto(regla)
    return {**({"regla": MODO, "continuidad_fisica_garantizada": False} if regla in (MODO, diagnostico.MODO) else {}),
            "estado": estado, "fallos": fallos, "insuficiencias": insuficiencias,
            "incertidumbre_total_ms": total if finito(total) else None,
            "estado_puerta_025_original": auditoria.get("estado_tanda"),
            "limite": "no certifica C10 ni atribuye causa"}


def evaluar_serie(tandas, vig_sensor, vig_dc1, vig_vips, eventos, desde, hasta, regla="prospectiva_v1", exigir_cierre=False):
    if regla not in ("prospectiva_v1", MODO, diagnostico.MODO):
        raise ValueError("regla desconocida")
    fallos, insuficiencias = [], []
    if (not all(finito(x) for x in (desde, hasta)) or hasta < desde or
            (hasta - desde) % 60 != 0):
        raise ValueError("periodo de tandas inválido")
    esperados = [desde + i * 60 for i in range(int((hasta - desde) / 60) + 1)]
    if len(tandas) != len(esperados) or [x.get("previsto_epoch") for x in tandas] != esperados:
        insuficiencias.append("tandas programadas ausentes o fuera de orden")
    resultados = []
    referencias, stratum, refids = set(), set(), set()
    vigilantes = {}
    observaciones = {}
    for t in tandas:
        try:
            r = evaluar_tanda(t["auditoria"], t["sensor1"], t["dc1"], regla)
            resultados.append({"previsto_epoch": t["previsto_epoch"], **r})
            for nombre in ("sensor1", "dc1"):
                datos = t[nombre]
                esperado = "10.10.60.1" if nombre == "sensor1" else "10.10.10.1"
                if datos["referencia"] != esperado:
                    fallos.append(nombre + ": destino NTP distinto")
                referencias.add(datos["referencia"])
                for m in datos["muestras"]:
                    stratum.add(m["stratum"])
                    refids.add(m["refid_hex"])
                    marca = m.get("mitad_local_epoch")
                    if not finito(marca) or not t["previsto_epoch"] - 1 <= marca <= t["previsto_epoch"] + 32:
                        insuficiencias.append(nombre + ": muestra fuera de tanda o sin marca")
        except (KeyError, TypeError, ValueError) as exc:
            insuficiencias.append("tanda ilegible: " + str(exc))
    if referencias != {"10.10.60.1", "10.10.10.1"}:
        insuficiencias.append("fuente esperada ausente")
    if len(stratum) > 1 or len(refids - {None}) > 1:
        fallos.append("stratum o refid cambiaron")
    if len(stratum) != 1 or len(refids) != 1 or None in refids:
        insuficiencias.append("stratum o refid no uniformes")
    for nombre, datos in (("sensor1", vig_sensor), ("dc1", vig_dc1)):
        try:
            if regla in (MODO, diagnostico.MODO):
                r = auditar(datos, desde, hasta+32, exigir_cierre=exigir_cierre)
                observaciones[nombre] = r
                vigilantes[nombre] = r.get("equipo")
                fallos.extend(nombre + ": " + x for x in r["fallos"])
                insuficiencias.extend(nombre + ": " + x for x in r["insuficiencias"])
                if not r["ok"] and not r["fallos"] and not r["insuficiencias"]:
                    insuficiencias.append(nombre + ": observacion_pendiente")
                continue
            r = serie.continuidad_entre_tandas(datos, desde, hasta + 32)
            vigilantes[nombre] = r.get("equipo")
            if not r["ok"]:
                motivos = " ".join(r.get("problemas", []))
                if any(x in motivos for x in ("alerta", "salto", "deriva superior",
                                             "marca no creciente")):
                    fallos.append(nombre + ": alerta o salto del vigilante")
                else:
                    insuficiencias.append(nombre + ": vigilancia incompleta")
        except (KeyError, TypeError, ValueError, IndexError) as exc:
            insuficiencias.append(nombre + ": vigilante ilegible: " + str(exc))
    if len(vigilantes) != 2 or not all(vigilantes.values()) or len(set(vigilantes.values())) != 2:
        insuficiencias.append("vigilantes locales ausentes o no independientes")
    try:
        identidad = serie.cargar_validador_vips().validar(vig_vips, desde, hasta + 32)
        if identidad["estado"] == "fallo":
            fallos.append("VIP/daemon/CARP cambiaron")
        elif identidad["estado"] != "valido":
            insuficiencias.append("continuidad de VIP incompleta")
    except (KeyError, TypeError, ValueError, IndexError) as exc:
        insuficiencias.append("vigilante VIP ilegible: " + str(exc))
    if not isinstance(eventos, dict) or set(eventos) != {"a", "b"}:
        insuficiencias.append("eventos CARP/ntpd no revisados")
    elif any(not isinstance(x, dict) or not isinstance(x.get("eventos"), list) for x in eventos.values()):
        insuficiencias.append("eventos CARP/ntpd ilegibles")
    elif any(x["eventos"] for x in eventos.values()):
        fallos.append("evento CARP/ntpd durante las tandas")
    if any(x["estado"] == "fallo" for x in resultados):
        fallos.append("una tanda falló")
    if any(x["estado"] == "indeterminado" for x in resultados):
        insuficiencias.append("una tanda insuficiente")
    estado = "no_apta" if fallos else "indeterminada" if insuficiencias else estado_apto(regla)
    return {**({"vigilancia_observacional": observaciones, "continuidad_fisica_garantizada": False} if regla in (MODO, diagnostico.MODO) else {}),
            "regla": regla if regla in (MODO, diagnostico.MODO) else "temporal-prospectiva-v1", "estado": estado,
            "fallos": sorted(set(fallos)), "insuficiencias": sorted(set(insuficiencias)),
            "tandas": resultados,
            "c10_formal": "no_evaluado_ni_modificado",
            "atribucion_causal": "indeterminada_sin_cotas" if regla == diagnostico.MODO else "no_evaluada"}


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("directorio", type=Path, help="salidas originales de ejecutar_tres_tandas_ntp.py")
    p.add_argument("salida", type=Path)
    a = p.parse_args()
    base = a.directorio
    cfg = json.loads((base / "control.json").read_text(encoding="utf-8-sig"))
    tiempos = cfg["tandas"]
    tandas = [{"previsto_epoch": t, **{k: json.loads((base / f"tanda-{t}-{k}.json").read_text(
        encoding="utf-8-sig")) for k in ("sensor", "dc1", "auditoria")}} for t in tiempos]
    for t in tandas:
        t["sensor1"] = t.pop("sensor")
    leer = lambda n: serie.leer_jsonl(base / f"vigilante-{n}.jsonl")
    eventos = json.loads((base / "eventos-evaluados.json").read_text(encoding="utf-8-sig"))
    resultado = evaluar_serie(tandas, leer("sensor"), leer("dc1"), leer("vips"),
                              eventos, tiempos[0], tiempos[-1], cfg.get("regla", "prospectiva_v1"),
                              exigir_cierre=cfg.get("regla") == MODO)
    a.salida.write_text(json.dumps(resultado, ensure_ascii=False, indent=2) + "\n",
                        encoding="utf-8", newline="\n")
    raise SystemExit(0 if resultado["estado"] == estado_apto(cfg.get("regla")) else 3)
