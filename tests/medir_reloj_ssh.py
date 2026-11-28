#!/usr/bin/env python3
"""Compara dos relojes con sesiones SSH persistentes y cuatro marcas por muestra."""
import json
import socket
import statistics
import subprocess
import sys
import time

RESPONDEDOR = "import sys,time\nfor linea in sys.stdin:\n t2=time.time()\n t3=time.time()\n print(t2,t3,flush=True)\n"


def abrir(destino):
    orden = "python3 -u -c 'exec(bytes.fromhex(\"%s\"))'" % RESPONDEDOR.encode().hex()
    return subprocess.Popen(["ssh", "-T", "-o", "BatchMode=yes", "-o", "ConnectTimeout=6",
                             destino, orden], stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                            stderr=subprocess.PIPE, text=True, bufsize=1)


def medir(proceso, destino, numero):
    t1 = time.time()
    proceso.stdin.write("x\n")
    proceso.stdin.flush()
    linea = proceso.stdout.readline()
    t4 = time.time()
    if not linea:
        raise RuntimeError("sin respuesta SSH de %s: %s" % (destino, proceso.stderr.read()))
    t2, t3 = map(float, linea.split())
    return {"i": numero, "destino": destino, "t1": t1, "t2": t2, "t3": t3, "t4": t4,
            "remoto_menos_bastion_ms": ((t2-t1)+(t3-t4))*500,
            "rtt_menos_proceso_ms": ((t4-t1)-(t3-t2))*1000}


def main():
    destinos = [("sensor1", "sensor1"), ("dc1", "dcadmin@10.10.10.20")]
    procesos = {nombre: abrir(host) for nombre, host in destinos}
    muestras = {nombre: [] for nombre, _ in destinos}
    try:
        for i in range(60):
            for nombre, host in destinos:
                muestras[nombre].append(medir(procesos[nombre], host, i))
            time.sleep(0.05)
    finally:
        for proceso in procesos.values():
            proceso.stdin.close()
            proceso.wait(timeout=5)
    pares = [d["remoto_menos_bastion_ms"]-s["remoto_menos_bastion_ms"]
             for d, s in zip(muestras["dc1"], muestras["sensor1"])]
    salida = {"metodo": "SSH persistente, ping pong de cuatro marcas t1..t4; sin ajuste de reloj",
              "origen": socket.gethostname(), "muestras": muestras,
              "dc1_menos_sensor_ms_mediana": statistics.median(pares),
              "dc1_menos_sensor_ms_min": min(pares), "dc1_menos_sensor_ms_max": max(pares),
              "rtt_min_ms": {n: min(v["rtt_menos_proceso_ms"] for v in m)
                             for n, m in muestras.items()}}
    print(json.dumps(salida, indent=2))


if __name__ == "__main__":
    main()
