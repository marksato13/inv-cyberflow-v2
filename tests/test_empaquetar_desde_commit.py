import hashlib
import json
import subprocess
import sys
from pathlib import Path

import pytest

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / 'operacion'))
import empaquetar_desde_commit as emp  # noqa: E402

AUX_LF_SHA = 'd280be992a7a634c5e3add91774b2914fc02c8535634abfb335e339e6139805c'
AUX_CRLF_SHA = '97d2702d0d28296cf0227f6938dc52c376297e0a582af69cfa08181567200d71'


def git(repo, *a):
    return subprocess.run(['git', '-C', str(repo), *a], check=True, capture_output=True, text=True, stdin=subprocess.DEVNULL).stdout


@pytest.fixture
def repo(tmp_path):
    r = tmp_path / 'r'
    r.mkdir()
    git(r, 'init', '-q')
    git(r, 'config', 'core.autocrlf', 'false')
    (r / 'lf.py').write_bytes(b'#!/usr/bin/python3 -I\nprint(1)\n')
    (r / 'crlf.py').write_bytes(b'#!/usr/bin/python3 -I\r\nprint(1)\r\n')
    git(r, 'add', '.')
    git(r, '-c', 'user.name=t', '-c', 'user.email=t@t', 'commit', '-qm', 'x')
    return r


def test_shebang_crlf_rechazado(repo, tmp_path):
    m = emp.empaquetar(repo, 'HEAD', tmp_path / 'o', ['lf.py', 'crlf.py'])
    assert not m['ok']
    assert m['rechazados'] == {'crlf.py': ['contiene_CR', 'shebang_con_CR']}
    assert [f['fichero'] for f in m['ficheros']] == ['lf.py']
    assert not (tmp_path / 'o' / 'crlf.py').exists()


def test_lee_blob_no_copia_de_trabajo(repo, tmp_path):
    (repo / 'lf.py').write_bytes(b'#!/usr/bin/python3 -I\r\nprint(2)\r\n')  # copia sucia
    m = emp.empaquetar(repo, 'HEAD', tmp_path / 'o', ['lf.py'])
    datos = (tmp_path / 'o' / 'lf.py').read_bytes()
    assert m['ok'] and datos == b'#!/usr/bin/python3 -I\nprint(1)\n'
    assert m['ficheros'][0]['sha256'] == hashlib.sha256(datos).hexdigest()
    assert json.loads((tmp_path / 'o' / 'MANIFIESTO.json').read_text())['commit'] == git(repo, 'rev-parse', 'HEAD').strip()


def test_ruta_fuera_del_repo(repo, tmp_path):
    with pytest.raises(ValueError):
        emp.empaquetar(repo, 'HEAD', tmp_path / 'o', ['../x.py'])


def test_auxiliar_publicado_es_el_lf_instalable(tmp_path):
    """El blob publicado del auxiliar es el LF (d280be99...), nunca el CRLF retirado (97d2702d...)."""
    m = emp.empaquetar(RAIZ, 'HEAD', tmp_path / 'o', ['operacion/cf_preparacion_captura.py'])
    assert m['ok']
    assert m['ficheros'][0]['sha256'] == AUX_LF_SHA != AUX_CRLF_SHA
    assert m['ficheros'][0]['shebang'] == '#!/usr/bin/python3 -I'
