"""Instalacion por archivos, con respaldo y reversion; nunca inicia servicios.

Lee configuracion fijada antes del despliegue. La biblioteca nativa se conserva
y su fuente debe coincidir; ningun archive de Git sustituye el directorio codigo/.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import shutil
import subprocess
import sys


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest() if p.is_file() else None


def ruta(base, nombre):
    rel = PurePosixPath(nombre)
    if rel.is_absolute() or '..' in rel.parts:
        raise ValueError('ruta fuera del codigo')
    p = base / nombre
    if p.resolve() != p.absolute() or not p.resolve().is_relative_to(base.resolve()):
        raise ValueError('ruta con enlace o fuera del codigo')
    return p


def guardar(p, obj):
    tmp = p.with_name(p.name + '.tmp')
    with tmp.open('w', encoding='utf-8') as f:
        json.dump(obj, f, indent=2); f.flush(); os.fsync(f.fileno())
    os.replace(tmp, p)


def nativo(cfg):
    esperado = cfg.get('native_sha256')
    if esperado is not None:
        base = Path(cfg['base']) / 'codigo'
        if sha(base / 'operacion/libcf_reloj.so') != esperado:
            raise ValueError('biblioteca nativa distinta')
        fuente = cfg['archivos']['operacion/adquirir_reloj.c']
        if fuente['antes'] != fuente['despues']:
            raise ValueError('fuente nativa distinta: requiere compilacion y ABI aparte')


def sin_ejecucion():
    for patron in ('[a]rchivar_v2.py', '[c]lientes_lab_v2.py', '[h]ora_integrada.py'):
        p = subprocess.run(['pgrep', '-f', patron], capture_output=True)
        if p.returncode != 1:
            raise RuntimeError('proceso activo o comprobacion fallida: ' + patron)


def comprobar(cfg, revision, estado='antes'):
    base = Path(cfg['base']) / 'codigo'
    nativo(cfg)
    for nombre, dato in cfg['archivos'].items():
        if sha(ruta(base, nombre)) != dato[estado]:
            raise ValueError('hash instalado distinto: ' + nombre)
        if sha(ruta(revision / 'candidato', nombre)) != dato['despues']:
            raise ValueError('hash candidato distinto: ' + nombre)


def respaldar(cfg, revision):
    comprobar(cfg, revision)
    backup = revision / 'respaldo'; backup.mkdir()
    base = Path(cfg['base']) / 'codigo'
    for nombre, dato in cfg['archivos'].items():
        if dato['antes'] is not None:
            destino = ruta(backup, nombre); destino.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(ruta(base, nombre), destino)
            if sha(destino) != dato['antes']:
                raise ValueError('respaldo distinto: ' + nombre)
    version = base / 'VERSION'
    if version.exists():
        shutil.copy2(version, backup / 'VERSION')
    guardar(revision / 'respaldo.json', {'ok': True, 'commit': cfg['commit'],
                                      'version_previa': sha(version), 'python': sys.version})


def instalar(cfg, revision):
    if not json.loads((revision / 'respaldo.json').read_text())['ok']:
        raise ValueError('sin respaldo')
    comprobar(cfg, revision)
    base = Path(cfg['base']) / 'codigo'
    for nombre, dato in cfg['archivos'].items():
        if dato['antes'] == dato['despues']:
            continue
        destino = ruta(base, nombre); destino.parent.mkdir(parents=True, exist_ok=True)
        temporal = destino.with_name(destino.name + '.candidato-nuevo')
        with temporal.open('xb') as f:
            f.write(ruta(revision / 'candidato', nombre).read_bytes()); f.flush(); os.fsync(f.fileno())
        temporal.chmod(dato['modo'])
        os.replace(temporal, destino)
        if sha(destino) != dato['despues']:
            raise ValueError('instalacion distinta: ' + nombre)
    comprobar(cfg, revision, 'despues')
    version = base / 'VERSION'
    tmp = base / 'VERSION.candidato-nuevo'
    with tmp.open('x', encoding='ascii') as f:
        f.write(cfg['commit'] + '\n'); f.flush(); os.fsync(f.fileno())
    os.replace(tmp, version)
    guardar(revision / 'instalado.json', {'ok': True, 'commit': cfg['commit'], 'python': sys.version})


def revertir(cfg, revision):
    base = Path(cfg['base']) / 'codigo'; backup = revision / 'respaldo'
    json.loads((revision / 'respaldo.json').read_text())
    retirados = revision / 'retirados'; retirados.mkdir(exist_ok=True)
    # No sobrescribir un tercer estado que pudiera pertenecer a otra intervencion.
    for nombre, dato in cfg['archivos'].items():
        if sha(ruta(base, nombre)) not in (dato['antes'], dato['despues']):
            raise ValueError('cambio ajeno durante reversion: ' + nombre)
        if dato['antes'] is not None and sha(ruta(backup, nombre)) != dato['antes']:
            raise ValueError('respaldo alterado: ' + nombre)
    for nombre, dato in cfg['archivos'].items():
        p = ruta(base, nombre)
        if sha(p) == dato['antes']:
            continue
        copia = ruta(retirados, nombre); copia.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(p, copia)
        if dato['antes'] is None:
            p.unlink()  # nueva copia conservada en retirados; no es un original historico
        else:
            shutil.copy2(ruta(backup, nombre), p)
    v = base / 'VERSION'
    if (backup / 'VERSION').exists():
        shutil.copy2(backup / 'VERSION', v)
    elif v.exists():
        shutil.copy2(v, retirados / 'VERSION'); v.unlink()
    comprobar(cfg, revision)
    guardar(revision / 'revertido.json', {'ok': True, 'commit_retirado': cfg['commit']})


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('accion', choices=['comprobar', 'respaldar', 'instalar', 'revertir'])
    ap.add_argument('revision', type=Path)
    a = ap.parse_args()
    cfg = json.loads((a.revision / 'configuracion.json').read_text())
    sin_ejecucion()
    globals()[a.accion](cfg, a.revision)
    print(json.dumps({'ok': True, 'accion': a.accion, 'equipo': cfg['equipo'], 'commit': cfg['commit']}))
