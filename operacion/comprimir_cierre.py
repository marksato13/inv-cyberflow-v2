"""Compresión al cierre de las series JSONL del supervisor (decisión de Mark, 11-dic).

La escritura en vivo NO cambia: los vigilantes siguen escribiendo `vigilante-<rol>.jsonl` en claro. Al
cerrar (cerrar_v2.sh, cuando ya no hay escritor) cada fichero se comprime así:

  1. no debe estar abierto por ningún proceso (/proc/*/fd); si lo está: 'en_uso', no se toca;
  2. huella del original en streaming: SHA-256, bytes, líneas, termina en salto, inode, mtime_ns, modo;
  3. gzip a `<f>.gz.parcial` (exclusivo), fsync, rename a `<f>.gz`; modo y mtime copiados del original;
  4. verificación: el .gz se descomprime en streaming y debe dar el mismo SHA-256 y bytes; el original
     debe seguir igual (inode, tamaño, mtime_ns y SHA-256 de nuevo) para descartar escrituras durante
     la compresión;
  5. solo si todo coincide: se escribe el manifiesto (estado 'verificado') con fsync y reemplazo
     atómico, se retira el original y se reescribe el manifiesto ('retirado').
Si algo falla, el ORIGINAL SE CONSERVA; un .gz que no verifica se renombra a `<f>.gz.fallido-<epoch>`
para diagnóstico y el resultado es rc 3. El manifiesto es `compresion-manifiesto.json` en el directorio.

Reproducción: `abrir(ruta)` abre `ruta` o, si ya no existe, `ruta.gz` (texto UTF-8, mismas líneas).
Los lectores de reanálisis (lineas_completas, leer_jsonl, control temporal, publicadores) usan abrir().

  python3 comprimir_cierre.py comprimir DIR [--patron 'vigilante-*.jsonl' ...]   (rc 0 ok, 3 algún fallo)
  python3 comprimir_cierre.py verificar DIR                                        (rc 0 ok, 3 no)
"""
import argparse
import gzip
import hashlib
import io
import json
import os
import sys
import time
import zlib
from pathlib import Path

MANIFIESTO = 'compresion-manifiesto.json'
PATRONES = ('vigilante-*.jsonl',)
BLOQUE = 1 << 20
NIVEL = 6


def abrir(ruta, encoding='utf-8'):
    """Texto de `ruta` o de `ruta.gz` si el original fue retirado tras comprimirlo (reproducción)."""
    ruta = Path(ruta)
    if ruta.exists():
        return ruta.open(encoding=encoding)
    gz = ruta.with_name(ruta.name + '.gz')
    if gz.exists():
        return io.TextIOWrapper(gzip.open(gz, 'rb'), encoding=encoding)
    raise FileNotFoundError(str(ruta))


def existe(ruta):
    ruta = Path(ruta)
    return ruta.exists() or ruta.with_name(ruta.name + '.gz').exists()


def huella(f):
    h, n, lineas, ultimo = hashlib.sha256(), 0, 0, b''
    for b in iter(lambda: f.read(BLOQUE), b''):
        h.update(b); n += len(b); lineas += b.count(b'\n'); ultimo = b[-1:]
    return dict(sha256=h.hexdigest(), bytes=n, lineas=lineas, termina_en_salto=ultimo in (b'\n', b''))


def en_uso(ruta):
    """PIDs con `ruta` abierta (cualquier usuario visible). Sin /proc (Windows): lista vacía."""
    objetivo = os.path.realpath(ruta)
    usos = []
    if not os.path.isdir('/proc'):
        return usos
    for pid in filter(str.isdigit, os.listdir('/proc')):
        try:
            for fd in os.listdir(f'/proc/{pid}/fd'):
                try:
                    if os.readlink(f'/proc/{pid}/fd/{fd}') == objetivo:
                        usos.append(int(pid))
                except OSError:
                    pass
        except OSError:
            continue
    return sorted(set(usos))


def _guardar(directorio, m):
    tmp = directorio / (MANIFIESTO + '.tmp')
    with tmp.open('w', encoding='utf-8') as f:
        json.dump(m, f, indent=1, ensure_ascii=False); f.write('\n'); f.flush(); os.fsync(f.fileno())
    os.replace(tmp, directorio / MANIFIESTO)


def _cargar(directorio):
    p = directorio / MANIFIESTO
    if p.exists():
        return json.loads(p.read_text(encoding='utf-8'))
    return dict(version=1, regla='compresion_cierre_v1', ficheros={})


def comprimir_uno(ruta, base, m, uso=en_uso, ahora=time.time):
    rel = ruta.relative_to(base).as_posix()
    gz = ruta.with_name(ruta.name + '.gz')
    previo = m['ficheros'].get(rel)
    if previo and previo.get('estado') == 'retirado' and not ruta.exists():
        return dict(fichero=rel, estado='ya_comprimido')
    if gz.exists():
        return dict(fichero=rel, estado='error', motivo='gz_existente_sin_registro_verificado')
    pids = uso(ruta)
    if pids:
        return dict(fichero=rel, estado='en_uso', pids=pids)
    st0 = os.stat(ruta)
    with ruta.open('rb') as f:
        orig = huella(f)
    parcial = ruta.with_name(ruta.name + '.gz.parcial')
    fd = os.open(parcial, os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, 'O_BINARY', 0), 0o600)
    try:
        with os.fdopen(fd, 'wb') as bruto:
            with gzip.GzipFile(filename=ruta.name, mode='wb', compresslevel=NIVEL, fileobj=bruto,
                               mtime=int(st0.st_mtime)) as z, ruta.open('rb') as f:
                for b in iter(lambda: f.read(BLOQUE), b''):
                    z.write(b)
            bruto.flush(); os.fsync(bruto.fileno())
        os.replace(parcial, gz)
        os.chmod(gz, st0.st_mode & 0o7777)
        os.utime(gz, ns=(st0.st_atime_ns, st0.st_mtime_ns))
    except Exception as exc:  # noqa: BLE001 - el original se conserva siempre
        if parcial.exists():
            parcial.unlink()
        return dict(fichero=rel, estado='error', motivo='compresion:' + type(exc).__name__ + ':' + str(exc)[:200])
    fallos = []
    try:
        with gzip.open(gz, 'rb') as z:
            desc = huella(z)
        if (desc['sha256'], desc['bytes']) != (orig['sha256'], orig['bytes']):
            fallos.append('descompresion_distinta')
    except (OSError, EOFError, gzip.BadGzipFile, zlib.error) as exc:
        fallos.append('descompresion_ilegible:' + type(exc).__name__)
    st1 = os.stat(ruta)
    if (st1.st_ino, st1.st_size, st1.st_mtime_ns) != (st0.st_ino, st0.st_size, st0.st_mtime_ns):
        fallos.append('original_modificado_durante_compresion')
    else:
        with ruta.open('rb') as f:
            if huella(f)['sha256'] != orig['sha256']:
                fallos.append('original_modificado_durante_compresion')
    with gz.open('rb') as f:
        gzh = huella(f)
    if fallos:
        fallido = gz.with_name(gz.name + '.fallido-%d' % int(ahora()))
        os.replace(gz, fallido)
        return dict(fichero=rel, estado='error', motivo=','.join(fallos), gz_apartado=fallido.name,
                    original_conservado=True)
    entrada = dict(original=dict(orig, nombre=ruta.name, inode=st0.st_ino, mtime_ns=st0.st_mtime_ns,
                                 modo=oct(st0.st_mode & 0o7777)),
                   comprimido=dict(nombre=gz.name, sha256=gzh['sha256'], bytes=gzh['bytes'], nivel=NIVEL),
                   verificado_epoch=ahora(), estado='verificado')
    m['ficheros'][rel] = entrada
    _guardar(base, m)                                  # constancia antes de retirar nada
    ruta.unlink()
    entrada.update(estado='retirado', retirado_epoch=ahora())
    _guardar(base, m)
    return dict(fichero=rel, estado='comprimido', bytes=orig['bytes'], gz_bytes=gzh['bytes'])


def comprimir(directorio, patrones=PATRONES, uso=en_uso):
    base = Path(directorio)
    m = _cargar(base)
    rutas = sorted({p for pat in patrones for p in base.rglob(pat) if p.is_file() and not p.is_symlink()})
    res = [comprimir_uno(r, base, m, uso=uso) for r in rutas]
    # registros 'retirado' cuyo original ya no existe y no se listan por glob
    for rel, e in m['ficheros'].items():
        if e.get('estado') == 'retirado' and not (base / rel).exists() and all(r['fichero'] != rel for r in res):
            res.append(dict(fichero=rel, estado='ya_comprimido'))
    # Un registro antiguo no demuestra que el comprimido siga integro.
    if m['ficheros']:
        v = verificar(base)
        for r in v['resultados']:
            if not r['ok']:
                res.append(dict(fichero=r['fichero'], estado='error', motivo='verificacion_persistida_fallida'))
    ok = bool(res) and all(r['estado'] in ('comprimido', 'ya_comprimido') for r in res)
    return dict(ok=ok, directorio=str(base), resultados=res)


def verificar(directorio):
    base = Path(directorio)
    p = base / MANIFIESTO
    if not p.exists():
        return dict(ok=False, motivo='sin_manifiesto', directorio=str(base))
    m = json.loads(p.read_text(encoding='utf-8'))
    res = []
    for rel, e in sorted(m['ficheros'].items()):
        r = dict(fichero=rel, estado_manifiesto=e.get('estado'))
        gz = (base / rel).with_name(e['comprimido']['nombre'])
        try:
            with gz.open('rb') as f:
                r['gz_ok'] = huella(f)['sha256'] == e['comprimido']['sha256']
            with gzip.open(gz, 'rb') as z:
                d = huella(z)
            r['contenido_ok'] = (d['sha256'], d['bytes'], d['lineas']) == (
                e['original']['sha256'], e['original']['bytes'], e['original']['lineas'])
        except (OSError, EOFError, gzip.BadGzipFile, zlib.error) as exc:
            r.update(gz_ok=False, contenido_ok=False, error=type(exc).__name__)
        r['original_presente'] = (base / rel).exists()
        r['ok'] = r['gz_ok'] and r['contenido_ok'] and (e.get('estado') == 'retirado') != r['original_presente']
        res.append(r)
    return dict(ok=bool(res) and all(r['ok'] for r in res), directorio=str(base), resultados=res)


def main(argv=None):
    ap = argparse.ArgumentParser()
    sp = ap.add_subparsers(dest='orden', required=True)
    c = sp.add_parser('comprimir'); c.add_argument('directorio'); c.add_argument('--patron', action='append')
    v = sp.add_parser('verificar'); v.add_argument('directorio')
    a = ap.parse_args(argv)
    r = comprimir(a.directorio, tuple(a.patron or PATRONES)) if a.orden == 'comprimir' else verificar(a.directorio)
    print(json.dumps(r, ensure_ascii=False))
    return 0 if r['ok'] else 3


if __name__ == '__main__':
    raise SystemExit(main())
