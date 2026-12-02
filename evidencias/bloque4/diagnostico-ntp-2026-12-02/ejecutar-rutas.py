#!/usr/bin/env python3
"""Ejecuta una única serie acotada por ruta, sin tráfico V2 ni reintentos."""
import json
import subprocess
import sys
import time
from pathlib import Path

base = Path(sys.argv[1])
base.mkdir(mode=0o700, parents=True, exist_ok=False)
base.chmod(0o700)
casos = [
    ("sensor-vip60", "sensor1", "/home/m4rk/cyberflow-v2/codigo/operacion/sondar_ntp_kernel.py", "10.10.60.1", "ens34"),
    ("sensor-vip10", "sensor1", "/home/m4rk/cyberflow-v2/codigo/operacion/sondar_ntp_kernel.py", "10.10.10.1", "ens34"),
    ("dc1-vip10", "dcadmin@10.10.10.20", "/home/dcadmin/cyberflow-v2/codigo/operacion/sondar_ntp_kernel.py", "10.10.10.1", "ens224"),
]


def consulta(nombre, host, orden, limite):
    inicio = time.time()
    try:
        r = subprocess.run(["ssh", "-n", "-o", "BatchMode=yes", "-o", "ConnectTimeout=8", host, *orden],
                           capture_output=True, timeout=limite)
        rc, out, err = r.returncode, r.stdout, r.stderr
    except subprocess.TimeoutExpired as exc:
        rc, out, err = 124, exc.stdout or b"", exc.stderr or b""
    (base / f"{nombre}.stdout").write_bytes(out)
    (base / f"{nombre}.stderr").write_bytes(err)
    return {"nombre": nombre, "inicio_bastion_epoch": inicio,
            "fin_bastion_epoch": time.time(), "rc": rc,
            "stdout": f"{nombre}.stdout", "stderr": f"{nombre}.stderr"}


filas = []
for nombre, host, sonda, destino, nic in casos:
    filas.append(consulta(nombre + "-antes", host,
                          ["ip", "route", "get", destino], 15))
    filas.append(consulta(nombre, host,
                          ["python3", sonda, destino, "--muestras", "8", "--intervalo", "4"], 45))
    filas.append(consulta(nombre + "-despues", host,
                          ["ip", "-s", "link", "show", "dev", nic], 15))
    if filas[-2]["rc"]:
        break
if all(x["rc"] == 0 for x in filas if x["nombre"] in {c[0] for c in casos}):
    for nombre, host, sonda, destino, _ in (casos[1], casos[2]):
        filas.append(consulta(nombre + "-txsoftware", host,
                              ["python3", "/tmp/cf-sondar-tx-software.py", sonda, destino], 15))
(base / "control.json").write_text(json.dumps({"tipo": "diagnostico acotado",
                                                 "casos": filas, "sin_reintentos": True}, indent=2) + "\n")
print(json.dumps({"directorio": str(base), "casos": [(x["nombre"], x["rc"]) for x in filas]}))
