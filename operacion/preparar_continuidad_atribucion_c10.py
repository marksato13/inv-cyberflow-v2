#!/usr/bin/env python3
"""Deriva continuidad diagnóstica de vigilantes y eventos originales."""
import argparse
import hashlib
import json
from pathlib import Path

import auditar_serie_ntp_c10 as serie


def preparar(control, sensor, dc1, vips, eventos, eventos_delta, rutas):
    desde, hasta = control["desde_epoch"], control["hasta_epoch"]
    motivos, fallos = [], []
    if control.get("regla") not in ("prospectiva_v1", "observacion_intervalos_v2", "diagnostico_adquisicion_v3") or control.get("modo") != "vip_mismo_reloj":
        motivos.append("control temporal no usa la regla prospectiva de dos VIP")
    estados = {}
    for nombre, muestras in (("sensor", sensor), ("dc1", dc1)):
        try:
            if control.get("regla") in ("observacion_intervalos_v2", "diagnostico_adquisicion_v3"):
                from observacion_intervalos import auditar
                estados[nombre] = auditar(muestras, desde, hasta+32, exigir_cierre=True)
                fallos.extend(nombre + ": " + x for x in estados[nombre]["fallos"])
                motivos.extend(nombre + ": " + x for x in estados[nombre]["insuficiencias"])
                motivos.append(nombre + ": compatibilidad observacional no acredita continuidad fisica")
                continue
            estados[nombre] = serie.continuidad_entre_tandas(muestras, desde, hasta + 32)
            if not estados[nombre]["ok"]:
                problemas = " ".join(estados[nombre].get("problemas", []))
                if any(x in problemas for x in ("alerta", "salto", "deriva superior",
                                                 "marca no creciente")):
                    fallos.append(nombre + ": " + problemas)
                else:
                    motivos.append(nombre + ": " + problemas)
        except (KeyError, TypeError, ValueError, IndexError) as exc:
            motivos.append(nombre + ": vigilante ilegible: " + str(exc))
    if (len(estados) != 2 or not all(x.get("equipo") for x in estados.values()) or
            estados["sensor"].get("equipo") == estados["dc1"].get("equipo")):
        motivos.append("vigilantes de Sensor1/DC1 no independientes")
    try:
        identidad = serie.cargar_validador_vips().validar(vips, desde, hasta + 32)
        if identidad["estado"] == "fallo":
            fallos.append("identidad/CARP cambiaron")
        elif identidad["estado"] != "valido":
            motivos.append("identidad/CARP insuficientes")
    except (KeyError, TypeError, ValueError, IndexError) as exc:
        motivos.append("vigilante VIP ilegible: " + str(exc))
    if not isinstance(eventos, dict) or set(eventos) != {"a", "b"}:
        motivos.append("eventos CARP/ntpd ausentes")
    elif any(not isinstance(x, dict) or not isinstance(x.get("eventos"), list)
             for x in eventos.values()):
        motivos.append("eventos CARP/ntpd ilegibles")
    elif any(x["eventos"] for x in eventos.values()):
        fallos.append("evento CARP/ntpd demostrado")
    try:
        from ejecutar_tres_tandas_ntp import verificar_eventos
        if verificar_eventos(eventos_delta) != eventos:
            motivos.append("resumen de eventos no coincide con logs conservados")
    except (KeyError, TypeError, ValueError) as exc:
        motivos.append("logs de eventos ilegibles: " + str(exc))
    if control.get("regla") in ("observacion_intervalos_v2", "diagnostico_adquisicion_v3"):
        dc1 = [x for x in dc1 if not isinstance(x, dict) or x.get("tipo") != "cierre_observacion"]
    if not dc1 or any(not isinstance(x.get("wall_ns"), int) for x in dc1):
        motivos.append("eje temporal DC1 ausente")
    estado = "fallo" if fallos else "indeterminada" if motivos else "verificada"
    return {"estado": estado, "motivos": motivos, "fallos": fallos,
            "desde_dc1_epoch": dc1[0]["wall_ns"] / 1e9 if dc1 and
            isinstance(dc1[0].get("wall_ns"), int) else None,
            "hasta_dc1_epoch": dc1[-1]["wall_ns"] / 1e9 if dc1 and
            isinstance(dc1[-1].get("wall_ns"), int) else None,
            "evidencia": {k: {"ruta": str(p), "sha256": hashlib.sha256(p.read_bytes()).hexdigest()}
                          for k, p in rutas.items()},
            "limite": "no acredita continuidad fisica ni cota de deriva entre anclas" if control.get("regla") in ("observacion_intervalos_v2", "diagnostico_adquisicion_v3") else "sin saltos observados; no acredita cota física de deriva entre anclas"}


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for nombre in ("control", "vigilante_sensor", "vigilante_dc1", "vigilante_vips",
                   "eventos", "eventos_delta", "salida"):
        p.add_argument(nombre, type=Path)
    a = p.parse_args()
    if a.salida.exists():
        p.error("salida existente: no sobrescribir evidencia")
    rutas = {k: getattr(a, k) for k in ("control", "vigilante_sensor",
            "vigilante_dc1", "vigilante_vips", "eventos", "eventos_delta")}
    try:
        datos = {k: json.loads(r.read_text(encoding="utf-8-sig")) if k in ("control", "eventos")
                 else serie.leer_jsonl(r) for k, r in rutas.items()}
        resultado = preparar(datos["control"], datos["vigilante_sensor"],
                            datos["vigilante_dc1"], datos["vigilante_vips"],
                            datos["eventos"], datos["eventos_delta"], rutas)
    except (OSError, ValueError, KeyError, TypeError) as exc:
        resultado = {"estado": "indeterminada", "motivos": ["fuente ilegible: " + str(exc)],
                     "fallos": [], "evidencia": {}}
    a.salida.write_text(json.dumps(resultado, ensure_ascii=False, indent=2) + "\n",
                        encoding="utf-8", newline="\n")
    raise SystemExit(0 if resultado["estado"] == "verificada" else 3)
