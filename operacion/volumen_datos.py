"""Volumen de datos del bastión para salidas, copias intermedias y temporales del supervisor.

Desde el 10-dic las ejecuciones nuevas escriben en /srv/cf-datos (sda3, ext4, LABEL=cf-datos, 80 GB), no
en la raíz del bastión (19 GB, ~3,6 GB libres). No hay vuelta silenciosa a la raíz: si /srv/cf-datos no
es un punto de montaje, no es el volumen esperado, está en solo lectura, no admite una escritura con
fsync o no tiene el mínimo libre, la comprobación falla con rc 4 y nada se escribe. (Si el volumen no
estuviera montado, /srv/cf-datos sería una carpeta vacía de la raíz: por eso se exige el montaje.)

  python3 volumen_datos.py comprobar [--minimo-mb N]   -> JSON; rc 0 conforme, 4 no conforme
  python3 volumen_datos.py ruta <subcarpeta> [--minimo-mb N]
                                                        -> comprueba, crea la subcarpeta y escribe su ruta
Subcarpetas: ejecuciones (lanzar_v2.sh / cerrar_v2.sh), supervision (directorios de hora_controlador),
tmp (TMPDIR de los procesos del supervisor y del lanzador).
"""
import argparse
import json
import os
import shutil
import sys
import time
from pathlib import Path

RAIZ = Path('/srv/cf-datos')
ETIQUETA = 'cf-datos'
FS = 'ext4'
SUBCARPETAS = ('ejecuciones', 'supervision', 'tmp')
MINIMO_MB = 4000       # 49 h tal cual en el bastión: 3,3 GB (presupuesto v2); con segmentos .gz, 0,4 GB
MINIMO_HORA_MB = 600   # una hora diagnóstica (preflight_hora.BASTION_MIN_MB)


def _montajes(texto):
    """/proc/self/mountinfo -> {punto_de_montaje: dict(dispositivo, fs, origen, opciones)}"""
    r = {}
    for linea in texto.splitlines():
        a, _, b = linea.partition(' - ')
        x, y = a.split(), b.split()
        if len(x) < 6 or len(y) < 2:
            continue
        punto = x[4].replace('\\040', ' ')
        r[punto] = dict(dispositivo=x[2], opciones=x[5].split(','), fs=y[0], origen=y[1].replace('\\040', ' '))
    return r


def comprobar(raiz=RAIZ, minimo_mb=MINIMO_MB, etiqueta=ETIQUETA, fs=FS,
              mountinfo=lambda: Path('/proc/self/mountinfo').read_text(), por_etiqueta=None):
    raiz = Path(raiz)
    c = {}
    m = _montajes(mountinfo())
    propio, base = m.get(str(raiz)), m.get('/')
    c['montado'] = dict(ok=propio is not None, punto=str(raiz))
    if propio:
        c['volumen'] = dict(ok=propio['fs'] == fs and (base is None or propio['dispositivo'] != base['dispositivo']),
                            fs=propio['fs'], dispositivo=propio['dispositivo'], origen=propio['origen'],
                            raiz_dispositivo=base and base['dispositivo'])
        enlace = por_etiqueta if por_etiqueta is not None else Path('/dev/disk/by-label') / etiqueta
        try:
            destino = os.path.realpath(enlace) if os.path.lexists(enlace) else None
        except OSError:
            destino = None
        c['etiqueta'] = dict(ok=destino is not None and destino == os.path.realpath(propio['origen']),
                             etiqueta=etiqueta, dispositivo_etiqueta=destino)
        c['lectura_escritura'] = dict(ok='rw' in propio['opciones'], opciones=propio['opciones'])
        prueba = raiz / ('.prueba-escritura-%d-%d' % (os.getpid(), time.time_ns()))
        try:
            dato = os.urandom(4096)
            fd = os.open(prueba, os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, 'O_BINARY', 0), 0o600)
            try:
                os.write(fd, dato); os.fsync(fd)
            finally:
                os.close(fd)
            ok = prueba.read_bytes() == dato
            c['escritura'] = dict(ok=ok)
        except OSError as e:
            c['escritura'] = dict(ok=False, error='%s: %s' % (type(e).__name__, e))
        finally:
            try:
                prueba.unlink()
            except OSError:
                pass
        libre_mb = shutil.disk_usage(raiz).free // 10**6   # = f_bavail * f_frsize (espacio para el usuario)
        c['espacio'] = dict(ok=libre_mb >= minimo_mb, libre_mb=libre_mb, minimo_mb=minimo_mb)
    ok = c['montado']['ok'] and all(v['ok'] for v in c.values())
    return dict(ok=ok, raiz=str(raiz), epoch=time.time(), comprobaciones=c)


def ruta(sub, minimo_mb=MINIMO_MB, **kw):
    """Comprueba el volumen y devuelve <raiz>/<sub> creada. Si no es conforme: RuntimeError (sin alternativa)."""
    if sub not in SUBCARPETAS:
        raise ValueError('subcarpeta desconocida: ' + sub)
    r = comprobar(minimo_mb=minimo_mb, **kw)
    if not r['ok']:
        raise RuntimeError('volumen_datos_no_conforme:' + json.dumps(r['comprobaciones'], ensure_ascii=False)[:600])
    d = Path(r['raiz']) / sub
    d.mkdir(exist_ok=True)
    return d


def dentro(ruta_x, raiz=RAIZ):
    """True si ruta_x (resuelta) está dentro de raiz."""
    try:
        Path(ruta_x).resolve().relative_to(Path(raiz).resolve())
        return True
    except ValueError:
        return False


def main(argv=None):
    ap = argparse.ArgumentParser()
    sp = ap.add_subparsers(dest='orden', required=True)
    a1 = sp.add_parser('comprobar'); a1.add_argument('--minimo-mb', type=int, default=MINIMO_MB)
    a2 = sp.add_parser('ruta'); a2.add_argument('sub', choices=SUBCARPETAS); a2.add_argument('--minimo-mb', type=int, default=MINIMO_MB)
    a = ap.parse_args(argv)
    if a.orden == 'comprobar':
        r = comprobar(minimo_mb=a.minimo_mb)
        print(json.dumps(r, ensure_ascii=False))
        return 0 if r['ok'] else 4
    try:
        print(ruta(a.sub, minimo_mb=a.minimo_mb))
        return 0
    except RuntimeError as e:
        print(str(e), file=sys.stderr)
        return 4


if __name__ == '__main__':
    raise SystemExit(main())
