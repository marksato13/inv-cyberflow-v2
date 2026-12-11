#!/usr/bin/env python3
"""Limpieza del grupo A aprobada por Mark (lista fijada en b51da51). Se ejecuta en cada equipo.

Por cada ruta EXACTA de la lista (sin patrones) del host indicado:
  1. existe y es del tipo esperado; si no, se EXCLUYE
  2. equivalencia:
     - codigo_reconstruible: ficheros actuales == huellas del 08-dic (que eran == git archive), sin contar
       __pycache__; VERSION == valor guardado
     - duplicado_interno (.tar): sha256 y tamaño == los registrados
     - temporal_propio: script con sha256 == copia publicada; directorio de pruebas sin cambios posteriores al 08-dic
  3. sin uso: ningún proceso visible con cwd, fichero abierto o línea de órdenes dentro de la ruta
  4. solo con --ejecutar: borra la ruta y anota bytes (aparentes y ocupados) y df antes/después
Uso: limpiar_grupo_a.py HOST lista.tsv huellas_codigo.json versiones.tsv esperado.json [--ejecutar] > registro.json
"""
import hashlib, json, os, shutil, stat, sys, time

host, lista_p, hue_p, ver_p, esp_p = sys.argv[1:6]
EJECUTAR = '--ejecutar' in sys.argv
huellas = json.load(open(hue_p))
versiones = dict(l.rstrip('\n').split('\t') for l in open(ver_p, encoding='utf-8') if '\t' in l)
esperado = json.load(open(esp_p))   # {ruta: {"sha256":..., "bytes":...}} para tars y scripts


def sha(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for b in iter(lambda: f.read(1 << 20), b''):
            h.update(b)
    return h.hexdigest()


def medir(p):
    ap = oc = n = 0
    if os.path.isfile(p) and not os.path.islink(p):
        st = os.lstat(p); return st.st_size, st.st_blocks * 512, 1
    for dp, dn, fn in os.walk(p):
        for x in dn + fn:
            st = os.lstat(os.path.join(dp, x))
            ap += st.st_size if not stat.S_ISDIR(st.st_mode) else 0
            oc += st.st_blocks * 512; n += 1
    st = os.lstat(p); oc += st.st_blocks * 512
    return ap, oc, n


def en_uso(ruta):
    usos = []
    for pid in filter(str.isdigit, os.listdir('/proc')):
        if int(pid) == os.getpid():
            continue
        try:
            cwd = os.readlink(f'/proc/{pid}/cwd')
            if cwd == ruta or cwd.startswith(ruta + '/'):
                usos.append([pid, 'cwd', cwd])
            cmd = open(f'/proc/{pid}/cmdline', 'rb').read().replace(b'\0', b' ').decode(errors='replace')
            if ruta in cmd and 'limpiar_grupo_a' not in cmd:
                usos.append([pid, 'cmdline', cmd[:200]])
            for fd in os.listdir(f'/proc/{pid}/fd'):
                try:
                    t = os.readlink(f'/proc/{pid}/fd/{fd}')
                except OSError:
                    continue
                if t == ruta or t.startswith(ruta + '/'):
                    usos.append([pid, 'fd', t])
        except (PermissionError, FileNotFoundError, ProcessLookupError):
            continue
    return usos


def df():
    s = os.statvfs('/')
    return s.f_bavail * s.f_frsize


filas = [l.rstrip('\n').split('\t') for l in open(lista_p, encoding='utf-8')][1:]
filas = [f for f in filas if f[0] == 'A' and f[1] == host]
reg = {'host': host, 'modo': 'ejecutar' if EJECUTAR else 'simular', 'inicio_utc': time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()),
       'libre_antes_bytes': df(), 'rutas': []}
for grupo, h, ruta, bytes_lista, clase, garantia in filas:
    r = {'ruta': ruta, 'clase': clase, 'bytes_lista': int(bytes_lista), 'comprobaciones': {}, 'decision': None}
    c = r['comprobaciones']
    if not os.path.lexists(ruta):
        r['decision'] = 'excluida_no_existe'; reg['rutas'].append(r); continue
    if os.path.islink(ruta):
        r['decision'] = 'excluida_es_enlace'; reg['rutas'].append(r); continue
    ok = True
    if clase == 'codigo_reconstruible':
        d = os.path.basename(ruta)
        ref = huellas.get(d, {}).get('ficheros')
        if not os.path.isdir(ruta) or ref is None:
            ok = False; c['equivalencia'] = 'sin_referencia_o_no_dir'
        else:
            act = {}
            for dp, dn, fn in os.walk(ruta):
                for x in fn:
                    p = os.path.join(dp, x); rel = os.path.relpath(p, ruta)
                    if '__pycache__/' in rel + '/' or rel.endswith('.pyc'):
                        continue
                    act[rel] = sha(p)
            refs = {k: v[0] for k, v in ref.items() if '__pycache__/' not in k and not k.endswith('.pyc')}
            dif = sorted(k for k in set(act) | set(refs) if act.get(k) != refs.get(k))
            c['ficheros_comparados'] = len(act); c['diferencias'] = dif[:20]
            ok &= not dif
            v_act = open(os.path.join(ruta, 'VERSION')).read().strip() if os.path.isfile(os.path.join(ruta, 'VERSION')) else None
            c['version_actual'] = v_act; c['version_guardada'] = versiones.get(d)
            ok &= v_act is not None and v_act == versiones.get(d)
    elif clase in ('duplicado_interno', 'temporal_propio') and ruta in esperado:
        e = esperado[ruta]
        if os.path.isfile(ruta):
            s = sha(ruta); c['sha256'] = s; c['bytes'] = os.path.getsize(ruta)
            ok &= s == e['sha256'] and c['bytes'] == e['bytes']
        else:
            ok = False; c['equivalencia'] = 'no_es_fichero'
    elif clase == 'temporal_propio':
        # directorio de pruebas: no debe tener nada modificado después del 08-dic
        ult = max((os.lstat(os.path.join(dp, x)).st_mtime for dp, dn, fn in os.walk(ruta) for x in dn + fn), default=0)
        c['ultima_modificacion_utc'] = time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime(ult))
        ok &= ult < time.mktime((2026, 12, 9, 0, 0, 0, 0, 0, 0))
    else:
        ok = False; c['equivalencia'] = 'clase_sin_regla'
    usos = en_uso(ruta); c['usos'] = usos
    ok &= not usos
    ap, oc, n = medir(ruta)
    r.update(bytes_aparentes=ap, bytes_ocupados=oc, entradas=n)
    if not ok:
        r['decision'] = 'excluida_no_revalida'
    elif EJECUTAR:
        if os.path.isdir(ruta):
            shutil.rmtree(ruta)
        else:
            os.remove(ruta)
        r['decision'] = 'eliminada' if not os.path.lexists(ruta) else 'error_al_eliminar'
    else:
        r['decision'] = 'se_eliminaria'
    reg['rutas'].append(r)
reg['libre_despues_bytes'] = df()
reg['recuperado_bytes_df'] = reg['libre_despues_bytes'] - reg['libre_antes_bytes']
reg['eliminadas_bytes_ocupados'] = sum(r.get('bytes_ocupados', 0) for r in reg['rutas'] if r['decision'] == 'eliminada')
reg['fin_utc'] = time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())
json.dump(reg, sys.stdout, indent=1, ensure_ascii=False)
