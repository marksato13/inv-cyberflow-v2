#!/usr/bin/env python3
"""Evidencia continua de dos VIP atendidas por un ntpd de pfSense A.

Las consultas se hacen a las IP físicas; el tiempo de cobertura es del bastión.
Una lectura incompleta no se convierte en continuidad demostrada.
"""
import argparse
from concurrent.futures import ThreadPoolExecutor
import json
import re
import subprocess
import time
from pathlib import Path


EQUIPOS = {"a": "admin@10.10.10.2", "b": "admin@10.10.10.3"}
ORDEN = ("hostname; sysctl -n kern.boottime; "
         "ps -axww -o pid,lstart,command | grep '[n]tpd'; "
         "sockstat -4 -l -P udp | grep ntpd; "
         "ifconfig vmx3.10; ifconfig vmx3.60")
VIP = {"10": ("10.10.10.1", "120"), "60": ("10.10.60.1", "125")}


def interpretar(raw):
    lineas = raw.splitlines()
    if not lineas:
        raise ValueError("hostname ausente")
    boot = re.search(r"sec\s*=\s*(\d+)", raw)
    procesos = re.findall(r"^\s*(\d+)\s+(.+?)\s+(/usr/local/sbin/ntpd\s+[^\n]+)$",
                           raw, re.M)
    if not boot or len(procesos) != 1:
        raise ValueError("arranque o proceso ntpd ambiguo")
    pid, inicio, comando = procesos[0]
    interfaces = {}
    for vlan, (ip, vhid) in VIP.items():
        bloque = re.search(r"^vmx3\." + vlan + r":([^\n]*\n(?:[ \t]+[^\n]*\n)*)", raw, re.M)
        if not bloque or not re.search(r"\binet\s+" + re.escape(ip) + r"\b", bloque.group()):
            raise ValueError("IP de VIP ausente en vmx3." + vlan)
        carp = re.search(r"carp:\s+(MASTER|BACKUP).*?vhid\s+" + vhid + r"\b",
                         bloque.group())
        if not carp:
            raise ValueError("CARP ilegible en vmx3." + vlan)
        interfaces[vlan] = {"ip": ip, "vhid": int(vhid), "carp": carp.group(1)}
    sockets = {}
    for _, (ip, _) in VIP.items():
        lineas_socket = [x for x in lineas if "ntpd" in x and re.search(
            r"\b" + re.escape(ip) + r":123\b", x)]
        if len(lineas_socket) != 1:
            raise ValueError("socket NTP ausente o ambiguo: " + ip)
        campos = lineas_socket[0].split()
        if len(campos) < 6 or campos[2] != pid:
            raise ValueError("socket ligado a otro PID: " + ip)
        sockets[ip] = int(pid)
    return {"hostname": lineas[0], "boot_sec": int(boot.group(1)),
            "pid": int(pid), "inicio": inicio.strip(), "comando": comando.strip(),
            "interfaces": interfaces, "sockets": sockets}


def consultar(nombre):
    envio = time.time()
    try:
        r = subprocess.run(["ssh", "-n", "-o", "BatchMode=yes", "-o",
                            "ConnectTimeout=4", EQUIPOS[nombre], ORDEN],
                           stdin=subprocess.DEVNULL, capture_output=True,
                           text=True, timeout=5)
        recepcion = time.time()
        dato = {"envio_epoch": envio, "recepcion_epoch": recepcion,
                "rc": r.returncode, "raw": r.stdout, "stderr": r.stderr}
        if r.returncode == 0:
            dato["estado"] = interpretar(r.stdout)
        else:
            dato["error"] = "ssh_rc=" + str(r.returncode)
    except (OSError, subprocess.TimeoutExpired, ValueError) as exc:
        dato = {"envio_epoch": envio, "recepcion_epoch": time.time(),
                "error": str(exc)}
    return dato


def corte():
    with ThreadPoolExecutor(max_workers=2) as pool:
        a, b = list(pool.map(consultar, ("a", "b")))
    return {"wall_ns": time.time_ns(), "equipo": "vips",
            "a": a, "b": b}


def validar(muestras, desde, hasta, max_gap_s=5):
    problemas, insuficiencias = [], []
    if not muestras:
        return {"estado": "indeterminado", "problemas": [],
                "insuficiencias": ["sin lecturas de identidad/CARP"]}
    if any(not isinstance(x, dict) or x.get("equipo") != "vips" for x in muestras):
        insuficiencias.append("lectura de identidad ilegible")
    lecturas = [x for x in muestras if isinstance(x, dict) and x.get("equipo") == "vips"]
    if not lecturas:
        return {"estado": "indeterminado", "problemas": problemas,
                "insuficiencias": insuficiencias}
    tiempos = [x.get("wall_ns", 0) / 1e9 for x in lecturas]
    if tiempos[0] > desde or tiempos[-1] < hasta:
        insuficiencias.append("cobertura de identidad incompleta")
    if any(b <= a or b-a > max_gap_s for a, b in zip(tiempos, tiempos[1:])):
        insuficiencias.append("hueco o tiempo no creciente en identidad")
    anclas = {}
    for x in lecturas:
        for nombre, carp_esperado, hostname in (("a", "MASTER", "pfsense-a.ninjasec.lab"),
                                                ("b", "BACKUP", "pfsense-b.ninjasec.lab")):
            entrada = x.get(nombre, {})
            estado = entrada.get("estado")
            if entrada.get("error") or not isinstance(estado, dict):
                insuficiencias.append("consulta ilegible de " + nombre)
                continue
            if entrada.get("recepcion_epoch", 0) - entrada.get("envio_epoch", 0) > 2:
                insuficiencias.append("consulta lenta de " + nombre)
            if estado.get("hostname") != hostname:
                problemas.append("identidad de " + nombre + " distinta")
            clave = (estado.get("hostname"), estado.get("boot_sec"),
                     estado.get("pid"), estado.get("inicio"), estado.get("comando"))
            if nombre in anclas and clave != anclas[nombre]:
                problemas.append("reinicio o cambio de ntpd en " + nombre)
            anclas.setdefault(nombre, clave)
            for vlan, (ip, vhid) in VIP.items():
                interfaz = estado.get("interfaces", {}).get(vlan, {})
                if (interfaz.get("ip") != ip or interfaz.get("vhid") != int(vhid)
                        or interfaz.get("carp") != carp_esperado):
                    problemas.append("CARP/IP cambió en " + nombre + "/" + vlan)
                if estado.get("sockets", {}).get(ip) != estado.get("pid"):
                    problemas.append("VIP atendida por otro daemon en " + nombre)
            if entrada.get("recepcion_epoch", 0) < entrada.get("envio_epoch", 0):
                insuficiencias.append("marcas de consulta invertidas")
    if len(anclas) != 2:
        insuficiencias.append("faltan ambos equipos")
    estado = "fallo" if problemas else "indeterminado" if insuficiencias else "valido"
    return {"estado": estado, "problemas": sorted(set(problemas)),
            "insuficiencias": sorted(set(insuficiencias)),
            "lecturas": len(lecturas), "desde_epoch": desde, "hasta_epoch": hasta,
            "anclas": anclas}


def vigilar(hasta, periodo=2):
    while time.time() <= hasta:
        x = corte()
        comprobacion = validar([x], x["wall_ns"] / 1e9, x["wall_ns"] / 1e9)
        if comprobacion["estado"] != "valido":
            x["alerta"] = "; ".join(comprobacion["problemas"] +
                                     comprobacion["insuficiencias"])
        print(json.dumps(x, ensure_ascii=False), flush=True)
        if x.get("alerta"):
            return 3
        # Nunca dormir mas alla del plazo: la salida queda en hasta + una consulta.
        time.sleep(max(0, min(periodo - (time.time() - x["wall_ns"] / 1e9),
                              hasta - time.time())))
    return 0


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--hasta-epoch", type=float, required=True)
    p.add_argument("--periodo-s", type=float, default=2)
    args = p.parse_args()
    raise SystemExit(vigilar(args.hasta_epoch, args.periodo_s))
