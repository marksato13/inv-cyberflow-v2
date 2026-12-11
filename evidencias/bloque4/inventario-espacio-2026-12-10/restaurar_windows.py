"""Prueba de restauración en Windows/exFAT: extrae un .tar del archivo en una carpeta nueva y
compara contenido (sha256) y mtime con las huellas de origen; informa qué metadatos Linux no
puede guardar el sistema de ficheros (modo, uid, gid, enlaces). Uso: restaurar_windows.py tar huellas carpeta_nueva"""
import hashlib, json, os, sys, tarfile

tar_p, hue_p, dest = sys.argv[1:4]
os.makedirs(dest, exist_ok=False)
with tarfile.open(tar_p) as t:
    t.extractall(dest, filter='tar')
o = json.load(open(hue_p, encoding='utf-8'))['entradas']
res = {'ficheros': 0, 'sha_ok': 0, 'sha_mal': [], 'faltan': [], 'mtime_dif_max_s': 0.0,
       'enlaces_en_origen': sum(1 for v in o.values() if v['tipo'] == 'enlace'),
       'modo_uid_gid': 'no representables en exFAT: solo se conservan dentro del .tar'}
for k, v in o.items():
    if v['tipo'] != 'fichero':
        continue
    p = os.path.join(dest, k)
    res['ficheros'] += 1
    if not os.path.exists(p):
        res['faltan'].append(k); continue
    h = hashlib.sha256(open(p, 'rb').read()).hexdigest()
    if h == v['sha256']:
        res['sha_ok'] += 1
    else:
        res['sha_mal'].append(k)
    res['mtime_dif_max_s'] = max(res['mtime_dif_max_s'], abs(os.stat(p).st_mtime_ns - v['mtime_ns']) / 1e9)
print(json.dumps(res, ensure_ascii=False))
