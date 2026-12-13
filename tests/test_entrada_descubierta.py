import sys,tempfile,json,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'captura'))
import copias_espejo as c
class EntradaVacia(unittest.TestCase):
 def test_nombre_no_reconocido_no_aprueba_cero_tramas(self):
  with tempfile.TemporaryDirectory() as d:
   p=Path(d);(p/'live-tecnico.pcap.gz').write_bytes(b'no es pcap')
   r=c.analizar(p)
   self.assertFalse(r['entrada_completa'])
   self.assertTrue(any(x['tipo']=='sin_pcap_descubiertos' for x in r['integridad_entrada']['problemas']))
