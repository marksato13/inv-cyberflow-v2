"""Revisión de la tasa de crecimiento de multilayer-v3.csv (V1) por hora, desde su propio contenido.

Lee el CSV en streaming (solo lectura) y suma bytes y filas por hora de window_end_utc. No publica filas:
solo agregados por hora. Corre en Sensor1 con nice/ionice:
  python3 tasa_csv.py ~/cyberflow/artifacts/linea-base/multilayer-v3.csv salida.json
"""
import json
import sys
import time
from collections import defaultdict

ruta, salida = sys.argv[1], sys.argv[2]
t0 = time.time()
por_hora = defaultdict(lambda: [0, 0])
malas = 0
with open(ruta, 'rb') as f:
    cab = f.readline().decode().rstrip('\n').split(',')
    i = cab.index('window_end_utc')
    for linea in f:
        campos = linea.split(b',', i + 1)
        try:
            h = campos[i][:13].decode()           # 2026-12-10T19
            if len(h) != 13 or h[10] != 'T':
                raise ValueError
        except (IndexError, ValueError, UnicodeDecodeError):
            malas += 1
            continue
        x = por_hora[h]; x[0] += len(linea); x[1] += 1
horas = sorted(por_hora)


def resumen(claves):
    mb = sorted(por_hora[k][0] / 1e6 for k in claves)
    if not mb:
        return None
    p = lambda q: mb[min(len(mb) - 1, int(q * len(mb)))]
    return dict(horas=len(mb), media_mb_h=round(sum(mb) / len(mb), 3), mediana_mb_h=round(p(.5), 3),
                p95_mb_h=round(p(.95), 3), max_mb_h=round(mb[-1], 3),
                filas_h_media=round(sum(por_hora[k][1] for k in claves) / len(claves), 1))


ultima = horas[-1]
ref = time.mktime(time.strptime(ultima, '%Y-%m-%dT%H'))
dentro = lambda dias: [h for h in horas if ref - time.mktime(time.strptime(h, '%Y-%m-%dT%H')) < dias * 86400]
r = dict(fichero=ruta, primera_hora=horas[0], ultima_hora=ultima, filas_malas=malas,
         bytes_cabecera_y_filas=sum(v[0] for v in por_hora.values()),
         todo=resumen(horas), ultimos_7_dias=resumen(dentro(7)), ultimos_30_dias=resumen(dentro(30)),
         hora_integrada_20261207=resumen([h for h in horas if '2026-12-07T23' <= h <= '2026-12-08T00']),
         por_dia={d: round(sum(por_hora[h][0] for h in horas if h.startswith(d)) / 1e6, 3)
                  for d in sorted({h[:10] for h in horas})},
         por_hora_ultimos_7_dias={h: por_hora[h] for h in dentro(7)},
         segundos=round(time.time() - t0, 1))
json.dump(r, open(salida, 'w'), indent=1)
print(json.dumps({k: r[k] for k in ('primera_hora', 'ultima_hora', 'filas_malas', 'todo', 'ultimos_7_dias',
                                    'ultimos_30_dias', 'hora_integrada_20261207', 'segundos')}))
