#!/usr/bin/env python3
"""Diagnóstico prospectivo de reloj frente a recorrido/marcado DNS.

No calcula C10, no modifica dictámenes y no convierte una atribución en
conformidad o fallo de captura. Los intervalos son cotas condicionadas, no IC.
"""
import argparse
import json
import math
import re
import statistics
from pathlib import Path


def numero(x):
    return isinstance(x, (int, float)) and not isinstance(x, bool) and math.isfinite(x)


def intervalo(x):
    return (isinstance(x, list) and len(x) == 2 and all(numero(v) for v in x)
            and x[0] <= x[1])


def diferencia(a, b):
    """Intervalo de a-b, sin suponer independencia probabilística."""
    return [a[0] - b[1], a[1] - b[0]]


def signo(i):
    if i[0] > 0:
        return "positivo_demostrado"
    if i[1] < 0:
        return "negativo_demostrado"
    return "indeterminado"


def mediana_intervalos(intervalos):
    if not intervalos:
        raise ValueError("mediana sin intervalos")
    return [statistics.median(x[0] for x in intervalos),
            statistics.median(x[1] for x in intervalos)]


def reloj_en(anclas, t, u_t_s, ppm, max_gap_s, continuidad):
    """Intersección de cotas propagadas desde las anclas vecinas."""
    if not all(numero(x) for x in (t, u_t_s, ppm, max_gap_s)) or min(
            u_t_s, ppm) < 0 or max_gap_s <= 0:
        return None, "tiempo, deriva o separación inválidos"
    if continuidad.get("estado") != "verificada":
        return None, "continuidad/identidad no verificada"
    if not (numero(continuidad.get("desde_dc1_epoch")) and
            numero(continuidad.get("hasta_dc1_epoch"))):
        return None, "cobertura de continuidad ausente"
    anteriores = [a for a in anclas if a["t_dc1_epoch"] <= t - u_t_s]
    posteriores = [a for a in anclas if a["t_dc1_epoch"] >= t + u_t_s]
    if not anteriores or not posteriores:
        return None, "DNS sin dos anclas que acoten su tiempo"
    a, b = anteriores[-1], posteriores[0]
    if b["t_dc1_epoch"] - a["t_dc1_epoch"] > max_gap_s:
        return None, "hueco entre anclas superior al presupuesto"
    if (continuidad["desde_dc1_epoch"] > a["t_dc1_epoch"] or
            continuidad["hasta_dc1_epoch"] < b["t_dc1_epoch"]):
        return None, "continuidad no cubre la interpolación"
    ritmo = ppm / 1000  # ppm multiplicado por segundos, expresado en ms.
    ia, ib = a["delta_dc1_menos_sensor_ms"], b["delta_dc1_menos_sensor_ms"]
    ua = ritmo * (t + u_t_s - a["t_dc1_epoch"])
    ub = ritmo * (b["t_dc1_epoch"] - (t - u_t_s))
    cota = [max(ia[0] - ua, ib[0] - ub), min(ia[1] + ua, ib[1] + ub)]
    if cota[0] > cota[1]:
        return None, "anclas incompatibles con la cota de deriva"
    return cota, None


def evaluar_marca(dc1_epoch, sensor_epoch, u_aparente_ms, u_t_s,
                  anclas, ppm, max_gap_s, continuidad):
    if not all(numero(x) for x in (dc1_epoch, sensor_epoch, u_aparente_ms)) or u_aparente_ms < 0:
        return {"estado": "indeterminado", "motivo": "marca DNS o su cota ausente"}
    reloj, motivo = reloj_en(anclas, dc1_epoch, u_t_s, ppm, max_gap_s, continuidad)
    if motivo:
        return {"estado": "indeterminado", "motivo": motivo}
    aparente = (dc1_epoch - sensor_epoch) * 1000
    ia = [aparente - u_aparente_ms, aparente + u_aparente_ms]
    residual = diferencia(ia, reloj)
    return {"estado": "evaluado", "aparente_ms": ia,
            "reloj_dc1_menos_sensor_ms": reloj,
            "camino_o_marcado_ms": residual,
            "reloj_signo": signo(reloj), "residual_signo": signo(residual)}


def evaluar_bloque(b, anclas, ppm, max_gap_s, continuidad,
                   minimo_bloque=30, minimo_extremo=30):
    duracion = b["duracion_s"]
    filas = b["dns"]
    resultados, faltas = [], []
    ids = [r.get("id") for r in filas]
    if None in ids or len(ids) != len(set(ids)):
        faltas.append("identidades DNS ausentes o duplicadas")
    for r in filas:
        if r.get("bloque_id") != b["id"]:
            faltas.append(f"{r.get('id')}: bloque de transacción no coincide")
            continue
        if not isinstance(r.get("estrato"), str) or not r["estrato"]:
            faltas.append(f"{r.get('id')}: perfil/condición/destino ausente")
            continue
        if r.get("estado") != "comprobado":
            faltas.append(f"{r.get('id')}: transacción no comprobada")
            continue
        pos, upos = r.get("posicion_s"), r.get("u_posicion_s")
        if not numero(pos) or not numero(upos) or upos < 0 or not 0 <= pos - upos <= pos + upos <= duracion:
            faltas.append(f"{r.get('id')}: posición de bloque insuficiente")
            continue
        if pos - upos < duracion / 4 < pos + upos or pos - upos < 3 * duracion / 4 < pos + upos:
            faltas.append(f"{r.get('id')}: cuarto ambiguo")
            continue
        salida = {"id": r.get("id"), "estrato": r["estrato"], "posicion_s": pos,
                  "cuarto": "primero" if pos + upos <= duracion / 4 else
                            "ultimo" if pos - upos >= 3 * duracion / 4 else "central"}
        for nombre, sufijo in (("consulta", "q"), ("respuesta", "r")):
            salida[nombre] = evaluar_marca(
                r.get("dc1_" + sufijo + "_epoch"), r.get("sensor_" + sufijo + "_epoch"),
                r.get("u_aparente_" + sufijo + "_ms"), r.get("u_t_s"),
                anclas, ppm, max_gap_s, continuidad)
            if salida[nombre]["estado"] != "evaluado":
                faltas.append(f"{r.get('id')}/{nombre}: {salida[nombre]['motivo']}")
        resultados.append(salida)
    completos = [x for x in resultados if all(x[n]["estado"] == "evaluado"
                 for n in ("consulta", "respuesta"))]
    extremos = {n: [x for x in completos if x["cuarto"] == n]
                for n in ("primero", "ultimo")}
    if len(completos) < minimo_bloque:
        faltas.append("menos de 30 DNS completos para atribución")
    for n in extremos:
        if len(extremos[n]) < minimo_extremo:
            faltas.append(f"menos de 30 DNS en cuarto {n} para tendencia")
    base = {"id": b["id"], "tipo": "atribucion_diagnostica",
            "dns_recibidos": len(filas), "dns_completos": len(completos),
            "dns_cuartos": {n: len(x) for n, x in extremos.items()},
            "faltas": faltas, "por_transaccion": resultados}
    if faltas:
        return dict(base, estado="indeterminado", agregados=None)
    agregados = {}
    estratos = sorted({x["estrato"] for x in completos})
    for nombre in ("consulta", "respuesta"):
        def media(grupo, campo):
            return mediana_intervalos([x[nombre][campo] for x in grupo])
        reloj = media(completos, "reloj_dc1_menos_sensor_ms")
        residual = media(completos, "camino_o_marcado_ms")
        primero_reloj = media(extremos["primero"], "reloj_dc1_menos_sensor_ms")
        ultimo_reloj = media(extremos["ultimo"], "reloj_dc1_menos_sensor_ms")
        primero_res = media(extremos["primero"], "camino_o_marcado_ms")
        ultimo_res = media(extremos["ultimo"], "camino_o_marcado_ms")
        agregados[nombre] = {
            "mediana_reloj_ms": reloj, "reloj_signo": signo(reloj),
            "mediana_camino_o_marcado_ms": residual, "residual_signo": signo(residual),
            "cambio_reloj_ultimo_menos_primero_ms": diferencia(ultimo_reloj, primero_reloj)
            if len(estratos) == 1 else None,
            "cambio_camino_o_marcado_ultimo_menos_primero_ms": diferencia(ultimo_res, primero_res)
            if len(estratos) == 1 else None}
        for campo in ("cambio_reloj_ultimo_menos_primero_ms",
                      "cambio_camino_o_marcado_ultimo_menos_primero_ms"):
            valor = agregados[nombre][campo]
            agregados[nombre][campo + "_signo"] = (
                signo(valor) if valor else "indeterminado_por_mezcla")
    por_estrato = {}
    for estrato in estratos:
        g = [x for x in completos if x["estrato"] == estrato]
        e = {n: [x for x in g if x["cuarto"] == n] for n in ("primero", "ultimo")}
        if min(len(e["primero"]), len(e["ultimo"])) < minimo_extremo:
            por_estrato[estrato] = {"estado": "indeterminado_por_cobertura",
                                   "primero": len(e["primero"]), "ultimo": len(e["ultimo"])}
            continue
        por_estrato[estrato] = {"estado": "intervalos_calculados",
                               "primero": len(e["primero"]), "ultimo": len(e["ultimo"])}
        for nombre in ("consulta", "respuesta"):
            por_estrato[estrato][nombre] = {}
            for campo in ("reloj_dc1_menos_sensor_ms", "camino_o_marcado_ms"):
                a = mediana_intervalos([x[nombre][campo] for x in e["primero"]])
                z = mediana_intervalos([x[nombre][campo] for x in e["ultimo"]])
                cambio = diferencia(z, a)
                por_estrato[estrato][nombre][campo + "_cambio_ms"] = cambio
                por_estrato[estrato][nombre][campo + "_signo"] = signo(cambio)
    return dict(base, estado="intervalos_calculados", agregados=agregados,
                tendencias_por_estrato=por_estrato)


def evaluar(datos):
    if datos.get("protocolo") != "atribucion-c10-v1":
        raise ValueError("versión de protocolo ausente o incorrecta")
    tipo = datos.get("tipo")
    if tipo not in ("tecnica_sintetica", "prospectiva"):
        raise ValueError("tipo de evidencia ausente o incorrecto")
    if tipo == "prospectiva":
        control = datos.get("control") or {}
        hashes = control.get("evidencias_sha256") or {}
        if (not numero(control.get("protocolo_fijado_epoch")) or
                not numero(control.get("ejecucion_inicio_epoch")) or
                control["protocolo_fijado_epoch"] >= control["ejecucion_inicio_epoch"] or
                not isinstance(control.get("protocolo_sha256"), str) or
                not re.fullmatch(r"[0-9a-fA-F]{64}", control["protocolo_sha256"]) or
                not isinstance(hashes, dict) or
                any(not isinstance(hashes.get(k), str) or
                    not re.fullmatch(r"[0-9a-fA-F]{64}", hashes[k])
                    for k in ("dns", "ntp", "continuidad", "programa"))):
            raise ValueError("protocolo prospectivo o procedencia no fijados antes")
    anclas = datos["anclas"]
    if (len(anclas) < 2 or any(not numero(a.get("t_dc1_epoch")) or not
            intervalo(a.get("delta_dc1_menos_sensor_ms")) for a in anclas) or
            any(b["t_dc1_epoch"] <= a["t_dc1_epoch"] for a, b in zip(anclas, anclas[1:]))):
        raise ValueError("anclas ilegibles o no crecientes")
    config = datos["configuracion"]
    ppm, max_gap = config.get("deriva_relativa_max_ppm"), config.get("max_gap_anclas_s")
    if not numero(ppm) or ppm < 0 or not numero(max_gap) or max_gap <= 0 or not config.get("fundamento_deriva"):
        raise ValueError("presupuesto de deriva no acreditado")
    if tipo == "prospectiva" and max_gap > 60:
        raise ValueError("hueco prospectivo entre anclas superior a 60 s")
    if tipo == "prospectiva" and (not config.get("fundamento_aparente") or
                                  not config.get("fundamento_posicion") or
                                  not datos.get("continuidad", {}).get("evidencia")):
        raise ValueError("presupuesto DNS o continuidad sin procedencia")
    bloques = [evaluar_bloque(b, anclas, ppm, max_gap, datos.get("continuidad", {}))
               for b in datos["bloques"]]
    ids_bloque = [b["id"] for b in datos["bloques"]]
    if len(ids_bloque) != len(set(ids_bloque)):
        raise ValueError("bloques duplicados")
    ids_dns = [r.get("id") for b in datos["bloques"] for r in b["dns"]]
    if len(ids_dns) != len(set(ids_dns)):
        raise ValueError("transacción DNS repetida en la entrada")
    return {"protocolo": "atribucion-c10-v1", "tipo": "atribucion_diagnostica",
            "origen": tipo,
            "intervalos": "cotas condicionadas; no intervalos de confianza",
            "c10_formal": "no_evaluado_ni_modificado", "dictamen_global": "no_evaluado_ni_modificado",
            "bloques": bloques}


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("entrada", type=Path)
    p.add_argument("salida", type=Path)
    a = p.parse_args()
    r = evaluar(json.loads(a.entrada.read_text(encoding="utf-8-sig")))
    a.salida.write_text(json.dumps(r, ensure_ascii=False, indent=2) + "\n",
                        encoding="utf-8", newline="\n")
