"""Reproduce la secuencia de análisis del cierre sobre archivos fabricados localmente."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / 'tests'))
from test_comparar_extremo import base, sensor_de
from test_contraste_dns import escenario, pcap, registro, trama, utc


def jsonl(path, filas):
    path.write_text(''.join(json.dumps(x) + '\n' for x in filas), encoding='utf-8')


def preparar(d, conexiones):
    tx, _, dns_sensor = escenario(d)
    (d / 'capturas/pcap/live-1.pcap').unlink()  # archivo propio de la fixture recién creada
    extremo = [(950 + t + .2*i, datos) for i in range(conexiones)
               for t, datos in base(isn=100 + 16*i, puerto=50000 + i % 15000)]
    pcap(d / 'extremo.pcap', sorted(extremo), nano=True)
    pcap(d / 'capturas/pcap/live-19700101001500.pcap', sorted(sensor_de(extremo) + dns_sensor), nano=True)
    pcap(d / 'dc.pcap', [(1000.1, trama()), (1000.2, trama(True))], nano=True)
    tx['t_s'] = 50.09
    gen = d / 'generador'
    gen.mkdir()
    jsonl(gen / 'transacciones-P1.jsonl', [tx])
    jsonl(gen / 'eventos-P1.jsonl', [dict(tipo='inicio', perfil='P1', utc=utc(950), t_s=0)])
    duración = 60 + conexiones
    programa = {'duracion_s': duración,
                'bloques': [{'id': 'B0', 'inicio_s': 0, 'fin_s': duración, 'particion': 'tecnica'}],
                'niveles': [{'inicio_s': 0, 'fin_s': duración, 'perfiles': {'P1': 'tecnico'}}],
                'perfiles': {'P1': {'origen': '10.10.20.21'}}}
    (gen / 'programa.json').write_text(json.dumps(programa), encoding='utf-8')
    jsonl(d / 'dns.jsonl', [dict(evento='arranque', utc=utc(949)), registro(False, 1000.1),
                            registro(True, 1000.2), dict(evento='fin', utc=utc(1001), socket_descartadas=0)])
    jsonl(gen / 'preflight.jsonl', [dict(tipo='sonda', origen_ip='10.10.20.21',
                                        inicio_utc=utc(100), fin_utc=utc(101),
                                        contexto='fixture', sonda='tecnica', fuente='sintetica')])
    eve = d / 'capturas/eve'; eve.mkdir()
    jsonl(eve / 'eve-tecnico.json', [dict(timestamp=utc(970), event_type='http', src_ip='10.10.20.21',
                                        dest_ip='10.10.30.10', http={'status':200,'http_method':'GET'})])
    (d / 'cobertura').mkdir(); (d / 'tmp').mkdir()


def plan(particionado):
    tx = 'generador/transacciones-P1.jsonl'
    temporales = ['--temporales', 'tmp'] if particionado else []
    return [
        ('conciliar', 'operacion/conciliar_v2.py', ['--transacciones', tx, '--dns', 'dns.jsonl', '--salida', 'conciliacion']),
        ('cobertura', 'captura/cobertura_v2.py', ['--capturas', 'capturas', '--transacciones', tx, '--salida', 'cobertura/cobertura.json', '--csv', 'cobertura/cobertura.csv']),
        ('fronteras', 'extraccion/metadatos_v2.py', ['fronteras', '--generador', 'generador', '--salida', 'fronteras.json']),
        ('extraer', 'extraccion/extraer_v2.py', ['capturas', '--salida', 'extraccion', '--fronteras', 'fronteras.json']),
        ('verificar', 'extraccion/verificar_v2.py', ['capturas', '--salida', 'extraccion', '--fronteras', 'fronteras.json', '--max-filas', '40', '--historia-s', '230']),
        ('calidad_copias', 'captura/copias_espejo.py', ['capturas/pcap', '--salida', 'copias.json', '--detalle-umbral', '0.4', *temporales]),
        ('calidad_dns', 'captura/contraste_dns.py', ['--transacciones', tx, '--dc1', 'dns.jsonl', '--capturas','capturas','--pcap','dc.pcap','--sondas','generador/preflight.jsonl','--salida','contraste.json','--csv','contraste.csv']),
        ('calidad_extremo', 'captura/comparar_extremo.py', ['--extremo','extremo.pcap','--sensor','capturas/pcap','--salida','extremo.json',*temporales]),
        ('metadatos', 'extraccion/metadatos_v2.py', ['metadatos','--capturas','capturas','--extraccion','extraccion','--generador','generador','--cobertura','cobertura/cobertura.csv','--conciliacion','conciliacion/conciliacion.jsonl']),
        ('calidad_sonda', 'operacion/ventanas_sonda.py', ['--ventanas','extraccion/ventanas_meta.csv','--preflight','generador/preflight.jsonl','--dns','contraste.json','--salida','sonda.json']),
    ]


def bytes_dir(directorio):
    total = 0
    for ruta in directorio.rglob('*'):
        try:
            if ruta.is_file():
                total += ruta.stat().st_size
        except FileNotFoundError:
            pass  # El proceso puede haber cerrado un temporal entre rglob y stat.
    return total


def observar(pid):
    if sys.platform != 'linux':
        return {}
    try:
        info = Path(f'/proc/{pid}/status').read_text().splitlines()
    except (FileNotFoundError, ProcessLookupError):
        return {}
    return {line.split(':')[0] + '_KiB': int(line.split()[1]) for line in info
            if line.startswith(('VmRSS:', 'VmSize:', 'VmHWM:', 'VmPeak:'))}


def ejecutar(d, particionado):
    def limite():
        import resource
        resource.setrlimit(resource.RLIMIT_AS, (4_000_000 * 1024,) * 2)

    env = dict(os.environ, PYTHONHASHSEED='0', TMPDIR=str(d / 'tmp'), SQLITE_TMPDIR=str(d / 'tmp'))
    for nombre, script, args in plan(particionado):
        orden = [sys.executable, str(ROOT / script), *args]
        t0 = time.monotonic()
        muestras = []
        with (d / (nombre + '.stdout')).open('wb') as out, (d / (nombre + '.stderr')).open('wb') as err:
            p = subprocess.Popen(orden, cwd=d, env=env, stdout=out, stderr=err,
                                 preexec_fn=limite if sys.platform == 'linux' else None)
            try:
                while p.poll() is None:
                    lapso = time.monotonic() - t0
                    muestras.append(dict(s=lapso, temporales_bytes=bytes_dir(d / 'tmp'), **observar(p.pid)))
                    if lapso >= 180:
                        raise TimeoutError(nombre)
                    time.sleep(.05)
            finally:
                if p.poll() is None:
                    p.kill()
                p.wait()
        with (d / 'pasos.jsonl').open('a', encoding='utf-8') as f:
            print(json.dumps(dict(paso=nombre, orden=[script, *args], rc=p.returncode,
                                  duracion_s=time.monotonic() - t0, muestras=muestras)), file=f)
        if p.returncode:
            raise RuntimeError(f'{nombre}: rc={p.returncode}. Consultar {d}')


def sha(ruta):
    return hashlib.sha256(ruta.read_bytes()).hexdigest()


if __name__ == '__main__':
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('salida', type=Path)
    ap.add_argument('--conexiones', type=int, default=320)
    ap.add_argument('--particionado', action='store_true')
    a = ap.parse_args()
    if not 1 <= a.conexiones <= 100_000:
        ap.error('conexiones fuera de rango técnico')
    d = a.salida.resolve()
    d.mkdir()
    preparar(d, a.conexiones)
    ejecutar(d, a.particionado)
    salidas = ['copias.json', 'extremo.json', 'extraccion/filas.csv', 'extraccion/verificacion.json',
               'extraccion/ventanas_meta.csv', 'extraccion/trazabilidad.json', 'fronteras.json',
               'contraste.json', 'cobertura/cobertura.json', 'conciliacion/conciliacion.jsonl', 'sonda.json']
    (d / 'fin.json').write_text(json.dumps(dict(python=sys.version, plataforma=sys.platform, conexiones=a.conexiones,
        tipo='sintetico_offline', particionado=a.particionado, concurrencia=1,
        limite_AS_KiB=4_000_000 if sys.platform == 'linux' else None,
        hashes={n: sha(d / n) for n in salidas}), indent=2), encoding='utf-8')
