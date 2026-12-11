"""Lectura incremental (10-dic, 49 h): mismos resultados que la lectura integra, sin releer el fichero."""
import json
import random
import sys
import time
import tracemalloc
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'operacion'))
import ejecutar_supervision_c10 as sup  # noqa: E402
import hora_integrada as hi  # noqa: E402
import validar_reloj_vips as vip  # noqa: E402

VIPS = vip.VIP


def estado(nombre, carp, pid=100, host=None):
    ifs = {vlan: dict(ip=ip, vhid=int(vhid), carp=carp) for vlan, (ip, vhid) in VIPS.items()}
    return dict(hostname=host or f'pfsense-{nombre}.ninjasec.lab', boot_sec=1, pid=pid, inicio='x', comando='ntpd',
                interfaces=ifs, sockets={ip: pid for ip, _ in VIPS.values()})


def fila(t, **cambio):
    x = dict(equipo='vips', wall_ns=int(t * 1e9),
             a=dict(estado=estado('a', 'MASTER'), envio_epoch=t, recepcion_epoch=t + .1),
             b=dict(estado=estado('b', 'BACKUP'), envio_epoch=t, recepcion_epoch=t + .1))
    x.update(cambio)
    return x


def integra(ruta, desde, hasta):
    filas = hi.lineas_completas(ruta)
    return vip.validar(filas, desde, hasta), len(filas)


def serie_aleatoria(semilla, n=400):
    rnd = random.Random(semilla)
    t, filas = 1000.0, []
    for _ in range(n):
        t += rnd.choice([2, 2, 2, 2, 7, -1])                       # huecos y retrocesos ocasionales
        r = rnd.random()
        if r < .02:
            filas.append(fila(t, b=dict(estado=estado('b', 'BACKUP', pid=999))))   # reinicio de ntpd
        elif r < .04:
            filas.append(dict(equipo='otro', wall_ns=int(t * 1e9)))
        elif r < .05:
            filas.append([1, 2])
        elif r < .07:
            filas.append(fila(t, a=dict(error='timeout')))
        else:
            filas.append(fila(t))
    return [json.dumps(x).encode() + b'\n' for x in filas]


@pytest.mark.parametrize('semilla', range(6))
def test_equivale_a_lectura_integra(tmp_path, semilla):
    """Escritura por trozos arbitrarios (también a mitad de fila): en cada paso, mismo dictamen."""
    ruta = tmp_path / 'vigilante-vips.jsonl'
    datos = b''.join(serie_aleatoria(semilla))
    rnd = random.Random(100 + semilla)
    s = hi.SerieVips(ruta)
    pos = 0
    ruta.write_bytes(b'')
    while pos < len(datos):
        paso = rnd.randint(1, 5000)
        with ruta.open('ab') as f:
            f.write(datos[pos:pos + paso])
        pos += paso
        s.actualizar()
        for desde, hasta in ((1000, 1100), (1200, 1900), (0, 10**9)):
            esperado, n = integra(ruta, desde, hasta)
            assert s.resumen(desde, hasta) == esperado
            assert s.estado.filas == n


def test_fila_ilegible_falla_siempre_como_la_integra(tmp_path):
    ruta = tmp_path / 'v.jsonl'
    ruta.write_bytes(json.dumps(fila(1)).encode() + b'\n{roto\n' + json.dumps(fila(3)).encode() + b'\n')
    with pytest.raises(ValueError):
        hi.lineas_completas(ruta)
    s = hi.SerieVips(ruta)
    for _ in range(3):
        with pytest.raises(ValueError):
            s.actualizar()


def test_sustituido_o_truncado_se_relee(tmp_path):
    ruta = tmp_path / 'v.jsonl'
    ruta.write_bytes(b''.join(json.dumps(fila(1000 + 2 * i)).encode() + b'\n' for i in range(50)))
    s = hi.SerieVips(ruta).actualizar()
    # mismo tamaño o mayor pero contenido distinto en la ultima fila consumida
    ruta.write_bytes(b''.join(json.dumps(fila(1000 + 2 * i, b=dict(estado=estado('b', 'BACKUP', pid=7)))).encode() + b'\n'
                              for i in range(60)))
    s.actualizar()
    assert s.resumen(1000, 1100) == integra(ruta, 1000, 1100)[0]
    ruta.write_bytes(json.dumps(fila(5)).encode() + b'\n')          # truncado
    s.actualizar()
    assert s.resumen(0, 10) == integra(ruta, 0, 10)[0] and s.estado.filas == 1


def test_cache_por_proceso(tmp_path):
    ruta = tmp_path / 'v.jsonl'
    ruta.write_bytes(json.dumps(fila(1)).encode() + b'\n')
    assert hi.serie_vips(ruta) is hi.serie_vips(ruta)
    assert hi.serie_vips(ruta).ultima['wall_ns'] == int(1e9)


def ultima_linea_original(ruta):
    texto = ruta.read_text(encoding='utf-8-sig')
    lineas = texto.split('\n')[:-1] if '\n' in texto else texto.splitlines()
    dato = json.loads(lineas[-1])
    if not isinstance(dato, dict):
        raise ValueError('objeto JSON requerido')
    return dato


def resultado(f, ruta):
    try:
        return ('ok', f(ruta))
    except Exception as e:  # noqa: BLE001
        return ('error', type(e))


@pytest.mark.parametrize('contenido', [
    b'', b'{"a":1}', b'{"a":1}\n', b'{"a":1}\n{"b":2', b'\xef\xbb\xbf{"a":1}\n{"b":2}\n',
    b''.join(b'{"k":"' + b'x' * 30000 + b'%d"}\n' % i for i in range(9)) + b'{"parcial',
    b'{"a":"' + b'y' * 200000 + b'"}\n',
], ids=lambda c: '%d-bytes' % len(c))
def test_cola_igual_que_texto_completo(tmp_path, contenido):
    ruta = tmp_path / 'v.jsonl'
    ruta.write_bytes(contenido)
    assert resultado(sup.ultima_linea, ruta) == resultado(ultima_linea_original, ruta)

def test_coste_por_llamada_no_crece_con_el_fichero(tmp_path):
    """Ensayo sintético: tras la primera pasada, cada llamada solo procesa lo nuevo y la memoria queda acotada."""
    ruta = tmp_path / 'v.jsonl'
    relleno = 'z' * 6000                                            # filas reales ~8,8 KB
    t = 1000.0
    with ruta.open('wb') as f:
        for _ in range(4000):                                       # ~25 MB
            t += 2
            f.write(json.dumps(fila(t, relleno=relleno)).encode() + b'\n')
    s = hi.SerieVips(ruta).actualizar()
    tiempos, picos = [], []
    for tam in range(3):
        with ruta.open('ab') as f:
            for _ in range(2000):
                t += 2
                f.write(json.dumps(fila(t, relleno=relleno)).encode() + b'\n')
        s.actualizar()
        with ruta.open('ab') as f:
            t += 2
            f.write(json.dumps(fila(t, relleno=relleno)).encode() + b'\n')
        tracemalloc.start()
        t0 = time.perf_counter()
        s.actualizar(); s.resumen(1000, t)
        tiempos.append(time.perf_counter() - t0)
        picos.append(tracemalloc.get_traced_memory()[1]); tracemalloc.stop()
    assert max(picos) < 512 * 1024                                  # una fila, no el fichero
    assert max(tiempos) < 0.05
    assert s.resumen(1000, t) == integra(ruta, 1000, t)[0]
