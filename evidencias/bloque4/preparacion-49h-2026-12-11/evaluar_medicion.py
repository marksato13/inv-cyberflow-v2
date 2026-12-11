"""Puerta del ensayo offline R2, sin extrapolar aprobacion a 49 h."""
import argparse
import json
from pathlib import Path


def evaluar(r):
    motivos = []
    if r.get('final', {}).get('rc') != 0:
        motivos.append('proceso_sin_cierre_cero')
    if not r.get('terminado'):
        motivos.append('sin_TERMINADO')
    esperados = {'A': 10, 'B-x1': 4, 'B-x2': 4, 'B-x4': 4, 'B-x8': 3}
    for nombre, n in esperados.items():
        f = r.get('fases', {}).get(nombre, {})
        pasos = f.get('pasos', [])
        if len(pasos) != n or len({x['paso'] for x in pasos}) != n:
            motivos.append(nombre + ':pasos_incompletos_o_duplicados')
        for p in pasos:
            if p['rc'] != 0:
                motivos.append(nombre + ':' + p['paso'] + ':rc_no_cero')
            muestra = f.get('muestras', {}).get(p['paso'], {})
            if not muestra.get('n_coincide') or not muestra.get('n'):
                motivos.append(nombre + ':' + p['paso'] + ':muestras_incompletas')
        if nombre != 'A':
            replicas = f.get('replicas', {})
            if len(replicas) != 3:
                motivos.append(nombre + ':faltan_manifiestos_replica')
            for archivo, m in replicas.items():
                if m.get('fallos_hash') or m.get('veces') != int(nombre[3:]) or m.get('desfase_s') != 7200:
                    motivos.append(nombre + ':' + archivo + ':replica_no_verificada')
                if not m.get('ficheros'):
                    motivos.append(nombre + ':' + archivo + ':replica_vacia')
    for nombre in ('copia', 'original'):
        if r.get('copias_y_originales', {}).get(nombre, {}).get('rc') != 0:
            motivos.append(nombre + ':hashes_no_verificados')
    return dict(estado='conforme_ensayo_offline' if not motivos else 'no_aprobada',
                motivos=motivos, autoriza_49h=False, autoriza_hora_integrada=False,
                limite='No certifica toda la cadena ni diversidad real de una campaña de 49 h.')


if __name__ == '__main__':
    ap = argparse.ArgumentParser(); ap.add_argument('resumen', type=Path)
    a = ap.parse_args(); r = evaluar(json.loads(a.resumen.read_text(encoding='utf-8')))
    print(json.dumps(r, indent=2))
    raise SystemExit(0 if not r['motivos'] else 3)
