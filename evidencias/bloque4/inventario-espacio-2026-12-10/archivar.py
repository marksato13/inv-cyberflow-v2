"""Archivo verificado de evidencias del laboratorio (v2). No borra nada en origen.

Por conjunto (host, base, etiqueta, rutas):
  1. huellas de origen (huellas_remoto.py): tipo, sha256, bytes, modo, uid, gid, mtime_ns, enlace
  2. tar determinista por ssh (--sort=name, pax sin atime/ctime, cabeceras sin pid) a DEST/<host>/<base>/<etiqueta>.tar
     con vigilante: si el fichero no crece en ESTANCADO_S, corta y reanuda desde el byte recibido
     (el tar se regenera idéntico y se salta con tail -c)
  3. verificación local de cada miembro contra las huellas (contenido y metadatos) + sha256 del .tar
  4. manifiesto CSV por conjunto e INDICE.json global
Reanudable entre ejecuciones: salta los conjuntos ya verificados.
Uso: python archivar.py DEST
"""
import csv, hashlib, json, os, subprocess, sys, tarfile, time

DEST = sys.argv[1]
BAS = 'gadmin@10.10.10.30'
SSHO = ['-o', 'BatchMode=yes', '-o', 'ServerAliveInterval=15', '-o', 'ServerAliveCountMax=4']
ESTANCADO_S = 90
MAX_REINTENTOS = 60
TAR = ("tar --sort=name --format=pax "
       "--pax-option=exthdr.name=%d/PaxHeaders/%f,globexthdr.name=/tmp/GlobalHead.0,delete=atime,delete=ctime "
       "-cf - ")
H = '/home/m4rk'
G = '/home/gadmin'
CONJUNTOS = [
    ('sensor1', H, 'cf-preflight-20261028', ['cf-preflight-20261028']),
    ('sensor1', H, 'cf-p1', ['cf-p1']),
    ('sensor1', H, 'piloto', ['piloto']),
    ('sensor1', H, 'cf-prep-20261028', ['cf-prep-20261028']),
    ('sensor1', H, 'cf-paso2-20261101T0254Z', ['cf-paso2-20261101T0254Z']),
    ('sensor1', H, 'cf-3b-20261101T0721Z', ['cf-3b-20261101T0721Z']),
    ('sensor1', H, 'cf-campana-A-20261029', ['cf-campana-A-20261029']),
    ('sensor1', H + '/cyberflow-v2', 'v2-antiguos', ['reanalisis', 'extractos-539c48e', 'extractos-3e0c73e', 'publicacion',
                                                     'publicacion-v2', 'publicacion-r4', 'publicacion-r4b', 'paquetes-r4', 'bloque1']),
    ('sensor1', H + '/cyberflow-v2', 'codigo-no-reconstruible',
     ['codigo-antes-v3-20261125', 'codigo-desconocida', 'codigo-a5c70ab']),
    ('sensor1', H + '/cf-vivo-20261112', 'cf-vivo-carpetas',
     ['bateria', 'fb-complementaria', 'suricata-et', 'dns-episodios', 'dns-piloto', 'piloto']),
    ('sensor1', '/tmp', 'tmp-piloto', ['cf-piloto-v4a-extracto.tgz', 'cf-piloto-v4a-extracto-v2.tgz',
                                       'cf-piloto-stats-relectura.jsonl', 'cf-verificador-tecnico-piloto']),
    ('sensor1', H, 'cf-e4', ['cf-e4']),
    ('bastion', G + '/cf-vivo-20261112', 'cf-vivo-piloto', ['piloto']),
    ('bastion', G, 'bastion-varios', ['relay-v2', 'archivo_tmp', 'cf-stage']),
    ('bastion', G + '/cyberflow-v2', 'codigo-no-reconstruible',
     ['codigo-antes-v3-20261125', 'codigo-desconocida', 'codigo-a5c70ab']),
    ('bastion', '/tmp', 'tmp-piloto', ['cf-piloto-stats-ventana.jsonl', 'cf-piloto-resumen']),
]


def cmd_remoto(host, cmd):
    if host == 'sensor1':
        return ['ssh'] + SSHO + [BAS, 'ssh -o BatchMode=yes -o ServerAliveInterval=15 sensor1 ' + json.dumps(cmd)]
    return ['ssh'] + SSHO + [BAS, cmd]


def log(*a):
    print(time.strftime('%Y-%m-%d %H:%M:%S'), *a, flush=True)


def sha(f):
    h = hashlib.sha256()
    for b in iter(lambda: f.read(1 << 20), b''):
        h.update(b)
    return h.hexdigest()


def descargar(host, base, etiqueta, rutas, destino):
    marca = 'cfarch-' + host + '-' + etiqueta
    lista = ' '.join("'" + r + "'" for r in rutas)
    reintentos = 0
    while True:
        desde = os.path.getsize(destino) if os.path.exists(destino) else 0
        interior = f"cd '{base}' && nice -n 19 ionice -c3 {TAR}{lista} | tail -c +{desde + 1}"
        cmd = cmd_remoto(host, f"sh -c {json.dumps(interior)} {marca}")
        with open(destino, 'ab') as out:
            p = subprocess.Popen(cmd, stdout=out, stderr=subprocess.PIPE)
            ultimo, t_ult = desde, time.time()
            while p.poll() is None:
                time.sleep(10)
                ahora = os.path.getsize(destino)
                if ahora != ultimo:
                    ultimo, t_ult = ahora, time.time()
                elif time.time() - t_ult > ESTANCADO_S:
                    log('  estancado en', ahora, 'bytes; corto y reanudo')
                    p.kill(); p.wait(); break
            err = p.stderr.read().decode(errors='replace')[-500:] if p.stderr else ''
        try:
            subprocess.run(cmd_remoto(host, f"pkill -f '[c]farch-{host}-{etiqueta}' ; true"), capture_output=True, timeout=120)
        except subprocess.TimeoutExpired:
            pass
        if p.returncode == 0:
            return {'reintentos': reintentos, 'stderr_tar': err}
        reintentos += 1
        log(f'  corte rc={p.returncode} reintento {reintentos} desde {os.path.getsize(destino)} :: {err.strip()[-200:]}')
        if 'Cannot' in err or 'tar:' in err and p.returncode == 2:
            return {'reintentos': reintentos, 'stderr_tar': err, 'rc_tar': 2}
        if reintentos > MAX_REINTENTOS:
            raise RuntimeError('demasiados reintentos')
        time.sleep(15)


def verificar(tar_p, origen):
    ent = origen['entradas']
    vistos, filas, prob = set(), [], []
    with tarfile.open(tar_p) as t:
        for m in t:
            n = m.name.rstrip('/')
            o = ent.get(n)
            fila = {'miembro': n, 'tipo_tar': 'fichero' if m.isfile() else 'dir' if m.isdir() else 'enlace' if m.issym() else
                    'enlace_duro' if m.islnk() else 'otro', 'bytes': m.size, 'modo': m.mode, 'uid': m.uid, 'gid': m.gid,
                    'mtime_tar': m.pax_headers.get('mtime', str(m.mtime)), 'sha256_destino': '', 'estado': ''}
            if m.isfile():
                fila['sha256_destino'] = sha(t.extractfile(m))
            if o is None:
                fila['estado'] = 'sobra_en_destino'; prob.append(n)
            else:
                vistos.add(n)
                fallos = []
                if m.islnk():
                    # enlace duro: tar guarda una referencia; su contenido es el del primer nombre
                    if o['tipo'] != 'fichero': fallos.append('tipo')
                elif fila['tipo_tar'] != o['tipo']:
                    fallos.append('tipo')
                if m.isfile() and fila['sha256_destino'] != o.get('sha256'): fallos.append('sha256')
                if m.issym() and m.linkname != o.get('destino'): fallos.append('destino_enlace')
                if m.mode != o['modo']: fallos.append('modo')
                if m.uid != o['uid'] or m.gid != o['gid']: fallos.append('propietario')
                mt = float(m.pax_headers.get('mtime', m.mtime))
                if abs(mt - o['mtime_ns'] / 1e9) > 1e-6 and not (m.issym() and abs(mt - o['mtime_ns'] / 1e9) < 1): fallos.append('mtime')
                fila['estado'] = 'ok' if not fallos else 'difiere:' + '+'.join(fallos)
                if fallos: prob.append(n)
            filas.append(fila)
    faltan = [n for n in ent if n not in vistos]
    for n in faltan:
        filas.append({'miembro': n, 'tipo_tar': '', 'bytes': ent[n]['bytes'], 'modo': ent[n]['modo'], 'uid': ent[n]['uid'],
                      'gid': ent[n]['gid'], 'mtime_tar': '', 'sha256_destino': '', 'estado': 'falta_en_destino'})
    return filas, prob, faltan


os.makedirs(DEST, exist_ok=True)
indice_p = os.path.join(DEST, 'INDICE.json')
indice = json.load(open(indice_p, encoding='utf-8')) if os.path.exists(indice_p) else {}
for host, base, etiqueta, rutas in CONJUNTOS:
    clave = f'{host}:{base}::{etiqueta}'
    if indice.get(clave, {}).get('veredicto') == 'verificado':
        log('ya verificado', clave); continue
    dd = os.path.join(DEST, host, base.strip('/').replace('/', '__'))
    os.makedirs(dd, exist_ok=True)
    tar_p = os.path.join(dd, etiqueta + '.tar')
    hue_p = os.path.join(dd, etiqueta + '.huellas-origen.json')
    man_p = os.path.join(dd, etiqueta + '.manifiesto.csv')
    t0 = time.time()
    if not os.path.exists(hue_p):
        log('huellas origen', clave)
        lista = ' '.join("'" + r + "'" for r in rutas)
        for k in range(40):
            r = subprocess.run(cmd_remoto(host, f"nice -n 19 ionice -c3 python3 /tmp/huellas_remoto.py '{base}' {lista}"),
                               capture_output=True)
            if r.returncode == 0:
                break
            log('  huellas: fallo de red, reintento', k + 1, r.stderr[-120:]); time.sleep(30)
        if r.returncode:
            log('ERROR huellas', r.stderr[-300:]); indice[clave] = {'veredicto': 'error_huellas'}; continue
        open(hue_p, 'wb').write(r.stdout)
    origen = json.load(open(hue_p, encoding='utf-8'))
    nf = sum(1 for e in origen['entradas'].values() if e['tipo'] == 'fichero')
    nb = sum(e['bytes'] for e in origen['entradas'].values() if e['tipo'] == 'fichero')
    log(f'tar -> {tar_p}  {nf} ficheros {nb / 1e9:.3f} GB')
    for intento in (1, 2):
        info = descargar(host, base, etiqueta, rutas, tar_p + '.parcial')
        try:
            filas, prob, faltan = verificar(tar_p + '.parcial', origen)
            break
        except (tarfile.TarError, OSError) as ex:
            log('  tar ilegible', ex, '; se conserva y se rehace desde 0')
            os.replace(tar_p + '.parcial', tar_p + f'.ilegible-intento{intento}')
            filas, prob, faltan = None, None, None
    if filas is None:
        indice[clave] = {'veredicto': 'error_tar_ilegible'}; continue
    os.replace(tar_p + '.parcial', tar_p)
    with open(man_p, 'w', newline='', encoding='utf-8') as f:
        w = csv.DictWriter(f, fieldnames=['origen_absoluto', 'destino_tar', 'miembro', 'tipo_tar', 'bytes', 'modo', 'uid', 'gid',
                                          'mtime_tar', 'sha256_origen', 'sha256_destino', 'estado'])
        w.writeheader()
        for fi in filas:
            o = origen['entradas'].get(fi['miembro'], {})
            fi['modo'] = oct(fi['modo']) if isinstance(fi['modo'], int) else fi['modo']
            w.writerow(dict(fi, origen_absoluto=f"{host}:{base.rstrip('/')}/{fi['miembro']}",
                            destino_tar=os.path.relpath(tar_p, DEST), sha256_origen=o.get('sha256') or ''))
    with open(tar_p, 'rb') as f:
        sha_tar = sha(f)
    ok = not prob and not faltan and not origen['errores'] and not info.get('rc_tar')
    indice[clave] = {
        'veredicto': 'verificado' if ok else 'con_incidencias',
        'host': host, 'base': base, 'rutas': rutas, 'tar': os.path.relpath(tar_p, DEST), 'sha256_tar': sha_tar,
        'bytes_tar': os.path.getsize(tar_p), 'ficheros': nf, 'bytes_ficheros': nb,
        'entradas': len(origen['entradas']), 'errores_origen': origen['errores'], 'problemas': prob[:50],
        'n_problemas': len(prob), 'faltan': faltan[:50], 'n_faltan': len(faltan),
        'reintentos_red': info['reintentos'], 'stderr_tar': info.get('stderr_tar', '')[-300:],
        'segundos': round(time.time() - t0), 'fin_utc': time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()),
    }
    json.dump(indice, open(indice_p, 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
    log(indice[clave]['veredicto'], clave, f"{indice[clave]['bytes_tar'] / 1e9:.3f} GB en {indice[clave]['segundos']} s,"
        f" reintentos {info['reintentos']}, problemas {len(prob)}, faltan {len(faltan)}")
json.dump(indice, open(indice_p, 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
log('FIN', sum(1 for v in indice.values() if v.get('veredicto') == 'verificado'), 'de', len(CONJUNTOS), 'verificados')
