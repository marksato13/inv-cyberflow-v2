#!/usr/bin/env python3
"""Sonda NTP de cuatro marcas para diagnóstico; nunca ajusta el reloj."""
import argparse
import json
import socket
import struct
import time

EPOCA_NTP = 2208988800


def sello(ns):
    segundos, fraccion_ns = divmod(ns, 1_000_000_000)
    return struct.pack("!II", segundos + EPOCA_NTP,
                       (fraccion_ns << 32) // 1_000_000_000)


def leer(datos):
    segundos, fraccion = struct.unpack("!II", datos)
    return (segundos - EPOCA_NTP) + fraccion / 2**32


def validar_respuesta(peticion, respuesta, origen, host):
    if origen[0] != host or len(respuesta) < 48:
        raise ValueError("origen o longitud inválidos")
    if respuesta[0] & 7 != 4 or respuesta[0] >> 6 == 3:
        raise ValueError("modo o leap inválido")
    if not 1 <= respuesta[1] <= 15:
        raise ValueError("stratum inválido o KoD")
    if respuesta[24:32] != peticion[40:48]:
        raise ValueError("originate no coincide")
    if respuesta[32:40] == bytes(8) or respuesta[40:48] == bytes(8):
        raise ValueError("receive/transmit ausente")
    t2, t3 = leer(respuesta[32:40]), leer(respuesta[40:48])
    if t3 < t2 or t3 - t2 > 0.1:
        raise ValueError("procesamiento NTP inválido")
    return t2, t3


def medir(host, n, espera, intervalo):
    ip = socket.gethostbyname(host)
    muestras = []
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
        s.settimeout(espera)
        for i in range(n):
            peticion = bytearray(48)
            peticion[0] = 0x23
            t1ns, m1ns = time.time_ns(), time.monotonic_ns()
            peticion[40:48] = sello(t1ns)
            try:
                s.sendto(peticion, (ip, 123))
                respuesta, origen = s.recvfrom(512)
                m4ns, t4ns = time.monotonic_ns(), time.time_ns()
                t2, t3 = validar_respuesta(peticion, respuesta, origen, ip)
                t1, t4 = t1ns / 1e9, t4ns / 1e9
                duracion = (m4ns - m1ns) / 1e9
                if abs((t4 - t1) - duracion) > 0.00005:
                    raise ValueError("reloj local cambió durante la sonda")
                retardo = (t4 - t1) - (t3 - t2)
                if retardo < 0 or retardo > espera:
                    raise ValueError("retardo NTP inválido")
                inferior = (t3 - t4) * 1000
                superior = (t2 - t1) * 1000
                muestras.append({"i": i, "t1": t1, "t2": t2, "t3": t3,
                                 "t4": t4, "mitad_local_epoch": (t1 + t4) / 2,
                                 "offset_servidor_menos_cliente_ms": (inferior + superior) / 2,
                                 "intervalo_offset_ms": [inferior, superior],
                                 "retardo_red_ms": retardo * 1000,
                                 "incertidumbre_red_ms": retardo * 500,
                                 "stratum": respuesta[1]})
            except (OSError, ValueError) as exc:
                muestras.append({"i": i, "error": str(exc)})
            if i + 1 < n:
                time.sleep(intervalo)
    validas = [m for m in muestras if "error" not in m]
    return {"origen": socket.gethostname(), "referencia": ip,
            "metodo": "NTP t1..t4; intervalo sin asumir simetría; sin ajuste",
            "muestras": muestras, "validas": len(validas),
            "mejor_retardo": min(validas, key=lambda m: m["retardo_red_ms"]) if validas else None}


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("host")
    p.add_argument("--muestras", type=int, default=10)
    p.add_argument("--espera", type=float, default=0.8)
    p.add_argument("--intervalo", type=float, default=1.1)
    a = p.parse_args()
    print(json.dumps(medir(a.host, a.muestras, a.espera, a.intervalo), indent=2))
