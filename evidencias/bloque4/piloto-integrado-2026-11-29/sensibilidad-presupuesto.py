#!/usr/bin/env python3
"""Sensibilidad de 49 h con máximos observados por minuto; no es una captura."""
from __future__ import annotations

import argparse
import collections
import datetime as dt
import json
import math
import struct
from pathlib import Path


def cargar(ruta: Path) -> dict:
    return json.loads(ruta.read_text(encoding="utf-8"))


def minutos_pcap(ruta: Path) -> dict[int, int]:
    bins = collections.Counter()
    with ruta.open("rb") as f:
        global_ = f.read(24)
        magia = global_[:4]
        if len(global_) != 24 or magia not in (b"\xd4\xc3\xb2\xa1", b"\x4d\x3c\xb2\xa1",
                                                  b"\xa1\xb2\xc3\xd4", b"\xa1\xb2\x3c\x4d"):
            raise ValueError(f"cabecera PCAP inválida: {ruta}")
        orden = "<" if magia in (b"\xd4\xc3\xb2\xa1", b"\x4d\x3c\xb2\xa1") else ">"
        primero = True
        while header := f.read(16):
            if len(header) != 16:
                raise ValueError("cabecera de paquete truncada")
            segundos, _, longitud, _ = struct.unpack(orden + "IIII", header)
            datos = f.read(longitud)
            if len(datos) != longitud:
                raise ValueError("paquete truncado")
            minute = segundos // 60 * 60
            bins[minute] += 16 + longitud + (24 if primero else 0)
            primero = False
    if sum(bins.values()) != ruta.stat().st_size:
        raise ValueError("PCAP no concilia con tamaño de fichero")
    return dict(bins)


def minutos_jsonl(ruta: Path) -> dict[int, int]:
    bins = collections.Counter()
    with ruta.open("rb") as f:
        for linea in f:
            evento = json.loads(linea)
            marca = evento.get("utc")
            if not marca:
                raise ValueError("línea de referencia DC1 sin UTC")
            epoch = dt.datetime.fromisoformat(marca.replace("Z", "+00:00")).timestamp()
            bins[int(epoch) // 60 * 60] += len(linea)
    if sum(bins.values()) != ruta.stat().st_size:
        raise ValueError("JSONL no concilia con tamaño de fichero")
    return dict(bins)


def suma_bins(*partes: dict[int, int]) -> dict[int, int]:
    total = collections.Counter()
    for parte in partes:
        total.update(parte)
    return dict(total)


def pico(bins: dict[int, int]) -> dict:
    minuto = max(bins, key=bins.get)
    return {"max_b_min": bins[minuto], "minuto_epoch": minuto,
            "minuto_utc": dt.datetime.fromtimestamp(minuto, dt.timezone.utc).isoformat(),
            "minutos_con_bytes": len(bins), "bytes_total": sum(bins.values())}


def tasa_max_patrones(proyeccion: dict, campo: str) -> int:
    return sum(math.ceil(p["tasas"][campo]["max_b_min"] * p["duracion_49h_s"] / 60)
               for p in proyeccion["patrones"])


def patron(fase: dict) -> str:
    return ",".join(f"{p}:{nivel}" for p, nivel in sorted(fase["perfiles"].items()))


def maximos_por_patron(bins: dict[int, int], piloto: dict, proyeccion: dict) -> dict:
    inicio = proyeccion["inicio_generador_epoch"]
    muestras = collections.defaultdict(list)
    for minuto, bytes_ in bins.items():
        t0, t1 = minuto - inicio, minuto + 60 - inicio
        fase = next((n for n in piloto["niveles"] if n["inicio_s"] <= t0 and t1 <= n["fin_s"]), None)
        if fase is not None:
            muestras[patron(fase)].append(bytes_)
    filas, suma = [], 0
    for p in proyeccion["patrones"]:
        valores = muestras[p["patron"]]
        if not valores:
            raise ValueError("sin minuto puro para patrón de referencia " + p["patron"])
        maximo = max(valores)
        total = math.ceil(maximo * p["duracion_49h_s"] / 60)
        suma += total
        filas.append({"patron": p["patron"], "minutos_puros": len(valores),
                      "max_b_min": maximo, "proyeccion_b": total})
    return {"total_b": suma, "patrones": filas}


def local(nombre: str, libre: int, variable_49h: int, tasa_margen: int, reserva: int) -> dict:
    # 2940 minutos efectivos + márgenes de captura de 270 s.
    variable = variable_49h + math.ceil(tasa_margen * 4.5)
    requeridos = math.ceil(variable * 1.25) + reserva
    return {"equipo": nombre, "libre_b": libre, "pico_observado_b_min": tasa_margen,
            "crecimiento_49h_b": variable_49h,
            "crecimiento_49h_y_margenes_b": variable, "margen_variable_25_pct_b": math.ceil(variable * .25),
            "reserva_b": reserva, "requerido_b": requeridos,
            "holgura_b": libre - requeridos, "cabe": libre >= requeridos}


def sensor(libre: int, pcap: int, eve: int, srv_49h: int, dc1_49h: int,
           pcap_pico: int, eve_pico: int, srv_pico: int, dc1_pico: int,
           gen: int, pico_cierre: int) -> dict:
    margen = math.ceil((pcap_pico + 2 * eve_pico + srv_pico + dc1_pico) * 4.5)
    componentes = {"pcap_sin_comprimir_b": pcap,
                   "eve_fuente_crecimiento_b": eve,
                   "eve_copia_archivada_b": eve,
                   "referencia_srvdmz_copia_b": srv_49h,
                   "referencia_dc1_copia_b": dc1_49h,
                   "generador_y_registros_b": gen,
                   "margenes_270_s_b": margen}
    base = sum(componentes.values())
    variable = math.ceil(base * .25)
    temporal = max(15_000_000_000, pico_cierre)
    reserva = 4_000_000_000
    requerido = base + variable + temporal + reserva
    return {"libre_b": libre, "componentes_b": componentes,
            "margen_variable_25_pct_b": variable, "temporal_cierre_b": temporal,
            "reserva_parada_b": reserva, "requerido_b": requerido,
            "holgura_b": libre - requerido, "cabe": libre >= requerido}


def calcular(paquete: Path, evidencia: Path) -> dict:
    ident = paquete.name
    registros = paquete / "pruebas" / ident / "registros"
    capacidad = cargar(evidencia / "capacidad-equipos-pospiloto.json")
    volumen = [json.loads(s) for s in (evidencia / "volumen/volumen.jsonl").read_text(encoding="utf-8").splitlines() if s]
    proyeccion = cargar(evidencia / "volumen/proyeccion-49h.json")
    piloto = cargar(paquete / "pruebas" / ident / "generador" / ident / "programa.json")
    anterior = cargar(evidencia / "presupuesto-49h-postdespliegue.json")
    srv_bins = minutos_pcap(registros / f"extremo-{ident}.pcap")
    dc1_bins = suma_bins(minutos_pcap(registros / f"dns-{ident}.pcap"),
                         minutos_jsonl(registros / f"dns-{ident}.jsonl"))
    srv, dc1 = pico(srv_bins), pico(dc1_bins)
    srv_pat, dc1_pat = maximos_por_patron(srv_bins, piloto, proyeccion), maximos_por_patron(dc1_bins, piloto, proyeccion)
    pcap_max = max(volumen, key=lambda x: x["pcap_bytes"])
    eve_max = max(volumen, key=lambda x: x["eve_bytes"])
    p_pat = tasa_max_patrones(proyeccion, "pcap_bytes")
    e_pat = tasa_max_patrones(proyeccion, "eve_bytes")
    p_global = pcap_max["pcap_bytes"] * 2940
    e_global = eve_max["eve_bytes"] * 2940
    generador = anterior["partidas_adicionales_requeridas_b"]["generador_y_registros"]
    pico_cierre = anterior["observado"]["pico_descenso_libre_cierre_b"]
    sfree = capacidad["sensor1"]["libre_b"]
    return {"tipo": "sensibilidad_tecnica_sin_captura_49h",
            "fuentes": ["volumen/volumen.jsonl", "volumen/proyeccion-49h.json",
                        "presupuesto-49h-postdespliegue.json", "capacidad-equipos-pospiloto.json",
                        "referencias PCAP/JSONL saneadas de la release"],
            "metodo": "Máximo de bytes en cada minuto UTC observado. PCAP: cabecera y longitud de registros por timestamp; DC1: PCAP + líneas JSONL por utc. Se supone el máximo sostenido los 2940 minutos; es sensibilidad, no pronóstico. Márgenes 270 s, 25 % variable y reservas explícitas. Se conserva la proyección anterior por P95/media.",
            "maximos_observados": {"sensor1_pcap": pico({int(v["minuto_epoch"]): int(v["pcap_bytes"]) for v in volumen}),
                                    "sensor1_eve": pico({int(v["minuto_epoch"]): int(v["eve_bytes"]) for v in volumen}),
                                    "srvdmz_pcap": srv, "dc1_pcap_jsonl": dc1},
            "referencias_maximos_por_patron": {"srvdmz": srv_pat, "dc1": dc1_pat},
            "referencia_original_por_patrones": {"requerido_b": anterior["requerido_b"],
                                                 "proyeccion_pcap_b": proyeccion["proyeccion_49h_b"]["pcap_bytes"],
                                                 "proyeccion_eve_b": proyeccion["proyeccion_49h_b"]["eve_bytes"]},
            "sensor1": {"maximos_por_patron": sensor(sfree, p_pat, e_pat, srv_pat["total_b"], dc1_pat["total_b"],
                                                       pcap_max["pcap_bytes"], eve_max["eve_bytes"],
                                                       srv["max_b_min"], dc1["max_b_min"], generador, pico_cierre),
                        "maximo_global_sostenido": sensor(sfree, p_global, e_global,
                                                           srv["max_b_min"] * 2940, dc1["max_b_min"] * 2940,
                                                           pcap_max["pcap_bytes"], eve_max["eve_bytes"],
                                                           srv["max_b_min"], dc1["max_b_min"], generador, pico_cierre)},
            "srvdmz": {"maximos_por_patron": local("srvdmz", capacidad["srvdmz"]["libre_b"],
                                                srv_pat["total_b"], srv["max_b_min"], 1_000_000_000),
                       "maximo_global_sostenido": local("srvdmz", capacidad["srvdmz"]["libre_b"],
                                                        srv["max_b_min"] * 2940, srv["max_b_min"], 1_000_000_000)},
            "dc1": {"maximos_por_patron": local("dc1", capacidad["dc1"]["libre_b"],
                                             dc1_pat["total_b"], dc1["max_b_min"], 1_000_000_000),
                    "maximo_global_sostenido": local("dc1", capacidad["dc1"]["libre_b"],
                                                     dc1["max_b_min"] * 2940, dc1["max_b_min"], 1_000_000_000)}}


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--paquete", type=Path, required=True)
    p.add_argument("--evidencia", type=Path, required=True)
    p.add_argument("--salida", type=Path, required=True)
    a = p.parse_args()
    resultado = calcular(a.paquete, a.evidencia)
    a.salida.write_text(json.dumps(resultado, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps({"sensor1_patron": resultado["sensor1"]["maximos_por_patron"]["holgura_b"],
                      "sensor1_global": resultado["sensor1"]["maximo_global_sostenido"]["holgura_b"],
                      "srvdmz_patron": resultado["srvdmz"]["maximos_por_patron"]["holgura_b"],
                      "srvdmz_global": resultado["srvdmz"]["maximo_global_sostenido"]["holgura_b"],
                      "dc1_global": resultado["dc1"]["maximo_global_sostenido"]["holgura_b"]}))


if __name__ == "__main__":
    main()
