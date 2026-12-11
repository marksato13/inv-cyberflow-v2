"""Verifica una copia (segunda copia o restauración) del archivo contra INDICE.json:
sha256 de cada .tar, más (con --miembros) cada fichero dentro del tar contra su manifiesto.
Uso: python verificar_copia.py RAIZ_COPIA [--miembros]"""
import csv, hashlib, json, os, sys, tarfile

raiz = sys.argv[1]
miembros = '--miembros' in sys.argv
indice = json.load(open(os.path.join(raiz, 'INDICE.json'), encoding='utf-8'))
mal = 0
for clave, v in indice.items():
    if v.get('veredicto') != 'verificado':
        print('OMITIDO (no verificado en origen):', clave); continue
    p = os.path.join(raiz, v['tar'])
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for b in iter(lambda: f.read(1 << 20), b''):
            h.update(b)
    ok = h.hexdigest() == v['sha256_tar']
    if ok and miembros:
        man = {r['miembro']: r['sha256_destino'] for r in csv.DictReader(open(p[:-4] + '.manifiesto.csv', encoding='utf-8'))}
        with tarfile.open(p) as t:
            for m in t:
                if m.isfile():
                    x = hashlib.sha256(t.extractfile(m).read()).hexdigest()
                    if man.get(m.name.rstrip('/')) != x:
                        ok = False; break
    mal += not ok
    print('OK ' if ok else 'MAL', clave, v['tar'])
print('RESULTADO:', 'todo correcto' if not mal else f'{mal} con errores')
sys.exit(1 if mal else 0)
