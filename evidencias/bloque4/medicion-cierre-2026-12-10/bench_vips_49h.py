"""Ensayo en el bastión: lectura íntegra frente a incremental de vigilante-vips.jsonl a tamaño de 49 h.

Construye en una carpeta NUEVA de /srv/cf-datos/tmp un fichero sintético con la forma real (una fila real
del 06-dic repetida con wall_ns cada 2 s y relleno para igualar los 21,5 MB/h medidos), mide en procesos
separados (tiempo y RSS máximo) y borra el fichero al terminar.
  python3 bench_vips_49h.py <fila_real.jsonl> <dir_operacion> <carpeta_nueva>
"""
import json
import os
import resource
import shutil
import subprocess
import sys
import time

fila_real, op, carpeta = sys.argv[1], sys.argv[2], sys.argv[3]
os.mkdir(carpeta)
base = json.loads(open(fila_real, encoding='utf-8').readline())
FILAS_H = round(21_479_575 / (len(json.dumps(base)) + 1))          # 21,5 MB/h medidos en la hora del 07-dic
PASO_NS = int(3600e9 / FILAS_H)
t0 = int(base['wall_ns'])


def generar(ruta, horas):
    with open(ruta, 'w', encoding='utf-8') as f:
        for i in range(int(horas * FILAS_H)):
            base['wall_ns'] = t0 + i * PASO_NS
            f.write(json.dumps(base) + '\n')


MEDIR = r'''
import json, resource, sys, time
sys.path.insert(0, sys.argv[1])
import hora_integrada as hi, validar_reloj_vips as vip
ruta, modo = sys.argv[2], sys.argv[3]
t = time.perf_counter()
if modo == 'integra':
    r = vip.validar(hi.lineas_completas(ruta), 0, 1)
    extra = {}
else:
    s = hi.SerieVips(ruta).actualizar(); r = s.resumen(0, 1)
    primera = time.perf_counter() - t
    with open(ruta, 'a') as f:
        f.write(json.dumps(s.ultima) + '\n')
    t1 = time.perf_counter(); s.actualizar(); s.resumen(0, 1); extra = dict(primera_pasada_s=round(primera, 2),
        llamada_incremental_ms=round((time.perf_counter() - t1) * 1000, 3))
print(json.dumps(dict(modo=modo, segundos=round(time.perf_counter() - t, 2),
                      rss_max_mb=round(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024, 1),
                      estado=r['estado'], **extra)))
'''
resultados = []
try:
    for horas, modos in ((1, ('integra', 'incremental')), (4, ('integra', 'incremental')),
                         (8, ('integra', 'incremental')), (49, ('incremental',))):
        ruta = os.path.join(carpeta, f'vips-{horas}h.jsonl')
        generar(ruta, horas)
        for modo in modos:
            p = subprocess.run([sys.executable, '-c', MEDIR, op, ruta, modo], capture_output=True, text=True, timeout=3600)
            x = json.loads(p.stdout) if p.returncode == 0 else dict(modo=modo, rc=p.returncode, error=p.stderr[-300:])
            x.update(horas=horas, bytes=os.path.getsize(ruta))
            resultados.append(x); print(json.dumps(x), flush=True)
        os.remove(ruta)
finally:
    shutil.rmtree(carpeta, ignore_errors=True)
json.dump(dict(filas_por_hora=FILAS_H, fila_bytes=len(json.dumps(base)) + 1, resultados=resultados,
               memoria_total_mb=os.sysconf('SC_PAGE_SIZE') * os.sysconf('SC_PHYS_PAGES') // 2**20),
          open(carpeta.rstrip('/') + '.json', 'w'), indent=1)
