#!/usr/bin/env python3
"""Sonda NTP diagnóstica con marca RX del kernel y TX de usuario."""
import argparse
import json
import socket
import struct
import time

NTP_EPOCH = 2208988800
SO_TIMESTAMPNS = 35


def sello(ns):
    s, n = divmod(ns, 1_000_000_000)
    return struct.pack("!II", s + NTP_EPOCH, (n << 32) // 1_000_000_000)


def leer(raw):
    s, f = struct.unpack("!II", raw)
    return s-NTP_EPOCH+f/2**32


def medir(host, n, intervalo, espera):
    ip = socket.gethostbyname(host)
    out = []
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
        s.setsockopt(socket.SOL_SOCKET, SO_TIMESTAMPNS, 1)
        s.settimeout(espera)
        for i in range(n):
            p = bytearray(48)
            p[0] = 0x23
            t1_ns, m1 = time.time_ns(), time.monotonic_ns()
            p[40:48] = sello(t1_ns)
            try:
                s.sendto(p, (ip, 123))
                respuesta, anc, _, origen = s.recvmsg(512, 512)
                t4_usuario_ns, m4 = time.time_ns(), time.monotonic_ns()
                marcas = [struct.unpack("@ll", data[:16]) for level, tipo, data in anc
                          if level == socket.SOL_SOCKET and tipo == SO_TIMESTAMPNS and len(data) >= 16]
                if not marcas:
                    raise ValueError("sin marca RX kernel")
                t4_ns = marcas[0][0]*1_000_000_000+marcas[0][1]
                if abs((t4_usuario_ns-t1_ns)-(m4-m1)) > 50_000:
                    raise ValueError("salto de reloj local")
                if not t1_ns <= t4_ns <= t4_usuario_ns:
                    raise ValueError("orden local inválido")
                if origen[0] != ip or len(respuesta) < 48 or respuesta[0] & 7 != 4:
                    raise ValueError("respuesta NTP inválida")
                if respuesta[0] >> 6 == 3 or not 1 <= respuesta[1] <= 15:
                    raise ValueError("leap/stratum inválido")
                if respuesta[24:32] != p[40:48]:
                    raise ValueError("originate no coincide")
                if respuesta[32:40] == bytes(8) or respuesta[40:48] == bytes(8):
                    raise ValueError("receive/transmit ausente")
                t2, t3 = leer(respuesta[32:40]), leer(respuesta[40:48])
                t1, t4 = t1_ns/1e9, t4_ns/1e9
                if t3<t2 or t3-t2>.1:
                    raise ValueError("procesamiento NTP inválido")
                rtt=(t4-t1)-(t3-t2)
                if rtt<0 or rtt>espera:
                    raise ValueError("retardo inválido")
                inferior,superior=(t3-t4)*1000,(t2-t1)*1000
                out.append({"i":i,"t1_usuario":t1,"t2":t2,"t3":t3,
                            "t4_kernel":t4,"t4_usuario":t4_usuario_ns/1e9,
                            "mitad_local_epoch":(t1+t4)/2,
                            "intervalo_offset_ms":[inferior,superior],
                            "offset_servidor_menos_cliente_ms":(inferior+superior)/2,
                            "retardo_red_ms":rtt*1000,"incertidumbre_red_ms":rtt*500,
                            "stratum":respuesta[1]})
            except (OSError,ValueError) as exc:
                out.append({"i":i,"error":str(exc)})
            if i+1<n:
                time.sleep(intervalo)
    validas=[x for x in out if "error" not in x]
    return {"origen":socket.gethostname(),"referencia":ip,
            "metodo":"NTP TX usuario, RX SO_TIMESTAMPNS kernel; sin ajuste",
            "muestras":out,"validas":len(validas),
            "mejor_retardo":min(validas,key=lambda x:x["retardo_red_ms"]) if validas else None}


if __name__ == "__main__":
    p=argparse.ArgumentParser()
    p.add_argument("host")
    p.add_argument("--muestras",type=int,default=8)
    p.add_argument("--intervalo",type=float,default=1.1)
    p.add_argument("--espera",type=float,default=.8)
    a=p.parse_args()
    print(json.dumps(medir(a.host,a.muestras,a.intervalo,a.espera),indent=2))
