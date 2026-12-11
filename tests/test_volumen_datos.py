"""volumen_datos: el volumen debe estar montado, ser el esperado y escribible; nunca vuelve a la raíz."""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'operacion'))
import volumen_datos as vd  # noqa: E402

RAIZ_INFO = '22 1 8:1 / / rw,relatime shared:1 - ext4 /dev/sda1 rw\n'


def info(raiz, fs='ext4', dev='8:3', opciones='rw,relatime', origen='/dev/sda3'):
    punto = str(raiz).replace(' ', '\\040')
    return RAIZ_INFO + f'90 22 {dev} / {punto} {opciones} shared:50 - {fs} {str(origen).replace(chr(32), chr(92) + "040")} rw\n'


def test_conforme(tmp_path):
    origen = tmp_path / 'sda3'; origen.write_text('')
    r = vd.comprobar(tmp_path, minimo_mb=0, mountinfo=lambda: info(tmp_path, origen=str(origen)), por_etiqueta=str(origen))
    assert r['ok'], r
    assert not list(tmp_path.glob('.prueba-escritura-*'))   # la prueba de escritura no deja rastro


def test_sin_montar_no_conforme(tmp_path):
    r = vd.comprobar(tmp_path, minimo_mb=0, mountinfo=lambda: RAIZ_INFO)
    assert not r['ok'] and r['comprobaciones']['montado']['ok'] is False
    assert set(r['comprobaciones']) == {'montado'}             # no escribe nada si no está montado


@pytest.mark.parametrize('cambio, clave', [
    (dict(fs='tmpfs'), 'volumen'),
    (dict(dev='8:1'), 'volumen'),                            # mismo dispositivo que la raíz
    (dict(opciones='ro,relatime'), 'lectura_escritura'),
])
def test_volumen_equivocado(tmp_path, cambio, clave):
    origen = tmp_path / 'sda3'; origen.write_text('')
    r = vd.comprobar(tmp_path, minimo_mb=0, mountinfo=lambda: info(tmp_path, origen=str(origen), **cambio),
                     por_etiqueta=str(origen))
    assert not r['ok'] and r['comprobaciones'][clave]['ok'] is False


def test_etiqueta_de_otro_disco(tmp_path):
    origen = tmp_path / 'sda3'; origen.write_text(''); otro = tmp_path / 'sdb1'; otro.write_text('')
    r = vd.comprobar(tmp_path, minimo_mb=0, mountinfo=lambda: info(tmp_path, origen=str(origen)), por_etiqueta=str(otro))
    assert not r['ok'] and r['comprobaciones']['etiqueta']['ok'] is False


def test_espacio_insuficiente(tmp_path):
    origen = tmp_path / 'sda3'; origen.write_text('')
    r = vd.comprobar(tmp_path, minimo_mb=10**12, mountinfo=lambda: info(tmp_path, origen=str(origen)), por_etiqueta=str(origen))
    assert not r['ok'] and r['comprobaciones']['espacio']['ok'] is False


def test_escritura_fallida(tmp_path, monkeypatch):
    origen = tmp_path / 'sda3'; origen.write_text('')

    def falla(*a, **k):
        raise PermissionError('denegado')
    monkeypatch.setattr(vd.os, 'open', falla)
    r = vd.comprobar(tmp_path, minimo_mb=0, mountinfo=lambda: info(tmp_path, origen=str(origen)), por_etiqueta=str(origen))
    assert not r['ok'] and r['comprobaciones']['escritura']['ok'] is False


def test_ruta_sin_alternativa(tmp_path, monkeypatch):
    monkeypatch.setattr(vd, 'RAIZ', tmp_path)
    with pytest.raises(RuntimeError, match='volumen_datos_no_conforme'):
        vd.ruta('ejecuciones', minimo_mb=0, raiz=tmp_path, mountinfo=lambda: RAIZ_INFO)
    assert not (tmp_path / 'ejecuciones').exists()
    with pytest.raises(ValueError):
        vd.ruta('otra')


def test_ruta_crea_subcarpeta(tmp_path):
    origen = tmp_path / 'sda3'; origen.write_text('')
    d = vd.ruta('tmp', minimo_mb=0, raiz=tmp_path, mountinfo=lambda: info(tmp_path, origen=str(origen)), por_etiqueta=str(origen))
    assert d == tmp_path / 'tmp' and d.is_dir()


def test_dentro(tmp_path):
    assert vd.dentro(tmp_path / 'supervision' / 'x', tmp_path)
    assert not vd.dentro(tmp_path.parent / 'otra', tmp_path)
