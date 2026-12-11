"""Plan offline de replicas: mide los extremos reales antes de fijar el desfase.

No captura, no genera trafico ni modifica las entradas. Los nombres y las marcas
de ambas referencias y EVE participan en el mismo intervalo sintetico.
"""
import argparse
import datetime as dt
import json
import math
from pathlib import Path
import replicar_pcap as replica


def planificar(capturas, extremo):
    archivos = []
    marcas = []
    total_paquetes = 0
    fuentes = sorted((capturas / 'pcap').glob('live-*.pcap*')) + [extremo]
    if len(fuentes) < 2:
        raise ValueError('faltan PCAP de sensor')
    for p in fuentes:
        n = 0; minimo = None; maximo = None
        with replica.abrir(p) as f:
            it = replica.registros(f); next(it)
            for _, ts, _, _, _, _ in it:
                minimo = ts if minimo is None else min(minimo, ts)
                maximo = ts if maximo is None else max(maximo, ts)
                n += 1
        if n == 0:
            raise ValueError('PCAP sin paquetes: ' + str(p))
        marcas.extend((minimo, maximo)); total_paquetes += n
        if p.name.startswith('live-'):
            marcas.append(dt.datetime.strptime(p.name[5:19], '%Y%m%d%H%M%S').replace(tzinfo=dt.timezone.utc).timestamp())
        archivos.append(dict(nombre=p.name, bytes=p.stat().st_size, sha256=replica.sha(p),
                             paquetes=n, primero_s=minimo, ultimo_s=maximo))
    eves = sorted((capturas / 'eve').glob('eve-*.json'))
    if not eves:
        raise ValueError('sin EVE')
    for p in eves:
        n = 0
        with p.open(encoding='utf-8') as f:
            for linea in f:
                e = json.loads(linea)
                ts = dt.datetime.fromisoformat(e['timestamp'])
                if ts.tzinfo is None:
                    raise ValueError('EVE sin zona horaria')
                marcas.append(ts.timestamp()); n += 1
        archivos.append(dict(nombre=p.name, bytes=p.stat().st_size, sha256=replica.sha(p), eventos=n))
    minimo, maximo = min(marcas), max(marcas)
    desfase = max(3600, math.ceil((maximo - minimo + 1) / 3600) * 3600)
    return dict(tipo='plan_entrada_sintetica_repetida', minimo_s=minimo, maximo_s=maximo,
                desfase_s=desfase, escalas=[1, 2, 4, 8], paquetes_base=total_paquetes,
                archivos=archivos, regla='desfase entero de horas estrictamente mayor al intervalo de entradas')


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('capturas', type=Path); ap.add_argument('extremo', type=Path)
    a = ap.parse_args()
    print(json.dumps(planificar(a.capturas, a.extremo), indent=2))
