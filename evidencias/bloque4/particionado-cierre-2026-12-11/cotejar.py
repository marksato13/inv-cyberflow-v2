"""Verifica los diez pasos, la identidad de sus resultados y los máximos observados."""
import argparse
import json
from pathlib import Path


def cotejar(a, b):
    registro = {}
    for nombre, d in [('memoria', a), ('particionado', b)]:
        fin = json.loads((d / 'fin.json').read_bytes())
        pasos = [json.loads(x) for x in (d / 'pasos.jsonl').read_bytes().splitlines()]
        assert len(pasos) == 10 and all(paso['rc'] == 0 for paso in pasos)
        máximos = {}
        for paso in pasos:
            datos = paso['muestras']
            assert datos
            métricas = set().union(*(r.keys() for r in datos)) - {'s'}
            if fin['plataforma'] == 'linux':
                assert {'VmSize_KiB', 'VmRSS_KiB'} <= métricas
            máximos[paso['paso']] = dict(duracion_s=paso['duracion_s'],
                **{k: max(x[k] for x in datos if k in x) for k in sorted(métricas)})
        registro[nombre] = dict(fin=fin, pasos=máximos)
    base, parte = [v['fin'] for v in registro.values()]
    assert parte['particionado'] and not base['particionado']
    assert parte['conexiones'] == base['conexiones'] and parte['hashes'] == base['hashes']
    return dict(iguales=True, modos=registro)


if __name__ == '__main__':
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('memoria', type=Path)
    ap.add_argument('particionado', type=Path)
    a = ap.parse_args()
    print(json.dumps(cotejar(a.memoria, a.particionado), indent=2))
