"""Genera PCAP técnicos y coteja informes completos. No abre sockets."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import struct
import sys
import time


def sha(path):
    with path.open('rb') as source:
        return hashlib.file_digest(source, 'sha256').hexdigest()


def escribir_pcap(destino, filas):
    with destino.open('wb') as out:
        out.write(struct.pack('<IHHIIII', 0xa1b23c4d, 2, 4, 0, 0, 65535, 1))
        for ts, trama in filas:
            segundos = int(ts)
            fraccion = round((ts - segundos) * 1_000_000_000)
            out.write(struct.pack('<IIII', segundos, fraccion, len(trama), len(trama)))
            out.write(trama)


def memoria(proceso):
    if sys.platform == 'linux':
        try:
            info = Path(f'/proc/{proceso.pid}/status').read_text().splitlines()
            campos = {line.split(':')[0]: int(line.split()[1]) * 1024 for line in info
                      if line.startswith(('VmRSS:', 'VmSize:'))}
        except FileNotFoundError:
            return {}
        if len(campos) == 2:
            return dict(rss_bytes=campos['VmRSS'], virtual_bytes=campos['VmSize'])
    elif os.name == 'nt':
        import ctypes as c
        class Contadores(c.Structure):
            _fields_ = [('peak_virtual', c.c_size_t), ('virtual', c.c_size_t),
                        ('fallos_pagina', c.c_ulong)] + [(nombre, c.c_size_t) for nombre in
                         ('peak_rss', 'rss', 'peak_paged', 'paged', 'peak_nonpaged', 'nonpaged',
                          'pagefile', 'peak_pagefile')]
        v = Contadores()
        api = c.windll.ntdll.NtQueryInformationProcess
        rv = api(c.c_void_p(int(proceso._handle)), 3, c.byref(v), c.sizeof(v), None)
        if rv == 0:
            return dict(rss_bytes=v.rss, virtual_bytes=v.virtual)
    return {}


def ejecutar(cmd, scratch, nombre, env):
    muestras = []
    inicio = time.monotonic()
    stdout, stderr = scratch / f'{nombre}.stdout', scratch / f'{nombre}.stderr'
    with stdout.open('wb') as out, stderr.open('wb') as err:
        p = subprocess.Popen(cmd, stdout=out, stderr=err, env=env)
        try:
            while p.poll() is None:
                lapso = time.monotonic() - inicio
                muestras.append(dict(t_s=lapso,
                                     directorio_bytes=sum(f.stat().st_size for f in scratch.rglob('*') if f.is_file()),
                                     **memoria(p)))
                if lapso > 90:
                    raise TimeoutError(nombre)
                time.sleep(.05)
        finally:
            if p.poll() is None:
                p.kill()
            p.wait()
    return dict(rc=p.returncode, wall_s=time.monotonic() - inicio, muestras=muestras,
                stderr=stderr.read_text(encoding='utf-8', errors='replace'))


def comparar(baseline, candidate, scratch, cantidad):
    sys.path.insert(0, str(candidate / 'tests'))
    from test_comparar_extremo import base, sensor_de, trama

    filas = [trama(8, po=49999)]
    for i in range(cantidad):
        # Reutilizar el mismo puerto tras 2.000 conexiones con ISN distinto.
        desplazamiento = i * .13
        filas.extend((ts + desplazamiento, t)
                     for ts, t in base(isn=100 + 16 * i, puerto=50000 + i % 2000))
    filas.append(trama(filas[-1][0] + 1, po=49999))
    capturas = scratch / 'capturas'
    capturas.mkdir()
    exterior, sensor = scratch / 'extremo.pcap', capturas / 'live-0001.pcap'
    escribir_pcap(exterior, sorted(filas))
    escribir_pcap(sensor, sensor_de(sorted(filas)))
    resultados = {}
    espejos = {}
    env = dict(os.environ, PYTHONHASHSEED='0')
    for nombre, repo in [('anterior', baseline), ('candidato', candidate)]:
        salida = scratch / f'{nombre}.json'
        cmd = [sys.executable, str(repo / 'captura/comparar_extremo.py'), '--extremo', str(exterior),
               '--sensor', str(sensor), '--salida', str(salida), '--margen-s', '0']
        resultados[nombre] = ejecutar(cmd, scratch, nombre, env)
        resultados[nombre]['sha256'] = sha(salida)
        salida = scratch / f'copias-{nombre}.json'
        cmd = [sys.executable, str(repo / 'captura/copias_espejo.py'), str(capturas),
               '--referencia', str(exterior), '--salida', str(salida),
               '--ips', '10.10.20.21']
        espejos[nombre] = ejecutar(cmd, scratch, 'copias-' + nombre, env)
        informe = json.loads(salida.read_bytes())
        # Estas rutas se resuelven en checkouts distintos. El resto se compara íntegro.
        informe['parametros']['configuracion'] = 'captura/rutas_span.json'
        normalizado = json.dumps(informe, sort_keys=True).encode()
        espejos[nombre]['sha256_resultado_normalizado'] = hashlib.sha256(normalizado).hexdigest()
    antes, despues = resultados.values()
    assert (antes['rc'], antes['sha256']) == (despues['rc'], despues['sha256']), resultados
    antes, despues = espejos.values()
    assert (antes['rc'], antes['sha256_resultado_normalizado']) == (despues['rc'], despues['sha256_resultado_normalizado'])
    return dict(tipo='sintetico', conexiones_generadas=cantidad, tramas_extremo=len(filas),
                entradas={p.name: dict(bytes=p.stat().st_size, sha256=sha(p)) for p in (exterior, sensor)},
                archivos_bytes=sum(p.stat().st_size for p in scratch.rglob('*') if p.is_file()),
                resultados=resultados, igualdad_byte_a_byte=True, copias_espejo=espejos)


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--baseline', type=Path, required=True)
    p.add_argument('--candidato', type=Path, required=True)
    p.add_argument('--salida', type=Path, required=True)
    a = p.parse_args()
    a.salida.mkdir()
    r = []
    for n in (1000, 8000):
        d = a.salida / str(n)
        d.mkdir()
        r.append(comparar(a.baseline.resolve(), a.candidato.resolve(), d, n))
    resultado = dict(plataforma=sys.platform, python=sys.version, concurrencia_procesos=1, escalas=r)
    (a.salida / 'resultado.json').write_text(json.dumps(resultado, indent=2) + '\n', encoding='utf-8')
