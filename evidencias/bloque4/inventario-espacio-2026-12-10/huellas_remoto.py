#!/usr/bin/env python3
"""Huellas de origen (solo lectura): por cada entrada bajo las rutas dadas, tipo, SHA-256,
tamaño, modo, uid, gid, mtime_ns y destino del enlace. No sigue enlaces.
Uso: python3 huellas_remoto.py BASE ruta1 [ruta2 ...]   (rutas relativas a BASE; admite ficheros)
Salida: JSON {"base":..., "entradas": {ruta_rel: {...}}, "errores": [...]} en stdout."""
import hashlib, json, os, stat, sys

base = sys.argv[1]
entradas, errores = {}, []


def anotar(rel):
    p = os.path.join(base, rel)
    try:
        st = os.lstat(p)
    except OSError as e:
        errores.append([rel, 'lstat', str(e)]); return
    e = {'modo': stat.S_IMODE(st.st_mode), 'uid': st.st_uid, 'gid': st.st_gid,
         'mtime_ns': st.st_mtime_ns, 'bytes': st.st_size}
    if stat.S_ISLNK(st.st_mode):
        e['tipo'] = 'enlace'; e['destino'] = os.readlink(p); e['bytes'] = 0
    elif stat.S_ISDIR(st.st_mode):
        e['tipo'] = 'dir'; e['bytes'] = 0
    elif stat.S_ISREG(st.st_mode):
        e['tipo'] = 'fichero'
        h = hashlib.sha256()
        try:
            with open(p, 'rb') as fh:
                for b in iter(lambda: fh.read(1 << 20), b''):
                    h.update(b)
            e['sha256'] = h.hexdigest()
        except OSError as ex:
            errores.append([rel, 'lectura', str(ex)]); e['sha256'] = None
        if st.st_nlink > 1:
            e['nlink'] = st.st_nlink
    else:
        e['tipo'] = 'otro'; e['bytes'] = 0
    entradas[rel] = e


for r in sys.argv[2:]:
    r = r.rstrip('/')
    anotar(r)
    if os.path.isdir(os.path.join(base, r)) and not os.path.islink(os.path.join(base, r)):
        for dp, dn, fn in os.walk(os.path.join(base, r), onerror=lambda ex: errores.append([ex.filename, 'walk', str(ex)])):
            dn.sort()
            for n in sorted(dn) + sorted(fn):
                anotar(os.path.relpath(os.path.join(dp, n), base).replace(os.sep, '/'))
json.dump({'base': base, 'entradas': entradas, 'errores': errores}, sys.stdout)
