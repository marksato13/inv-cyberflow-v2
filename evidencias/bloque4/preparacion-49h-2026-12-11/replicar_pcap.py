#!/usr/bin/env python3
"""ENTRADA SINTÉTICA para el ensayo escalado: repite los PCAP de UNA hora real k veces desplazando el
tiempo de cada copia k·desfase segundos. No son datos de investigación ni se publican: solo sirven para
ver cómo crecen memoria, disco y duración de los módulos del cierre con más horas de captura.

  python3 replicar_pcap.py dir ORIGEN_PCAP DESTINO_PCAP --veces K [--desfase 3600]
  python3 replicar_pcap.py fichero ORIGEN.pcap DESTINO.pcap --veces K [--desfase 3600]

`dir`: un live-AAAAMMDDhhmmss.pcap[.gz] por fichero y copia, con el nombre desplazado igual.
`fichero`: un único PCAP con las K copias concatenadas en orden temporal (referencia del extremo).
Escribe manifiesto-replica.json con origen, K, desfase y SHA-256 de cada fichero escrito.
"""
import argparse
import datetime as dt
import gzip
import hashlib
import json
import struct
import sys
from pathlib import Path

MAGIAS = {b'\xd4\xc3\xb2\xa1': '<', b'\xa1\xb2\xc3\xd4': '>', b'\x4d\x3c\xb2\xa1': '<', b'\xa1\xb2\x3c\x4d': '>'}


def abrir(p):
    return gzip.open(p, 'rb') if str(p).endswith('.gz') else open(p, 'rb')


def registros(f):
    cab = f.read(24)
    if len(cab) < 24 or cab[:4] not in MAGIAS:
        raise ValueError('no es pcap clásico')
    e = MAGIAS[cab[:4]]
    yield cab
    while True:
        h = f.read(16)
        if not h:
            return
        if len(h) < 16:
            raise ValueError('registro truncado')
        ts, frac, incl, orig = struct.unpack(e + 'IIII', h)
        datos = f.read(incl)
        if len(datos) < incl:
            raise ValueError('datos truncados')
        yield (e, ts, frac, incl, orig, datos)


def escribir_desplazado(origen, salida, desfase, con_cabecera=True):
    with abrir(origen) as f:
        it = registros(f)
        cab = next(it)
        if con_cabecera:
            salida.write(cab)
        for e, ts, frac, incl, orig, datos in it:
            salida.write(struct.pack(e + 'IIII', ts + desfase, frac, incl, orig)); salida.write(datos)


def sha(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for b in iter(lambda: f.read(1 << 20), b''):
            h.update(b)
    return h.hexdigest()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('modo', choices=('dir', 'fichero', 'eve'))
    ap.add_argument('origen', type=Path); ap.add_argument('destino', type=Path)
    ap.add_argument('--veces', type=int, required=True); ap.add_argument('--desfase', type=int, default=3600)
    a = ap.parse_args()
    if a.veces < 1 or a.desfase < 1:
        ap.error('veces y desfase deben ser positivos')
    escritos = {}
    if a.modo == 'dir':
        fuentes = sorted([*a.origen.glob('live-*.pcap'), *a.origen.glob('live-*.pcap.gz')])
        plan = []
        nombres = set()
        if not fuentes:
            raise ValueError('sin PCAP de entrada')
        for p in fuentes:
            base = dt.datetime.strptime(p.name[5:19], '%Y%m%d%H%M%S')
            for k in range(a.veces):
                nombre = 'live-' + (base + dt.timedelta(seconds=k * a.desfase)).strftime('%Y%m%d%H%M%S') + p.name[19:]
                if nombre in nombres:
                    raise ValueError('colision_planificada:' + nombre)
                nombres.add(nombre)
                plan.append((p, k, nombre))
        a.destino.mkdir(parents=True)
        for p, k, nombre in plan:
            q = a.destino / nombre
            with (gzip.open(q, 'xb', compresslevel=1) if nombre.endswith('.gz') else open(q, 'xb')) as salida:
                escribir_desplazado(p, salida, k * a.desfase)
            escritos[nombre] = sha(q)
    elif a.modo == 'eve':
        # EVE de la hora repetida K veces con "timestamp" desplazado; nunca sale de Sensor1.
        a.destino.mkdir(parents=True)
        for p in sorted(a.origen.glob('eve-*.json')):
            for k in range(a.veces):
                q = a.destino / f'eve-{k}-{p.name[4:]}'
                with p.open(encoding='utf-8') as f, q.open('x', encoding='utf-8') as s:
                    for linea in f:
                        try:
                            ev = json.loads(linea)
                        except ValueError as exc:
                            raise ValueError('EVE invalida en ' + str(p)) from exc
                        if ev.get('timestamp'):
                            t = dt.datetime.strptime(ev['timestamp'], '%Y-%m-%dT%H:%M:%S.%f%z')
                            ev['timestamp'] = (t + dt.timedelta(seconds=k * a.desfase)).strftime('%Y-%m-%dT%H:%M:%S.%f%z')
                        s.write(json.dumps(ev) + '\n')
                escritos[q.name] = sha(q)
    else:
        with open(a.destino, 'xb') as s:
            for k in range(a.veces):
                escribir_desplazado(a.origen, s, k * a.desfase, con_cabecera=(k == 0))
        escritos[a.destino.name] = sha(a.destino)
    man = (a.destino if a.modo in ('dir', 'eve') else a.destino.parent) / ('manifiesto-replica.json' if a.modo in ('dir', 'eve')
                                                                   else a.destino.name + '.replica.json')
    man.write_text(json.dumps(dict(tipo='entrada_sintetica_repetida', origen=str(a.origen), veces=a.veces,
                                   desfase_s=a.desfase, ficheros=len(escritos), sha256=escritos), indent=1))
    print(json.dumps(dict(ficheros=len(escritos), manifiesto=str(man))))


if __name__ == '__main__':
    sys.exit(main())
