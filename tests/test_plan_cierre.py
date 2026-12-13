import unittest,tempfile,json,hashlib
from pathlib import Path
from unittest.mock import patch
import sys,os
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'operacion'))
import plan_cierre as p

class Contrato(unittest.TestCase):
 def plan(self):
  return dict(cierre=dict(raiz='/tecnico/cuota',imagen='/tecnico/imagen.ext4',montaje_reserva='/tecnico',cuota_agregada_fs=True,cuota_bytes=67108864,imagen_bytes=67108864,reserva_bytes=1,concurrencia=1,plazo_s=1800,ram_kib=4000000))
 def test_preserva_limites(self):
  self.assertEqual(p.contrato(self.plan())['ram_kib'],4000000)
  for campo,valor in [('concurrencia',2),('plazo_s',1801),('ram_kib',1048576),('cuota_agregada_fs',False)]:
   x=self.plan();x['cierre'][campo]=valor
   with self.assertRaises(ValueError):p.contrato(x)
 def test_no_acepta_cuota_sin_financiar(self):
  x=self.plan();x['cierre']['cuota_bytes']+=1
  with self.assertRaises(ValueError):p.contrato(x)
 def test_sin_montaje_no_hay_retorno_a_raiz(self):
  with patch.object(p.os.path,'ismount',return_value=False):
   with self.assertRaisesRegex(ValueError,'no_montada'):p.comprobar(p.contrato(self.plan()))
 def test_close_usa_contrato_y_cuota_agregada(self):
  # Contrato de llamada; el ensayo Linux dedicado comprueba el backend real.
  r=Path(__file__).resolve().parents[1]
  s=(r/'operacion/cerrar_v2.sh').read_text()
  self.assertEqual(s.count('cotejo_acotado.py \\$CUOTA_ARGS --raiz'),2)
  self.assertIn('--comprobar-montaje --shell',s)
