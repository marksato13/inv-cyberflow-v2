#!/usr/bin/env python3
"""Sonda temporal efímera entre dos equipos, sin cambiar NTP ni el reloj."""
import argparse
import json
import socket
import struct
import time


def servidor(puerto, segundos):
    fin = time.monotonic() + segundos
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
        s.bind(("0.0.0.0", puerto))
        s.settimeout(1)
        while time.monotonic() < fin:
            try:
                datos, origen = s.recvfrom(64)
            except socket.timeout:
                continue
            t2 = time.time()
            if len(datos) == 8:
                s.sendto(datos + struct.pack("!dd", t2, time.time()), origen)


def cliente(host, puerto, n, intervalo):
    muestras = []
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
        s.settimeout(0.5)
        for i in range(n):
            t1 = time.time()
            try:
                s.sendto(struct.pack("!d", t1), (host, puerto))
                datos, origen = s.recvfrom(64)
                t4 = time.time()
                if origen[0] != host or len(datos) != 24:
                    raise ValueError("respuesta inválida")
                eco, t2, t3 = struct.unpack("!ddd", datos)
                if eco != t1:
                    raise ValueError("respuesta de otra muestra")
                muestras.append({"i": i, "t1": t1, "t2": t2, "t3": t3, "t4": t4,
                                 "dc1_menos_sensor_ms": ((t2-t1)+(t3-t4))*500,
                                 "rtt_red_ms": ((t4-t1)-(t3-t2))*1000})
            except (OSError, ValueError) as exc:
                muestras.append({"i": i, "error": str(exc)})
            time.sleep(intervalo)
    print(json.dumps({"metodo": "UDP cuatro marcas, puerto efímero; sin ajuste",
                      "origen": socket.gethostname(), "destino": host, "muestras": muestras}, indent=2))


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    sub = p.add_subparsers(dest="modo", required=True)
    ps = sub.add_parser("servidor")
    ps.add_argument("--puerto", type=int, default=54321)
    ps.add_argument("--segundos", type=int, default=90)
    pc = sub.add_parser("cliente")
    pc.add_argument("host")
    pc.add_argument("--puerto", type=int, default=54321)
    pc.add_argument("--muestras", type=int, default=50)
    pc.add_argument("--intervalo", type=float, default=0.2)
    a = p.parse_args()
    if a.modo == "servidor":
        servidor(a.puerto, a.segundos)
    else:
        cliente(a.host, a.puerto, a.muestras, a.intervalo)
