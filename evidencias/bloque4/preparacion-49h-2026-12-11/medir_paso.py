#!/usr/bin/env python3
"""Ejecuta UN paso del cierre y conserva su medición completa (Linux, Sensor1).

  python3 medir_paso.py --nombre extraer --dir W -- python3 .../extraer_v2.py ...

- Mismo límite que cerrar_v2.sh: `ulimit -v 4000000` = RLIMIT_AS de 4 000 000 KiB. Es un límite de
  MEMORIA VIRTUAL (VmSize/VmPeak), no de memoria residente: un paso con RSS bajo puede fallar si su
  espacio de direcciones pasa del límite. Por eso se registran las dos cosas por separado.
- nice 19 + ionice clase 3, como la medición anterior.
- Muestras cada 0,25 s en W/muestras-<nombre>.jsonl: VmRSS, VmHWM, VmSize, VmPeak (kB) del proceso,
  libre del sistema de ficheros de W y bytes de W.
- Resultado en W/pasos.jsonl (una línea): orden exacta, rc, inicio/fin, CPU, ru_maxrss, picos.
- stdout/stderr del paso en W/salida-<nombre>.txt. Nada se borra.
"""
import argparse
import json
import os
import resource
import shlex
import shutil
import subprocess
import sys
import threading
import time

LIMITE_AS_KIB = 4_000_000


def estado(pid):
    r = {}
    try:
        with open(f'/proc/{pid}/status') as f:
            for linea in f:
                k, _, v = linea.partition(':')
                if k in ('VmRSS', 'VmHWM', 'VmSize', 'VmPeak'):
                    r[k] = int(v.split()[0])
    except OSError:
        pass
    return r


def du(d):
    n = 0
    for raiz, _, fs in os.walk(d):
        for f in fs:
            try:
                n += os.lstat(os.path.join(raiz, f)).st_size
            except OSError:
                pass
    return n


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--nombre', required=True)
    ap.add_argument('--dir', required=True)
    ap.add_argument('--trabajo', help='carpeta cuyo tamaño se muestrea (por omisión --dir)')
    ap.add_argument('--periodo', type=float, default=0.25)
    ap.add_argument('--du-cada', type=int, default=8, help='muestrear du cada N muestras')
    ap.add_argument('orden', nargs=argparse.REMAINDER)
    a = ap.parse_args()
    orden = a.orden[1:] if a.orden[:1] == ['--'] else a.orden
    W = a.dir; trabajo = a.trabajo or W

    def limitar():
        resource.setrlimit(resource.RLIMIT_AS, (LIMITE_AS_KIB * 1024, LIMITE_AS_KIB * 1024))
        os.nice(19)

    real = ['ionice', '-c3'] + orden if shutil.which('ionice') else orden
    salida = open(os.path.join(W, f'salida-{a.nombre}.txt'), 'xb')
    muestras = open(os.path.join(W, f'muestras-{a.nombre}.jsonl'), 'x')
    ru0 = resource.getrusage(resource.RUSAGE_CHILDREN)
    t0 = time.time()
    p = subprocess.Popen(real, stdout=salida, stderr=subprocess.STDOUT, preexec_fn=limitar)
    picos = dict(VmRSS=0, VmHWM=0, VmSize=0, VmPeak=0)
    libre_min = None; du_max = 0; n = 0; ultimo_du = du(trabajo)
    fin = threading.Event()

    def muestrear():
        nonlocal libre_min, du_max, n, ultimo_du
        while not fin.is_set():
            e = estado(p.pid)
            for k, v in e.items():
                picos[k] = max(picos[k], v)
            libre = shutil.disk_usage(W).free
            libre_min = libre if libre_min is None else min(libre_min, libre)
            if n % a.du_cada == 0:
                ultimo_du = du(trabajo)
                du_max = max(du_max, ultimo_du)
            muestras.write(json.dumps(dict(t=round(time.time(), 3), libre=libre, du_trabajo=ultimo_du, **e)) + '\n')
            n += 1
            fin.wait(a.periodo)

    hilo = threading.Thread(target=muestrear, daemon=True); hilo.start()
    rc = p.wait(); t1 = time.time()
    fin.set(); hilo.join(); muestras.close(); salida.close()
    ru = resource.getrusage(resource.RUSAGE_CHILDREN)
    r = dict(paso=a.nombre, orden=' '.join(shlex.quote(x) for x in real), limite_as_kib=LIMITE_AS_KIB,
             nice=19, rc=rc, inicio=round(t0, 3), fin=round(t1, 3), duracion_s=round(t1 - t0, 1),
             cpu_user_s=round(ru.ru_utime - ru0.ru_utime, 1), cpu_sys_s=round(ru.ru_stime - ru0.ru_stime, 1),
             ru_maxrss_kb=ru.ru_maxrss, pico_vmrss_kb=picos['VmRSS'], pico_vmhwm_kb=picos['VmHWM'],
             pico_vmsize_kb=picos['VmSize'], pico_vmpeak_kb=picos['VmPeak'],
             margen_virtual_kib=LIMITE_AS_KIB - picos['VmPeak'] if picos['VmPeak'] else None,
             libre_min=libre_min, du_trabajo_max=du_max, du_trabajo_final=du(trabajo), muestras=n)
    with open(os.path.join(W, 'pasos.jsonl'), 'a') as f:
        f.write(json.dumps(r) + '\n')
    print(json.dumps(r))
    return rc


if __name__ == '__main__':
    sys.exit(main())
