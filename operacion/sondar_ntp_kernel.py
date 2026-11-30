#!/usr/bin/env python3
"""Sonda NTP diagnóstica con marcas TX_SCHED/RX del kernel Linux."""
import argparse
import json
import socket
import struct
import time

NTP_EPOCH = 2208988800
SO_TIMESTAMPING = 37
TX_SCHED = 1 << 8
RX_SOFTWARE = 1 << 3
SOFTWARE = 1 << 4


def ntp_sello(ns):
    s, n = divmod(ns, 1_000_000_000)
    return struct.pack("!II", s + NTP_EPOCH, (n << 32) // 1_000_000_000)


def ntp_leer(raw):
    s, f = struct.unpack("!II", raw)
    return s - NTP_EPOCH + f / 2**32


def kernel_sello(anc):
    for level, tipo, data in anc:
        if level == socket.SOL_SOCKET and tipo == SO_TIMESTAMPING and len(data) >= 48:
            ts = struct.unpack("@llllll", data[:48])
            if ts[0]:
                return ts[0] * 1_000_000_000 + ts[1]
    return None


def una(s, ip, i):
    p = bytearray(48)
    p[0] = 0x23
    antes_ns, antes_mono = time.time_ns(), time.clock_gettime_ns(time.CLOCK_MONOTONIC_RAW)
    p[40:48] = ntp_sello(antes_ns)
    s.sendto(p, (ip, 123))
    respuesta, anc_rx, _, origen = s.recvmsg(512, 512)
    despues_ns, despues_mono = time.time_ns(), time.clock_gettime_ns(time.CLOCK_MONOTONIC_RAW)
    tx = None
    s.setblocking(False)
    try:
        for _ in range(50):
            try:
                _, anc_tx, _, _ = s.recvmsg(512, 512, socket.MSG_ERRQUEUE | socket.MSG_DONTWAIT)
                tx = kernel_sello(anc_tx)
                if tx is not None:
                    break
            except BlockingIOError:
                time.sleep(0.001)
    finally:
        s.settimeout(.8)
    rx = kernel_sello(anc_rx)
    if tx is None or rx is None:
        raise ValueError("marca TX=%s RX=%s software ausente" %
                         (tx is None, rx is None))
    if abs((despues_ns-antes_ns)-(despues_mono-antes_mono)) > 50_000:
        raise ValueError("salto de reloj durante consulta")
    if not (antes_ns <= tx <= rx <= despues_ns):
        raise ValueError("orden de marcas local inválido")
    if origen[0] != ip or len(respuesta) < 48 or respuesta[0] & 7 != 4:
        raise ValueError("respuesta NTP inválida")
    if respuesta[1] == 0:
        raise ValueError("KoD NTP %s" % respuesta[12:16].decode("ascii", "replace"))
    if respuesta[0] >> 6 == 3 or not 1 <= respuesta[1] <= 15:
        raise ValueError("leap/stratum NTP inválido")
    if respuesta[24:32] != p[40:48]:
        raise ValueError("originate no coincide")
    if respuesta[32:40] == bytes(8) or respuesta[40:48] == bytes(8):
        raise ValueError("receive/transmit ausente")
    t2, t3 = ntp_leer(respuesta[32:40]), ntp_leer(respuesta[40:48])
    t1, t4 = tx / 1e9, rx / 1e9
    if t3 < t2 or t3-t2 > .1:
        raise ValueError("procesamiento NTP inválido")
    rtt = (t4-t1)-(t3-t2)
    if rtt < 0 or rtt > .8:
        raise ValueError("retardo NTP inválido")
    lower, upper = (t3-t4)*1000, (t2-t1)*1000
    return {"i": i, "t1_kernel": t1, "t2": t2, "t3": t3, "t4_kernel": t4,
            "t1_usuario": antes_ns/1e9, "t4_usuario": despues_ns/1e9,
            "t1_usuario_ns": antes_ns, "t1_raw_ns": antes_mono,
            "t4_usuario_ns": despues_ns, "t4_raw_ns": despues_mono,
            "mitad_local_epoch": (t1+t4)/2,
            "intervalo_offset_ms": [lower, upper],
            "offset_servidor_menos_cliente_ms": (lower+upper)/2,
            "retardo_red_ms": rtt*1000, "incertidumbre_red_ms": rtt*500,
            "stratum": respuesta[1], "leap": respuesta[0] >> 6,
            "refid_hex": respuesta[12:16].hex()}


def medir(host, n, intervalo, espera, inicio_epoch=None):
    ip = socket.gethostbyname(host)
    muestras = []
    if inicio_epoch is not None:
        demora = inicio_epoch-time.time()
        if demora > 0:
            time.sleep(demora)
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
        s.settimeout(espera)
        s.setsockopt(socket.SOL_SOCKET, SO_TIMESTAMPING,
                     TX_SCHED | RX_SOFTWARE | SOFTWARE)
        for i in range(n):
            try:
                muestras.append(una(s, ip, i))
            except (OSError, ValueError) as exc:
                muestras.append({"i": i, "error": str(exc)})
            if i+1 < n:
                time.sleep(intervalo)
    validas = [x for x in muestras if "error" not in x]
    return {"origen": socket.gethostname(), "referencia": ip,
            "metodo": "NTP t1 TX_SCHED y t4 RX_SOFTWARE, SO_TIMESTAMPING; sin ajuste",
            "muestras": muestras, "validas": len(validas),
            "mejor_retardo": min(validas, key=lambda x: x["retardo_red_ms"]) if validas else None}


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("host")
    p.add_argument("--muestras", type=int, default=8)
    p.add_argument("--intervalo", type=float, default=1.1)
    p.add_argument("--espera", type=float, default=.8)
    p.add_argument("--inicio-epoch", type=float)
    a = p.parse_args()
    print(json.dumps(medir(a.host, a.muestras, a.intervalo, a.espera,
                          a.inicio_epoch), indent=2))
