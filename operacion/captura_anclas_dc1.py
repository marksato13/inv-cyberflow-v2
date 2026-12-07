"""Referencia DC1 de las anclas de la hora: tcpdump acotado en ens224, solo 10.10.20.20<->DC1:53.

Corre en DC1 (sudo -n permitido para tcpdump/kill). Plazo propio: termina sola en --hasta
aunque se pierda el SSH. SIGTERM/SIGHUP = parada anticipada (manifiesto parcial).
"""
import argparse
import json
import os
import signal
import subprocess
import time
from pathlib import Path

from integridad_captura import cerrar_manifiesto

FILTRO = 'udp port 53 and host 10.10.20.20 and host 10.10.10.20'


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--dir', type=Path, required=True); p.add_argument('--hasta', type=float, required=True)
    p.add_argument('--iface', default='ens224')
    a = p.parse_args()
    base = a.dir; base.mkdir(parents=True, exist_ok=False)
    pcap, log = base / 'anclas-dc1.pcap', base / 'anclas-dc1.tcpdump.log'
    abortado = [False]; proc = None; rc = None; error = None; terminado = False; inicio = time.time()

    def abortar(sig, frame):
        abortado[0] = True
    for sig in (signal.SIGTERM, signal.SIGHUP):
        signal.signal(sig, abortar)
    try:
        dur = a.hasta - time.time()
        if dur <= 0:
            raise RuntimeError('plazo_vencido_antes_de_capturar')
        with log.open('x') as f:
            proc = subprocess.Popen(['sudo', '-n', 'timeout', '--signal=INT', '--kill-after=2', '%.3f' % dur,
                                     'tcpdump', '--immediate-mode', '-i', a.iface, '-n', '-s', '0', '-U',
                                     '-w', str(pcap), FILTRO], stdout=f, stderr=f)
            (base / 'pid.json').write_text(json.dumps(dict(pid=os.getpid(), hijo=proc.pid)))
            while proc.poll() is None and not abortado[0]:
                time.sleep(.2)
            if proc.poll() is None:
                subprocess.run(['sudo', '-n', '/bin/kill', '-INT', str(proc.pid)], capture_output=True, timeout=3)
                # timeout(1) reenvia INT a tcpdump; esperar su cierre ordenado
            rc = proc.wait(timeout=10); terminado = True
    except Exception as exc:  # noqa: BLE001 - se conserva en el manifiesto
        error = type(exc).__name__ + ':' + str(exc)
    finally:
        m = cerrar_manifiesto(pcap, log, inicio, time.time(), rc, abortado[0], terminado, error)
        with (base / 'anclas-dc1-manifiesto.json').open('x') as f:
            json.dump(m, f); f.flush(); os.fsync(f.fileno())
    print(json.dumps(m), flush=True)
    return 0 if m['ok'] else 3


if __name__ == '__main__':
    raise SystemExit(main())
