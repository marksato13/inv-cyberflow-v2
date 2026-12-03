import importlib.util,unittest
from unittest.mock import patch
from pathlib import Path
p=Path(__file__).resolve().parents[1]/'operacion/sondar_ntp_kernel.py'
s=importlib.util.spec_from_file_location('sonda',p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m)
class AdquisicionSonda(unittest.TestCase):
 def test_pausa_entre_extremos_conserva_comparacion(self):
  r=m.comparar_adquisiciones((0,1000000,100),(1000000000,1001000000,1000000100))
  self.assertEqual(r['estado'],'valida')
 def test_bracket_lento_es_insuficiente(self):
  self.assertEqual(m.comparar_adquisiciones((0,1000000,60000),(1000000000,1001000000,1000000100))['estado'],'insuficiente')
 def test_salto_demostrado_prevalece(self):
  self.assertEqual(m.comparar_adquisiciones((0,1000000,60000),(1000000000,1002000000,1000000100))['estado'],'discontinuidad_demostrada')
 def test_error_conserva_marcas(self):
  class Socket:
   def sendto(self,*args): raise OSError('fallo simulado')
  with self.assertRaises(m.Rechazo) as ctx:
   m.una(Socket(),'127.0.0.1',0,lambda:(1,1000000000,2))
  self.assertEqual(ctx.exception.evidencia['adquisicion_inicio_ns'],[1,1000000000,2])
 def test_respuesta_invalida_conserva_bytes_y_kernel(self):
  class Socket:
   def sendto(self,*args): pass
   def recvmsg(self,*args): return (b'bad',[],0,('127.0.0.1',123))
   def setblocking(self,*args): pass
   def settimeout(self,*args): pass
  old=m.kernel_sello;m.kernel_sello=lambda anc:1000000050
  try:
   valores=iter([(0,1000000000,100),(1000000,1001000000,1000100)])
   with patch.object(m.socket,'MSG_DONTWAIT',64,create=True), patch.object(m.socket,'MSG_ERRQUEUE',8192,create=True):
    with self.assertRaises(m.Rechazo) as ctx:m.una(Socket(),'127.0.0.1',0,lambda:next(valores))
   self.assertEqual(ctx.exception.evidencia['respuesta_hex'],b'bad'.hex())
   self.assertEqual(ctx.exception.evidencia['tx_kernel_ns'],1000000050)
  finally:m.kernel_sello=old
