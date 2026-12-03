#!/usr/bin/env python3
"""Tres tandas NTP vigiladas, sin trÃ¡fico V2; aborta al primer fallo."""
import argparse
import os
import json
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path

import ejecutar_supervision_c10 as sup
import regla_temporal_prospectiva as prospectiva
import validar_reloj_vips as vip


def preflight_dos_vip(base):
    orden = Path(__file__).with_name("comprobar_parado.sh")
    r = subprocess.run(["bash", str(orden)], capture_output=True, text=True,
                       stdin=subprocess.DEVNULL, timeout=40)
    (base / "parada-preflight.jsonl").write_text(r.stdout, encoding="utf-8")
    (base / "parada-preflight.stderr.txt").write_text(r.stderr, encoding="utf-8")
    try:
        parada = json.loads(r.stdout.splitlines()[-1])
    except (IndexError, ValueError) as exc:
        raise RuntimeError("parada_ilegible") from exc
    if r.returncode or parada.get("parado") != "si":
        raise RuntimeError("laboratorio_no_parado")
    fuentes_vigentes(base, "inicio")
    if shutil.disk_usage(base).free < 100_000_000:
        raise RuntimeError("espacio_bastion_insuficiente")
    lectura = vip.corte()
    sup.guardar(base / "identidad-preflight.json", lectura)
    identidad = vip.validar([lectura], lectura["wall_ns"] / 1e9,
                            lectura["wall_ns"] / 1e9)
    sup.guardar(base / "identidad-preflight-evaluada.json", identidad)
    if identidad["estado"] != "valido":
        raise RuntimeError("identidad_vips_preflight:" + identidad["estado"])


def fuentes_vigentes(base, etiqueta):
    instantanea = json.loads((base / f"instantanea-{etiqueta}.json").read_text())
    salidas = {x["equipo"]: x["stdout"] for x in instantanea["consultas"]}
    if "Server: 10.10.60.1 " not in salidas["sensor"]:
        raise RuntimeError("sensor_fuente_distinta")
    if not any(x.startswith("^* 10.10.10.1 ") for x in salidas["dc1"].splitlines()):
        raise RuntimeError("dc1_fuente_distinta")
    if "sync_ntp" not in salidas["a"] or "leap_none" not in salidas["a"]:
        raise RuntimeError("ntpd_a_no_sincronizado")


def capturar_marcadores(base, etiqueta):
    datos = {}
    for nombre, host in vip.EQUIPOS.items():
        r = subprocess.run(sup.ssh(host, "stat -f '%i %z' /var/log/system.log /var/log/ntpd.log"),
                           capture_output=True, text=True, stdin=subprocess.DEVNULL,
                           timeout=10)
        try:
            filas = [[int(y) for y in x.split()] for x in r.stdout.splitlines()]
            if r.returncode or len(filas) != 2 or any(len(x) != 2 for x in filas):
                raise ValueError("stat incompleto")
            datos[nombre] = dict(zip(("system", "ntpd"),
                                     ({"inode": x[0], "size": x[1]} for x in filas)))
        except ValueError as exc:
            sup.guardar(base / f"eventos-{etiqueta}-error.json",
                        {"equipo": nombre, "rc": r.returncode, "stdout": r.stdout,
                         "stderr": r.stderr})
            raise RuntimeError("logs_carp_ntpd_ilegibles") from exc
    sup.guardar(base / f"eventos-{etiqueta}-marcadores.json", datos)
    return datos


def leer_eventos(base, inicio, etiqueta="fin"):
    fin = capturar_marcadores(base, etiqueta)
    resultados = {}
    for nombre in vip.EQUIPOS:
        resultados[nombre] = {}
        for tipo in ("system", "ntpd"):
            antes, despues = inicio[nombre][tipo], fin[nombre][tipo]
            ruta = f"/var/log/{tipo}.log"
            if despues["inode"] == antes["inode"]:
                if despues["size"] < antes["size"]:
                    raise RuntimeError(f"logs_{nombre}_{tipo}_truncado")
                orden = f"tail -c +{antes['size'] + 1} {ruta}"
            else:
                giro = subprocess.run(sup.ssh(vip.EQUIPOS[nombre],
                                              f"stat -f '%i' {ruta}.0"),
                                      capture_output=True, text=True,
                                      stdin=subprocess.DEVNULL, timeout=10)
                if giro.returncode or giro.stdout.strip() != str(antes["inode"]):
                    raise RuntimeError(f"logs_{nombre}_{tipo}_giro_no_trazable")
                orden = f"tail -c +{antes['size'] + 1} {ruta}.0; cat {ruta}"
            r = subprocess.run(sup.ssh(vip.EQUIPOS[nombre], orden),
                               capture_output=True, text=True,
                               stdin=subprocess.DEVNULL, timeout=15)
            resultados[nombre][tipo] = {"rc": r.returncode,
                                        "stdout": r.stdout, "stderr": r.stderr,
                                        "orden": orden}
            if r.returncode:
                sup.guardar(base / f"eventos-{etiqueta}-error.json", resultados)
                raise RuntimeError(f"logs_{nombre}_{tipo}_ilegibles")
    sup.guardar(base / f"eventos-{etiqueta}-delta.json", resultados)
    return resultados


def verificar_eventos(delta):
    resultados = {}
    for nombre in vip.EQUIPOS:
        nuevos = [x for tipo in ("system", "ntpd")
                  for x in delta[nombre][tipo]["stdout"].splitlines()]
        eventos = [x for x in nuevos if re.search(r"carp|ntpd|clock.*step", x, re.I)]
        resultados[nombre] = {"lineas_nuevas": len(nuevos), "eventos": eventos}
    return resultados


def ejecutar(base, t0, modo="misma_ip", regla="historica_025"):
    if modo not in ("misma_ip", "vip_mismo_reloj"):
        raise ValueError("modo NTP desconocido")
    if regla not in ("historica_025", "prospectiva_v1", "observacion_intervalos_v2") or (
            regla in ("prospectiva_v1", "observacion_intervalos_v2") and modo != "vip_mismo_reloj"):
        raise ValueError("regla prospectiva requiere dos VIP")
    if regla == "observacion_intervalos_v2" and os.environ.get("CF_ADQUIRENTE_RELOJ") != "nativo":
        raise ValueError("observacion_intervalos_v2 requiere CF_ADQUIRENTE_RELOJ=nativo")
    if base.exists() or t0 % 60 or t0 < time.time() + 180:
        raise ValueError("ID existente o T0 sin al menos 180 s de margen")
    base.mkdir(parents=True)
    procesos = {}
    try:
        sup.capturar_instantaneas(base, "inicio")
        sup.verificar_scripts(base, regla)
        if modo == "vip_mismo_reloj":
            preflight_dos_vip(base)
            eventos_inicio = capturar_marcadores(base, "inicio")
        hasta = t0 + 160  # al menos T0+152; margen para la Ãºltima auditorÃ­a
        sup.guardar(base / "control.json", {"id": base.name, "t0": t0, "iniciado_epoch": time.time(),
                    "hasta_vigilantes": hasta, "modo": modo, "regla": regla,
                    "referencia_sensor": "10.10.60.1" if modo == "vip_mismo_reloj" else "10.10.10.1",
                    "referencia_dc1": "10.10.10.1",
                    "tandas": [t0, t0 + 60, t0 + 120],
                    "muestras_por_host": 8, "intervalo_s": 4,
                    "objetivo_incertidumbre_ms": 0.25})
        for nombre, host, remoto in (("sensor", sup.SENSOR, sup.REMOTE_SENSOR),
                                      ("dc1", sup.DC1, sup.REMOTE_DC1)):
            with (base / f"vigilante-{nombre}.jsonl").open("x") as salida, \
                 (base / f"vigilante-{nombre}.stderr.txt").open("x") as error:
                procesos[nombre] = subprocess.Popen(
                    sup.ssh(host, "python3", f"{remoto}/vigilar_reloj_c10.py",
                            "-", "--hasta-epoch", str(hasta), "--adquirente", os.environ.get("CF_ADQUIRENTE_RELOJ", "python"),
                    *(["--regla", "observacion_intervalos_v2", "--desde-epoch", str(t0)] if regla == "observacion_intervalos_v2" else [])),
                    stdin=subprocess.DEVNULL, stdout=salida, stderr=error)
        if modo == "vip_mismo_reloj":
            with (base / "vigilante-vips.jsonl").open("x") as salida, \
                 (base / "vigilante-vips.stderr.txt").open("x") as error:
                procesos["vips"] = subprocess.Popen(
                    [sys.executable, str(Path(__file__).with_name("validar_reloj_vips.py")),
                     "--hasta-epoch", str(hasta)],
                    stdin=subprocess.DEVNULL, stdout=salida, stderr=error)
        sup.evento(base, "inicio", t0=t0, hasta=hasta)
        for t in (t0, t0 + 60, t0 + 120):
            argumentos = (base, t, procesos,
                          "10.10.60.1" if modo == "vip_mismo_reloj" else "10.10.10.1",
                          "10.10.10.1", modo)
            if regla in ("prospectiva_v1", "observacion_intervalos_v2"):
                sup.tanda(*argumentos, regla=regla)
            else:
                sup.tanda(*argumentos)
            sup.capturar_instantaneas(base, f"tanda-{t}")
            if regla in ("prospectiva_v1", "observacion_intervalos_v2"):
                fuentes_vigentes(base, f"tanda-{t}")
        for nombre, proc in procesos.items():
            if proc.wait(timeout=20):
                raise RuntimeError(f"vigilante_{nombre}_rc={proc.returncode}")
        if regla == "historica_025":
            sup.verificar_serie(base, t0, t0 + 120, "serie-tres-tandas.json", modo)
        if modo == "vip_mismo_reloj":
            delta = leer_eventos(base, eventos_inicio)
            revision = verificar_eventos(delta)
            sup.guardar(base / "eventos-evaluados.json", revision)
            if any(x["eventos"] for x in revision.values()):
                raise RuntimeError("evento_carp_ntpd_durante_tandas")
        if regla in ("prospectiva_v1", "observacion_intervalos_v2"):
            tandas = [{"previsto_epoch": t, **{nombre: json.loads(
                (base / f"tanda-{t}-{archivo}.json").read_text(encoding="utf-8-sig"))
                for nombre, archivo in (("sensor1", "sensor"), ("dc1", "dc1"),
                                        ("auditoria", "auditoria"))}}
                for t in (t0, t0 + 60, t0 + 120)]
            leer = lambda nombre: sup.auditar_serie_ntp_c10.leer_jsonl(
                base / f"vigilante-{nombre}.jsonl")
            resultado = prospectiva.evaluar_serie(
                tandas, leer("sensor"), leer("dc1"), leer("vips"),
                revision, t0, t0 + 120, regla, exigir_cierre=regla == "observacion_intervalos_v2")
            sup.guardar(base / "serie-tres-tandas.json", resultado)
            if resultado["estado"] != prospectiva.estado_apto(regla):
                raise RuntimeError("serie_prospectiva_no_conforme:" + resultado["estado"])
        sup.guardar(base / "fin.json", {"estado": "condicionada_no_certifica",
                    "fin_bastion_epoch": time.time()})
        sup.evento(base, "fin", estado="condicionada_no_certifica")
        return 0
    except Exception as exc:
        sup.guardar(base / "fallo.json", {**({"observaciones": exc.resultados} if hasattr(exc, "resultados") else {}), "motivo": str(exc)[:500],
                    "epoch_bastion": time.time()})
        sup.evento(base, "fallo", detalle=str(exc)[:500])
        try:
            sup.capturar_instantaneas(base, "aborto")
        except Exception as instantanea_error:
            sup.evento(base, "instantanea_aborto_fallida",
                       detalle=str(instantanea_error)[:500])
        if modo == "vip_mismo_reloj":
            try:
                capturar_marcadores(base, "aborto")
            except Exception as log_error:
                sup.evento(base, "eventos_aborto_fallidos", detalle=str(log_error)[:500])
        return 3
    finally:
        for proc in procesos.values():
            if proc.poll() is None:
                proc.terminate()
                try:
                    proc.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    proc.kill()


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("directorio", type=Path)
    p.add_argument("--t0", type=int, required=True)
    p.add_argument("--modo", choices=("misma_ip", "vip_mismo_reloj"), default="misma_ip")
    p.add_argument("--regla", choices=("historica_025", "prospectiva_v1", "observacion_intervalos_v2"),
                   default="historica_025")
    a = p.parse_args()
    sys.exit(ejecutar(a.directorio, a.t0, a.modo, a.regla))
