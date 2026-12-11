"""Seleccion explicita de evidencia de recursos; nunca exporta PCAP/EVE/transacciones.

Ejecutar en Sensor1 solo cuando exista fin.json. Emite un ZIP en base64 con
metadatos, comandos, muestras numericas y hashes. No retira ningun original.
"""
import base64
import gzip
import hashlib
import io
import json
from pathlib import Path
import subprocess
import zipfile


BASE = Path('/home/m4rk/medir-cierre-v2-20261211-r2')
CONTROL = Path('/home/m4rk/retoma-preparacion-20261210-r2')


def recoger():
    if not (CONTROL / 'fin.json').exists():
        return {'estado': 'en_curso'}
    final = json.loads((CONTROL / 'fin.json').read_text())
    entradas = {}
    def conservar(nombre, raw):
        entradas[nombre] = raw
    conservar('fin.json', (CONTROL / 'fin.json').read_bytes())
    conservar('plan.json', (CONTROL / 'plan.json').read_bytes())
    for nombre in ['estado-final.json', 'plan-escala.json', 'herramientas.sha256',
                   'df-inicio.txt', 'df-fin.txt', 'free-inicio.txt', 'free-fin.txt',
                   'capturas-copia.sha256']:
        p = BASE / nombre
        if p.exists(): conservar(nombre, p.read_bytes())
    resumen = {'final': final, 'terminado': (BASE / 'TERMINADO').exists(), 'fases': {},
               'limites': ['No se exportan salidas que puedan contener paquetes o transacciones.',
                           'Los hashes de entradas privadas solo se cotejan en laboratorio.']}
    esperados = {'A': 10, 'B-x1': 4, 'B-x2': 4, 'B-x4': 4, 'B-x8': 3}
    claves_muestra = {'t', 'libre', 'du_trabajo', 'VmRSS', 'VmHWM', 'VmSize', 'VmPeak'}
    for fase, cantidad in esperados.items():
        d = BASE / fase
        info = {'pasos_esperados': cantidad, 'pasos': [], 'muestras': {}, 'replicas': {}}
        resumen['fases'][fase] = info
        p = d / 'pasos.jsonl'
        if p.exists():
            raw = p.read_bytes(); conservar(fase + '/pasos.jsonl', raw)
            info['pasos'] = [json.loads(x) for x in raw.splitlines() if x.strip()]
        for paso in info['pasos']:
            nombre = 'muestras-' + paso['paso'] + '.jsonl'
            p = d / nombre
            if not p.exists():
                info['muestras'][paso['paso']] = {'ausentes': True}; continue
            raw = p.read_bytes(); rows = [json.loads(x) for x in raw.splitlines() if x.strip()]
            assert all(set(x) <= claves_muestra and all(type(v) in (int, float) for v in x.values()) for x in rows)
            conservar(fase + '/' + nombre + '.gz', gzip.compress(raw, mtime=0))
            info['muestras'][paso['paso']] = {
                'n': len(rows), 'n_coincide': len(rows) == paso['muestras'],
                'sha256_original': hashlib.sha256(raw).hexdigest(),
                'maximos_recalculados': {k: max((x.get(k, 0) for x in rows), default=0)
                                         for k in ('VmRSS', 'VmHWM', 'VmSize', 'VmPeak', 'du_trabajo')},
                'libre_min_recalculado': min((x['libre'] for x in rows), default=None)}
        for nombre in ['entradas.du', 'salidas.du', 'entradas.sha256', 'salidas.sha256', 'original.sha256']:
            p = d / nombre
            if p.exists(): conservar(fase + '/' + nombre, p.read_bytes())
        for nombre in ['cap/pcap/manifiesto-replica.json', 'cap/eve/manifiesto-replica.json', 'extremo.pcap.replica.json']:
            p = d / nombre
            if p.exists():
                raw = p.read_bytes(); conservar(fase + '/' + nombre, raw)
                man = json.loads(raw)
                fallos = []
                for archivo, esperado in man['sha256'].items():
                    q = p.parent / archivo
                    h = hashlib.sha256()
                    with q.open('rb') as f:
                        for bloque in iter(lambda: f.read(1 << 20), b''): h.update(bloque)
                    if h.hexdigest() != esperado: fallos.append(archivo)
                info['replicas'][nombre] = {'ficheros': man['ficheros'], 'veces': man['veces'],
                                           'desfase_s': man['desfase_s'], 'fallos_hash': fallos}
    resumen['copias_y_originales'] = {}
    for nombre, d in [('copia', BASE / 'entrada-capturas'),
                      ('original', Path('/home/m4rk/cyberflow-v2/capturas/V2-HORA-INT-20261207T232800Z'))]:
        p = subprocess.run(['sha256sum', '-c', str(BASE / 'capturas-copia.sha256')], cwd=d, capture_output=True)
        resumen['copias_y_originales'][nombre] = {'rc': p.returncode,
            'lineas': len(p.stdout.splitlines()), 'stdout_sha256': hashlib.sha256(p.stdout).hexdigest(),
            'stderr_sha256': hashlib.sha256(p.stderr).hexdigest()}
    conservar('resumen.json', (json.dumps(resumen, indent=2) + '\n').encode())
    hashes = ''.join(hashlib.sha256(raw).hexdigest() + '  ' + n + '\n' for n, raw in sorted(entradas.items()))
    conservar('SHA256SUMS', hashes.encode())
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, 'w', compression=zipfile.ZIP_DEFLATED) as z:
        for n, raw in sorted(entradas.items()): z.writestr(n, raw)
    data = buf.getvalue()
    return {'estado': 'recogido', 'bytes': len(data), 'sha256': hashlib.sha256(data).hexdigest(),
            'zip_base64': base64.b64encode(data).decode()}


if __name__ == '__main__':
    print(json.dumps(recoger()))
