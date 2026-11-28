#!/usr/bin/env python3
"""Mide sin ajustar relojes el desfase NTP entre este equipo y otro."""
import argparse
import json
import socket
import struct
import time

EPOCA_NTP = 2208988800


def sello_ntp(t):
    entero = int(t) + EPOCA_NTP
    return struct.pack("!II", entero, int((t - int(t)) * (1 << 32)))


def leer_ntp(datos):
    entero, fraccion = struct.unpack("!II", datos)
    return entero - EPOCA_NTP + fraccion / (1 << 32)


def medir(host, n, espera, intervalo):
    datos = []
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
        s.settimeout(espera)
        for i in range(n):
            t1 = time.time()
            peticion = bytearray(48)
            peticion[0] = 0x23
            peticion[40:48] = sello_ntp(t1)
            try:
                s.sendto(peticion, (host, 123))
                respuesta, origen = s.recvfrom(512)
                t4 = time.time()
                if len(respuesta) < 48 or origen[0] != host or respuesta[0] & 7 != 4:
                    raise ValueError("respuesta NTP inválida")
                if respuesta[24:32] != peticion[40:48]:
                    raise ValueError("respuesta de otra consulta")
                t2, t3 = leer_ntp(respuesta[32:40]), leer_ntp(respuesta[40:48])
                datos.append({"i": i, "t1": t1, "t2": t2, "t3": t3, "t4": t4,
                              "offset_dc1_menos_sensor_ms": ((t2 - t1) + (t3 - t4)) * 500,
                              "retardo_red_ms": ((t4 - t1) - (t3 - t2)) * 1000})
            except (OSError, ValueError) as exc:
                datos.append({"i": i, "error": str(exc)})
            time.sleep(intervalo)
    validas = [x for x in datos if "error" not in x]
    return {"metodo": "NTP cuatro marcas t1..t4; sin ajuste de reloj", "origen": socket.gethostname(),
            "destino": host, "muestras": datos, "validas": len(validas),
            "mejor_retardo": min(validas, key=lambda x: x["retardo_red_ms"]) if validas else None}


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("host")
    p.add_argument("--muestras", type=int, default=30)
    p.add_argument("--espera", type=float, default=0.5)
    p.add_argument("--intervalo", type=float, default=1.1)
    a = p.parse_args()
    print(json.dumps(medir(a.host, a.muestras, a.espera, a.intervalo), indent=2))
