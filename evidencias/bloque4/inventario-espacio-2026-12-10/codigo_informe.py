"""Informe de los codigo-* de bastión y Sensor1: commit completo, disponibilidad en GitHub (API),
comparación con git archive, ficheros extra (no reconstruibles) y contenido de VERSION.
Uso: python codigo_informe.py REPO huellas_bastion.json huellas_sensor1.json salida.json"""
import hashlib, io, json, subprocess, sys, tarfile

repo, hb, hs, salida = sys.argv[1:5]
OWNER_REPO = 'marksato13/inv-cyberflow-v2'
res = {}
cache_git, cache_gh = {}, {}


def git_tree(c):
    if c not in cache_git:
        tar = subprocess.run(['git', '-C', repo, 'archive', '--format=tar', c], capture_output=True, check=True).stdout
        g = {}
        with tarfile.open(fileobj=io.BytesIO(tar)) as t:
            for m in t.getmembers():
                if m.isfile():
                    g[m.name] = hashlib.sha256(t.extractfile(m).read()).hexdigest()
        cache_git[c] = g
    return cache_git[c]


def en_github(full):
    if full not in cache_gh:
        r = subprocess.run(['gh', 'api', f'repos/{OWNER_REPO}/commits/{full}', '--jq', '.sha'], capture_output=True, text=True)
        cache_gh[full] = r.stdout.strip() == full
    return cache_gh[full]


for host, fich in (('bastion', hb), ('sensor1', hs)):
    datos = json.load(open(fich, encoding='utf-8-sig'))
    for d, info in sorted(datos.items()):
        rem = info['ficheros']
        corto = '078d3bf' if d == 'codigo' else (d.split('-')[1] if '-' in d else '')
        full = subprocess.run(['git', '-C', repo, 'rev-parse', '--verify', '-q', corto + '^{commit}'],
                              capture_output=True, text=True).stdout.strip() if len(corto) == 7 else ''
        r = {'host': host, 'dir': d, 'bytes': sum(v[1] for v in rem.values()), 'ficheros': len(rem)}
        if not full:
            r.update(commit=None, clase='evidencia_unica_sin_commit', github=None)
            res[f'{host}:{d}'] = r; continue
        g = git_tree(full)
        extra = sorted(p for p in rem if p not in g)
        pyc = [p for p in extra if '__pycache__/' in p or p.endswith('.pyc')]
        no_rec = [p for p in extra if p not in pyc]
        r.update(commit=full, github=en_github(full),
                 distintos=sorted(p for p in rem if p in g and rem[p][0] != g[p]),
                 faltan_respecto_git=len([p for p in g if p not in rem]),
                 pyc_generados=len(pyc), no_reconstruibles=no_rec,
                 version_sha256=rem.get('VERSION', [None])[0])
        if d == 'codigo':
            r['clase'] = 'activo_conservar'
        elif r['distintos'] or not r['github']:
            r['clase'] = 'no_reconstruible'
        elif r['faltan_respecto_git']:
            r['clase'] = 'reconstruible_subconjunto'
        else:
            r['clase'] = 'reconstruible'
        res[f'{host}:{d}'] = r
json.dump(res, open(salida, 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
from collections import Counter
print(Counter((v['host'], v['clase']) for v in res.values()))
print('github_false', [k for k, v in res.items() if v.get('github') is False])
print('no_rec_extras', {k: v['no_reconstruibles'] for k, v in res.items() if v.get('no_reconstruibles') and v['no_reconstruibles'] != ['VERSION']})
