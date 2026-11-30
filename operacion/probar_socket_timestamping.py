#!/usr/bin/env python3
"""Diagnóstico sin cambios de reloj de SO_TIMESTAMPING y NTP."""
import json
import socket
import struct
import sys
import time

ip = sys.argv[1]
out = []
for nombre, flags in (("ninguno", 0), ("tx", 2 | 16),
                       ("rx", 8 | 16), ("txrx", 2 | 8 | 16)):
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
        s.settimeout(0.8)
        if flags:
            s.setsockopt(socket.SOL_SOCKET, 37, flags)
        ns = time.time_ns()
        p = bytearray(48)
        p[0] = 0x23
        sec, frac = divmod(ns, 1_000_000_000)
        p[40:48] = struct.pack("!II", sec + 2208988800,
                               (frac << 32) // 1_000_000_000)
        try:
            s.sendto(p, (ip, 123))
            r, addr = s.recvfrom(512)
            out.append({"modo": nombre, "respuesta_b": len(r), "origen": addr[0],
                        "stratum": r[1], "originate": r[24:32] == p[40:48]})
        except OSError as exc:
            out.append({"modo": nombre, "error": str(exc)})
    time.sleep(2)
print(json.dumps(out, indent=2))
