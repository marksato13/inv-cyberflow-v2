import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import instalar_candidato as inst


class InstalacionTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.base = self.root / 'lab'; (self.base / 'codigo').mkdir(parents=True)
        (self.base / 'codigo/a.py').write_bytes(b'antes\n')
        (self.base / 'codigo/VERSION').write_bytes(b'anterior\n')
        self.rev = self.root / 'revision'; (self.rev / 'candidato').mkdir(parents=True)
        (self.rev / 'candidato/a.py').write_bytes(b'despues\n')
        (self.rev / 'candidato/b.py').write_bytes(b'nuevo\n')
        self.cfg = dict(base=str(self.base), equipo='doble', commit='candidato', native_sha256=None,
                        archivos={n: dict(antes=inst.sha(self.base / 'codigo' / n),
                                          despues=inst.sha(self.rev / 'candidato' / n), modo=0o644)
                                  for n in ['a.py', 'b.py']})

    def test_instala_y_revierte_conservando_copias(self):
        inst.respaldar(self.cfg, self.rev)
        inst.instalar(self.cfg, self.rev)
        self.assertEqual((self.base / 'codigo/a.py').read_bytes(), b'despues\n')
        inst.revertir(self.cfg, self.rev)
        self.assertEqual((self.base / 'codigo/a.py').read_bytes(), b'antes\n')
        self.assertEqual((self.base / 'codigo/VERSION').read_bytes(), b'anterior\n')
        self.assertFalse((self.base / 'codigo/b.py').exists())
        self.assertEqual((self.rev / 'retirados/b.py').read_bytes(), b'nuevo\n')

    def test_candidato_corrupto_no_toca_instalacion(self):
        (self.rev / 'candidato/a.py').write_bytes(b'corrupto')
        with self.assertRaises(ValueError): inst.respaldar(self.cfg, self.rev)
        self.assertEqual((self.base / 'codigo/a.py').read_bytes(), b'antes\n')
        self.assertFalse((self.rev / 'respaldo').exists())

    def test_cambio_ajeno_bloquea_reversion(self):
        inst.respaldar(self.cfg, self.rev); inst.instalar(self.cfg, self.rev)
        (self.base / 'codigo/a.py').write_bytes(b'otro autor')
        with self.assertRaises(ValueError): inst.revertir(self.cfg, self.rev)
        self.assertEqual((self.base / 'codigo/a.py').read_bytes(), b'otro autor')

    def test_fallo_parcial_se_puede_revertir(self):
        inst.respaldar(self.cfg, self.rev)
        real = inst.os.replace
        def fallar(src, dst):
            if str(dst).endswith('b.py'): raise OSError('fallo simulado')
            return real(src, dst)
        with patch.object(inst.os, 'replace', fallar):
            with self.assertRaises(OSError): inst.instalar(self.cfg, self.rev)
        inst.revertir(self.cfg, self.rev)
        self.assertEqual((self.base / 'codigo/a.py').read_bytes(), b'antes\n')
        self.assertTrue((self.base / 'codigo/b.py.candidato-nuevo').exists())

    def test_biblioteca_no_se_elimina(self):
        p = self.base / 'codigo/operacion'; p.mkdir()
        (p / 'libcf_reloj.so').write_bytes(b'binario conservado')
        inst.respaldar(self.cfg, self.rev); inst.instalar(self.cfg, self.rev)
        self.assertEqual((p / 'libcf_reloj.so').read_bytes(), b'binario conservado')

    def test_fuente_nativa_distinta_rechazada(self):
        p = self.base / 'codigo/operacion'; p.mkdir()
        (p / 'libcf_reloj.so').write_bytes(b'binario')
        self.cfg['native_sha256'] = inst.sha(p / 'libcf_reloj.so')
        self.cfg['archivos']['operacion/adquirir_reloj.c'] = {'antes': 'viejo', 'despues': 'nuevo'}
        with self.assertRaises(ValueError): inst.respaldar(self.cfg, self.rev)

    def test_ruta_fuera_rechazada(self):
        with self.assertRaises(ValueError): inst.ruta(self.base, '../fuera')


if __name__ == '__main__':
    unittest.main()
