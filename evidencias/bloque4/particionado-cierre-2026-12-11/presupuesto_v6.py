"""Reproduce el suplemento medido al presupuesto v5. No extrapola cotas."""
import argparse
import gzip
import hashlib
import json
from pathlib import Path
import shutil

D = Path(__file__).resolve().parent


def leer(p):
    raw = p.read_bytes()
    return json.loads(raw), hashlib.sha256(raw).hexdigest()


def coexistencia(d, destino):
    destino.mkdir(exist_ok=False)
    entradas = [d / n for n in ('capturas', 'generador', 'extremo.pcap', 'dc.pcap', 'dns.jsonl')]
    archivos = sorted(p for base in entradas for p in ([base] if base.is_file() else base.rglob('*')) if p.is_file())
    originales = 0
    comprimidos = 0
    for p in archivos:
        salida = destino / (p.relative_to(d).as_posix().replace('/', '__') + '.gz')
        with p.open('rb') as raw, salida.open('xb') as out:
            with gzip.GzipFile(filename='', fileobj=out, mode='wb', mtime=0) as gz:
                shutil.copyfileobj(raw, gz)
        with gzip.open(salida, 'rb') as gz:
            assert hashlib.file_digest(gz, 'sha256').hexdigest() == hashlib.sha256(p.read_bytes()).hexdigest(), p
        originales += p.stat().st_size
        comprimidos += salida.stat().st_size
    salidas = sum(p.stat().st_size for p in d.rglob('*') if p.is_file() and p not in archivos)
    return dict(platform='Windows, fixture local previa', conexiones=1800, archivos_comprimidos=len(archivos),
                originales_bytes=originales, gzip_bytes=comprimidos, salidas_y_registros_bytes=salidas,
                coexistencia_real_bytes=originales + comprimidos + salidas)


def calcular():
    paths = [D.parent / 'cierre-prolongado-2026-12-11/presupuesto-49h-v5.json',
             D / 'linux/cotejo.json', D / 'coexistencia-tecnica.json', D / 'campo-actual.json']
    entradas = [leer(p) for p in paths]
    anterior, ensayo, coexist, campo = [v for v, _ in entradas]
    modos = ensayo['modos']
    pasos = modos['particionado']['pasos']
    sql = {k: pasos[k]['temporales_bytes'] for k in ('calidad_extremo', 'calidad_copias')}
    # Preservar todos los rubros de v5 y adicionar los dos picos observados.
    # Es holgura de referencia técnica, no máximo probado para una campaña.
    extra = sum(sql.values())
    totales = {}
    for equipo in ('sensor1', 'bastion'):
        libre = campo['instalado'][equipo]['libre_bytes']
        reserva = (libre + 4) // 5
        pico_v5 = anterior['equipos'][equipo]['escenarios']['pico_sostenido']['necesidad_bytes']
        total = pico_v5 + (extra if equipo == 'sensor1' else 0)
        totales[equipo] = dict(v5_bytes=pico_v5, libre_observado_bytes=libre, reserva_bytes=reserva,
                              total_provisional_bytes=total, margen_bytes=libre-reserva-total)
    return dict(version=6, decision='bloqueado', coexistencia_tecnica=coexist,
                temporales_linux_medidos_bytes=sql, pico_secuencial_bytes=max(sql.values()),
                provision_adicional_sensor_bytes=extra, pico_provisional=totales,
                tiempos_s={k: sum(p['duracion_s'] for p in v['pasos'].values()) for k,v in modos.items()},
                entradas_sha256={p.name: h for p, (_,h) in zip(paths,entradas)},
                alcance='Se conserva v5 íntegro. Suma de dos picos SQL técnicos como suplemento provisional, sin afirmar simultaneidad observada ni cota para 49 h. Las salidas y gzip medidos localmente no reducen ninguna provisión.')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--coexistencia', nargs=2, type=Path, metavar=('FIXTURE', 'DIRECTORIO_NUEVO'))
    a = parser.parse_args()
    print(json.dumps(coexistencia(*a.coexistencia) if a.coexistencia else calcular(), ensure_ascii=False, indent=2))
