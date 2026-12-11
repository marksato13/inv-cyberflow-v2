import gzip
import hashlib
import json
import os
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'operacion'))
import comprimir_cierre as cc  # noqa: E402

LIBRE = lambda ruta: []  # noqa: E731 - nadie lo tiene abierto


def serie(base, nombre='vigilante-vips.jsonl', n=500):
    p = base / nombre
    p.write_bytes(''.join(json.dumps({'i': i, 'x': 'é' * (i % 7)}) + '\n' for i in range(n)).encode())
    return p


def test_comprime_verifica_y_retira(tmp_path):
    p = serie(tmp_path)
    original = p.read_bytes()
    r = cc.comprimir(tmp_path, uso=LIBRE)
    assert r['ok'] and r['resultados'][0]['estado'] == 'comprimido'
    assert not p.exists()
    gz = tmp_path / 'vigilante-vips.jsonl.gz'
    assert gzip.decompress(gz.read_bytes()) == original
    m = json.loads((tmp_path / cc.MANIFIESTO).read_text())
    e = m['ficheros']['vigilante-vips.jsonl']
    assert e['estado'] == 'retirado'
    assert e['original']['sha256'] == hashlib.sha256(original).hexdigest()
    assert e['original']['lineas'] == 500 and e['original']['termina_en_salto']
    assert e['comprimido']['sha256'] == hashlib.sha256(gz.read_bytes()).hexdigest()
    assert cc.verificar(tmp_path)['ok']


def test_reproduccion_lee_igual(tmp_path):
    p = serie(tmp_path)
    antes = p.read_text(encoding='utf-8')
    cc.comprimir(tmp_path, uso=LIBRE)
    with cc.abrir(p) as f:
        assert f.read() == antes
    import auditar_serie_ntp_c10 as a
    assert len(a.leer_jsonl(p)) == 500


def test_en_uso_no_se_toca(tmp_path):
    p = serie(tmp_path)
    r = cc.comprimir(tmp_path, uso=lambda ruta: [4242])
    assert not r['ok'] and r['resultados'][0]['estado'] == 'en_uso'
    assert p.exists() and not (tmp_path / 'vigilante-vips.jsonl.gz').exists()


def test_descompresion_distinta_conserva_original(tmp_path, monkeypatch):
    p = serie(tmp_path)
    original = p.read_bytes()
    real = cc.huella
    llamadas = {'n': 0}

    def huella_falsa(f):
        h = real(f)
        llamadas['n'] += 1
        if llamadas['n'] == 2:      # la segunda huella es la de la descompresión
            h = dict(h, sha256='0' * 64)
        return h
    monkeypatch.setattr(cc, 'huella', huella_falsa)
    r = cc.comprimir(tmp_path, uso=LIBRE)
    res = r['resultados'][0]
    assert not r['ok'] and res['estado'] == 'error' and 'descompresion_distinta' in res['motivo']
    assert p.read_bytes() == original
    assert not (tmp_path / 'vigilante-vips.jsonl.gz').exists()
    assert list(tmp_path.glob('vigilante-vips.jsonl.gz.fallido-*'))
    assert not (tmp_path / cc.MANIFIESTO).exists()


def test_original_modificado_durante_compresion(tmp_path, monkeypatch):
    p = serie(tmp_path)
    real_open = gzip.open

    def abrir_y_escribir(*a, **k):        # un escritor tardío añade una línea antes de verificar
        with p.open('ab') as f:
            f.write(b'{"tarde": 1}\n')
        return real_open(*a, **k)
    monkeypatch.setattr(cc.gzip, 'open', abrir_y_escribir)
    r = cc.comprimir(tmp_path, uso=LIBRE)
    assert not r['ok'] and 'original_modificado' in r['resultados'][0]['motivo']
    assert p.exists() and p.read_bytes().endswith(b'{"tarde": 1}\n')


def test_gz_preexistente_sin_registro(tmp_path):
    serie(tmp_path)
    (tmp_path / 'vigilante-vips.jsonl.gz').write_bytes(b'basura')
    r = cc.comprimir(tmp_path, uso=LIBRE)
    assert not r['ok'] and r['resultados'][0]['motivo'] == 'gz_existente_sin_registro_verificado'
    assert (tmp_path / 'vigilante-vips.jsonl').exists()


def test_idempotente(tmp_path):
    serie(tmp_path); serie(tmp_path, 'vigilante-sensor.jsonl', 50)
    assert cc.comprimir(tmp_path, uso=LIBRE)['ok']
    r = cc.comprimir(tmp_path, uso=LIBRE)
    assert r['ok'] and {x['estado'] for x in r['resultados']} == {'ya_comprimido'}


def test_verificar_detecta_gz_corrupto(tmp_path):
    serie(tmp_path)
    cc.comprimir(tmp_path, uso=LIBRE)
    gz = tmp_path / 'vigilante-vips.jsonl.gz'
    b = bytearray(gz.read_bytes()); b[len(b) // 2] ^= 0xFF; gz.write_bytes(bytes(b))
    v = cc.verificar(tmp_path)
    assert not v['ok'] and v['resultados'][0]['gz_ok'] is False


def test_verificar_detecta_truncado(tmp_path):
    serie(tmp_path, n=5000)
    cc.comprimir(tmp_path, uso=LIBRE)
    gz = tmp_path / 'vigilante-vips.jsonl.gz'
    gz.write_bytes(gz.read_bytes()[:-20])
    v = cc.verificar(tmp_path)
    assert not v['ok'] and v['resultados'][0]['contenido_ok'] is False


def test_sin_salto_final_y_vacio(tmp_path):
    (tmp_path / 'vigilante-dc1.jsonl').write_bytes(b'{"a":1}\n{"a":2}')
    (tmp_path / 'vigilante-sensor.jsonl').write_bytes(b'')
    r = cc.comprimir(tmp_path, uso=LIBRE)
    assert r['ok']
    m = json.loads((tmp_path / cc.MANIFIESTO).read_text())['ficheros']
    assert m['vigilante-dc1.jsonl']['original']['termina_en_salto'] is False
    assert m['vigilante-sensor.jsonl']['original']['bytes'] == 0
    with cc.abrir(tmp_path / 'vigilante-dc1.jsonl') as f:
        assert f.read() == '{"a":1}\n{"a":2}'


def test_cli_rc(tmp_path, capsys, monkeypatch):
    serie(tmp_path)
    monkeypatch.setattr(cc, 'en_uso', LIBRE)
    monkeypatch.setattr(cc, 'comprimir', lambda d, p: {'ok': False, 'resultados': []})
    assert cc.main(['comprimir', str(tmp_path)]) == 3
    assert cc.main(['verificar', str(tmp_path)]) == 3   # sin manifiesto


@pytest.mark.skipif(not os.path.isdir('/proc'), reason='solo Linux')
def test_en_uso_real(tmp_path):
    p = serie(tmp_path)
    with p.open('a'):
        assert os.getpid() in cc.en_uso(p)


def test_repetir_no_aprueba_comprimido_danado(tmp_path):
    serie(tmp_path)
    assert cc.comprimir(tmp_path, uso=LIBRE)['ok']
    (tmp_path / 'vigilante-vips.jsonl.gz').write_bytes(b'corrupto')
    assert not cc.comprimir(tmp_path, uso=LIBRE)['ok']


def test_sin_entradas_no_es_verificacion(tmp_path):
    assert not cc.comprimir(tmp_path, uso=LIBRE)['ok']


def test_error_zlib_conserva_original(tmp_path, monkeypatch):
    p = serie(tmp_path)
    original = p.read_bytes()
    def corrupto(*args, **kwargs):
        raise cc.zlib.error('flujo deflate invalido')
    monkeypatch.setattr(cc.gzip, 'open', corrupto)
    r = cc.comprimir(tmp_path, uso=LIBRE)
    assert not r['ok']
    assert p.read_bytes() == original
    assert list(tmp_path.glob('*.fallido-*'))
