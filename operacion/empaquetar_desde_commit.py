"""Empaqueta ficheros para Linux desde un commit (blob de git), nunca desde la copia de trabajo.

Motivo (07-dic): el primer auxiliar `cf-preparacion-captura` llegó a Sensor1 con CRLF
(`#!/usr/bin/python3 -I\\r\\n`, sha 97d2702d...) porque se copió la copia de trabajo de Windows;
el blob del commit era LF (sha d280be99...). `.gitattributes` normaliza el repositorio, pero no
protege una copia hecha fuera de git. Este empaquetador lee el blob con `git show <commit>:<ruta>`,
rechaza cualquier CR y escribe un manifiesto con el sha256 de cada fichero.

Uso: python operacion/empaquetar_desde_commit.py <commit> <salida> <ruta> [<ruta> ...]
"""
import argparse
import hashlib
import json
import subprocess
import sys
from pathlib import Path, PurePosixPath


def blob(repo, commit, ruta):
    return subprocess.run(['git', '-C', str(repo), 'show', f'{commit}:{ruta}'],
                          check=True, capture_output=True, stdin=subprocess.DEVNULL).stdout


def comprobar(ruta, datos):
    """Devuelve la lista de defectos que impedirían ejecutar el fichero en Linux."""
    defectos = []
    if b'\r' in datos:
        defectos.append('contiene_CR')
    if datos.startswith(b'#!'):
        primera = datos.split(b'\n', 1)[0]
        if primera.endswith(b'\r') or b' \r' in primera:
            defectos.append('shebang_con_CR')
        if b'\n' not in datos:
            defectos.append('shebang_sin_salto')
    return defectos


def empaquetar(repo, commit, salida, rutas):
    salida = Path(salida)
    salida.mkdir(parents=True, exist_ok=False)
    completo = subprocess.run(['git', '-C', str(repo), 'rev-parse', '--verify', commit + '^{commit}'],
                              check=True, capture_output=True, text=True, stdin=subprocess.DEVNULL).stdout.strip()
    filas, errores = [], {}
    for ruta in rutas:
        p = PurePosixPath(ruta)
        if p.is_absolute() or '..' in p.parts:
            raise ValueError('ruta_no_relativa:' + ruta)
        datos = blob(repo, completo, ruta)
        defectos = comprobar(ruta, datos)
        if defectos:
            errores[ruta] = defectos
            continue
        destino = salida / p.name
        with destino.open('xb') as f:
            f.write(datos)
        filas.append(dict(ruta=ruta, fichero=p.name, bytes=len(datos),
                          sha256=hashlib.sha256(datos).hexdigest(),
                          shebang=datos.split(b'\n', 1)[0].decode() if datos.startswith(b'#!') else None))
    manifiesto = dict(commit=completo, ficheros=filas, rechazados=errores, ok=not errores)
    (salida / 'MANIFIESTO.json').write_text(json.dumps(manifiesto, indent=2, ensure_ascii=False) + '\n',
                                            encoding='utf-8', newline='\n')
    return manifiesto


def main(argv=None):
    a = argparse.ArgumentParser()
    a.add_argument('commit')
    a.add_argument('salida')
    a.add_argument('rutas', nargs='+')
    a.add_argument('--repo', default=str(Path(__file__).resolve().parents[1]))
    args = a.parse_args(argv)
    m = empaquetar(args.repo, args.commit, args.salida, args.rutas)
    print(json.dumps(m, indent=2, ensure_ascii=False))
    return 0 if m['ok'] else 2


if __name__ == '__main__':
    sys.exit(main())
