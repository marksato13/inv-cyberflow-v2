#!/usr/bin/env python3
"""Registra el reloj local frente a MONOTONIC_RAW entre tandas NTP."""
import argparse
from contextlib import nullcontext
import json
import socket
import sys
import time
from pathlib import Path


_lector_nativo = None


def muestra():
    if _lector_nativo is None:
        antes = time.clock_gettime_ns(time.CLOCK_MONOTONIC_RAW)
        wall = time.time_ns()
        despues = time.clock_gettime_ns(time.CLOCK_MONOTONIC_RAW)
    else:
        antes, wall, despues = _lector_nativo()
    return {"equipo": socket.gethostname(), "wall_ns": wall,
            "raw_ns": (antes + despues) // 2,
            "lectura_bracket_ns": despues - antes,
            "raw_antes_ns": antes, "raw_despues_ns": despues}


def evaluar_lectura(dato, anterior=None, max_gap_s=1.2,
                    max_ppm=100, max_bracket_ns=50_000):
    """Clasifica con el intervalo RAW que contiene la lectura de CLOCK_REALTIME."""
    def limites(x):
        medio, bracket = x["raw_ns"], x["lectura_bracket_ns"]
        if (not isinstance(medio, int) or not isinstance(bracket, int)
                or isinstance(medio, bool) or isinstance(bracket, bool)
                or bracket < 0):
            raise ValueError("marcas RAW inválidas")
        antes = x.get("raw_antes_ns", medio - bracket // 2)
        despues = x.get("raw_despues_ns", antes + bracket)
        if (not isinstance(antes, int) or not isinstance(despues, int)
                or isinstance(antes, bool) or isinstance(despues, bool)
                or despues - antes != bracket or medio != (antes + despues) // 2):
            raise ValueError("bracket RAW incoherente")
        return antes, despues

    try:
        antes, despues = limites(dato)
        wall = dato["wall_ns"]
        if not isinstance(wall, int) or isinstance(wall, bool):
            raise ValueError("marca de sistema inválida")
        prev = limites(anterior) if anterior is not None else None
        wall_prev = anterior["wall_ns"] if anterior is not None else None
        if wall_prev is not None and (not isinstance(wall_prev, int)
                                       or isinstance(wall_prev, bool)):
            raise ValueError("marca de sistema anterior inválida")
    except (KeyError, TypeError, ValueError):
        return {"estado": "insuficiente", "alertas": ["evidencia de reloj insuficiente"]}
    alertas = []
    if dato["lectura_bracket_ns"] > max_bracket_ns:
        alertas.append("lectura local demasiado lenta")
    if anterior is not None and anterior["lectura_bracket_ns"] > max_bracket_ns:
        alertas.append("lectura anterior demasiado lenta")
    demostrado = False
    if prev is not None:
        raw_min = antes - prev[1]
        raw_max = despues - prev[0]
        wall_delta = wall - wall_prev
        if raw_min <= 0 or wall_delta <= 0:
            alertas.append("marca no creciente")
            demostrado = raw_min > 0 and wall_delta <= 0
        else:
            if raw_max > max_gap_s * 1e9:
                alertas.append("hueco entre lecturas")
            # Solo hay discontinuidad demostrada si ninguna posición posible
            # de ambas lecturas dentro de sus brackets satisface 100 ppm.
            escala = 1_000_000
            if (wall_delta * escala < raw_min * (escala - max_ppm)
                    or wall_delta * escala > raw_max * (escala + max_ppm)):
                demostrado = True
                alertas.append("salto o deriva superior a cota")
            elif (wall_delta * escala < raw_max * (escala - max_ppm)
                  or wall_delta * escala > raw_min * (escala + max_ppm)):
                alertas.append("comparación temporal indeterminada")
    return {"estado": ("discontinuidad_demostrada" if demostrado else
                       "insuficiente" if alertas else "valida"),
            "alertas": alertas}


def vigilar_observacion(hasta_epoch, salida, desde_epoch=None, intervalo_s=1.0):
    from observacion_intervalos import Maquina, MODO
    if _lector_nativo is None:
        raise ValueError("observacion_intervalos_v2 requiere adquirente nativo explicito")
    inicio_wall, inicio_mono = time.time(), time.monotonic()
    desde = inicio_wall if desde_epoch is None else desde_epoch
    import math
    if not all(isinstance(x, (int, float)) and not isinstance(x, bool) and math.isfinite(x) for x in (desde, hasta_epoch)) or intervalo_s != 1.0 or not inicio_wall < hasta_epoch or desde >= hasta_epoch:
        raise ValueError("periodo observacional invalido")
    maquina = Maquina()
    siguiente = inicio_mono
    tope = inicio_mono + (hasta_epoch-inicio_wall) + 1.2
    ultima_recepcion = None
    extra = False
    destino = nullcontext(sys.stdout) if salida == Path("-") else salida.open("x", encoding="utf-8", newline="\n")
    with destino as f:
        def emitir(d):
            try:
                f.write(json.dumps(d, ensure_ascii=False) + "\n")
                f.flush()
            except (OSError, ValueError) as exc:
                sys.stderr.write(json.dumps({"protocolo": MODO, "error_escritura": str(exc), "registro_no_guardado": d}) + "\n")
                raise
        while True:
            ahora = time.monotonic()
            if ahora > tope or ultima_recepcion is not None and ahora-ultima_recepcion > 1.2:
                maquina.insuficiencias.add("plazo_lectura_vencido")
                break
            try:
                dato = muestra()
            except (OSError, ValueError) as exc:
                dato = {"equipo": socket.gethostname(), "error_adquisicion": str(exc)}
            dato["observacion"] = maquina.observar(dato)
            emitir(dato)
            ultima_recepcion = time.monotonic()
            r = maquina.resumen(final=False)
            if r["fallos"] or maquina.insuficiencias:
                break
            if extra:
                break  # una muestra ordinaria posterior al extremo; nunca buscar un mínimo
            if maquina.ultima is not None and maquina.ultima[1]/1e9 >= hasta_epoch:
                if maquina.pendiente is None:
                    break
                extra = True
            siguiente += intervalo_s
            time.sleep(max(0, siguiente-time.monotonic()))
        resumen = maquina.resumen(desde, hasta_epoch, final=True)
        emitir({"tipo": "cierre_observacion", "protocolo": MODO,
                "desde_epoch": desde, "hasta_epoch": hasta_epoch, "resumen": resumen})
        return 0 if resumen["ok"] else 3


def vigilar(hasta_epoch, salida: Path, intervalo_s=1.0,
            max_gap_s=1.2, max_ppm=100, regla="historica", desde_epoch=None):
    if regla == "observacion_intervalos_v2":
        return vigilar_observacion(hasta_epoch, salida, desde_epoch, intervalo_s)
    if regla != "historica":
        raise ValueError("regla desconocida")
    if intervalo_s <= 0 or hasta_epoch <= time.time():
        raise ValueError("intervalo y hasta_epoch deben ser futuros y positivos")
    siguiente = time.monotonic()
    anterior = None
    destino = nullcontext(sys.stdout) if salida == Path("-") else salida.open(
        "x", encoding="utf-8", newline="\n")
    with destino as f:
        while True:
            dato = muestra()
            evaluacion = evaluar_lectura(dato, anterior, max_gap_s, max_ppm)
            dato["estado_lectura"] = evaluacion["estado"]
            if evaluacion["alertas"]:
                dato["alerta"] = evaluacion["alertas"]
            f.write(json.dumps(dato, ensure_ascii=False) + "\n")
            f.flush()
            if evaluacion["alertas"]:
                return 3
            if dato["wall_ns"] / 1e9 >= hasta_epoch:
                break
            anterior = dato
            siguiente += intervalo_s
            time.sleep(max(0, siguiente - time.monotonic()))
    return 0


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("salida", type=Path)
    p.add_argument("--hasta-epoch", type=float, required=True)
    p.add_argument("--intervalo-s", type=float, default=1.0)
    p.add_argument("--adquirente", choices=("python", "nativo"), default="python")
    p.add_argument("--regla", choices=("historica", "observacion_intervalos_v2"), default="historica")
    p.add_argument("--desde-epoch", type=float)
    a = p.parse_args()
    if a.adquirente == "nativo":
        from adquirir_reloj import cargar, leer
        _biblioteca, _funcion = cargar()
        _lector_nativo = lambda: leer(_funcion)
    sys.exit(vigilar(a.hasta_epoch, a.salida, a.intervalo_s, regla=a.regla, desde_epoch=a.desde_epoch))
