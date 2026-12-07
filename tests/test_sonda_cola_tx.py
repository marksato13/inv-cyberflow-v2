"""Regresiones de cola real de sonda con IO doble; sin red."""
import sys,unittest,socket
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'operacion'))
import sondar_ntp_kernel as s
import diagnostico_ntp as d
IP='10.10.10.1';NS=1796617560000000000
class Socket:
 def __init__(self):self.tx=[];self.sent=[];self.timeout=.8;self.rx_mode='normal';self.old=None
 def __enter__(self):return self
 def __exit__(self,*a):pass
 def setsockopt(self,*a):pass
 def gettimeout(self):return self.timeout
 def settimeout(self,t):self.timeout=t
 def setblocking(self,b):pass
 def sendto(self,p,a):
  self.p=bytes(p);self.sent.append(self.p)
  if self.rx_mode!='pending':self.tx.append((self.p,self.ns+100000,0,()))
  return len(p)
 def recvmsg(self,*args):
  if len(args)>2:
   if self.tx:return self.tx.pop(0)
   raise BlockingIOError()
  if self.rx_mode in ('timeout','pending'):raise TimeoutError('timed out')
  q=bytearray(48);q[0]=0x24;q[1]=2;q[12:16]=b'ABCD';q[24:32]=self.p[40:48]
  q[32:40]=s.ntp_sello(self.ns+200000);q[40:48]=s.ntp_sello(self.ns+210000)
  if self.rx_mode=='late':q[24:32]=self.old[40:48]
  if self.rx_mode=='rate':q[0]=0xe4;q[1]=0;q[12:16]=b'RATE'
  return bytes(q),self.ns+300000,0,(IP,123)
class ColaTX(unittest.TestCase):
 def setUp(self):
  for ctx in [patch.object(s,'kernel_sello',side_effect=lambda x:x),patch.object(s.time,'sleep'),patch.object(s.socket,'MSG_ERRQUEUE',8192,create=True),patch.object(s.socket,'MSG_DONTWAIT',64,create=True)]:ctx.start();self.addCleanup(ctx.stop)
 def consulta(self,so,i):
  so.ns=NS+i*4000000000
  vals=iter([[so.ns,so.ns,so.ns+100],[so.ns+400000,so.ns+400000,so.ns+400100]])
  try:return s.una(so,IP,i,lambda:next(vals),d.MODO)
  except s.Rechazo as e:return {**e.evidencia,'error':str(e)}
 def test_timeout_marca_pendiente_siguiente(self):
  so=Socket();so.rx_mode='pending';a=self.consulta(so,0)
  self.assertIn('error',a);self.assertNotIn('adquisicion_fin_ns',a)
  so.tx.append((so.p,NS+100000,0,()));so.rx_mode='normal';b=self.consulta(so,1)
  self.assertNotIn('error',b);self.assertEqual(len(b['cola_tx']),2)
  self.assertFalse(b['cola_tx'][0]['consulta_actual']);self.assertTrue(b['cola_tx'][1]['consulta_actual'])
  self.assertEqual(b['tx_kernel_ns'],NS+4000100000)
 def test_timeout_conserva_tx_sin_rx(self):
  so=Socket();so.rx_mode='timeout';a=self.consulta(so,0)
  self.assertIn('error',a);self.assertEqual(a['tx_kernel_ns'],NS+100000)
  self.assertNotIn('rx_kernel_ns',a);self.assertNotIn('adquisicion_fin_ns',a)
 def test_respuesta_tardia_no_reasignada(self):
  so=Socket();so.rx_mode='timeout';self.consulta(so,0);so.old=so.p;so.rx_mode='late';r=self.consulta(so,1)
  self.assertIn('originate_no_coincide',r['error']);self.assertEqual(r['asociacion_tx'],'unica_por_peticion')
  self.assertEqual(bytes.fromhex(r['respuesta_hex'])[24:32],so.old[40:48])
 def test_rate_con_tx_correcto_sigue_rechazado(self):
  so=Socket();so.rx_mode='rate';r=self.consulta(so,0)
  self.assertIn('protocolo_version_modo_leap_stratum',r['error']);self.assertEqual(r['asociacion_tx'],'unica_por_peticion')
  self.assertEqual(bytes.fromhex(r['respuesta_hex'])[12:16],b'RATE')
 def test_dos_marcas_misma_peticion_ambiguas(self):
  so=Socket();p=bytearray(48);p[0]=0x23;p[40:48]=s.ntp_sello(NS);so.tx.append((bytes(p),NS+90000,0,()))
  r=self.consulta(so,0);self.assertEqual(r['asociacion_tx'],'ambigua');self.assertIsNone(r['tx_kernel_ns']);self.assertEqual(len(r['cola_tx']),2);self.assertIn('error',r)
 def test_no_asociada_se_conserva(self):
  so=Socket();so.tx.append((b'x'*48,NS-10,0,()));r=self.consulta(so,0)
  self.assertNotIn('error',r);self.assertEqual(r['cola_tx'][0]['paquete_tx_hex'],(b'x'*48).hex())
 def test_truncada_rechazada(self):
  so=Socket();original=so.sendto
  def enviar(p,a):
   n=original(p,a);x=so.tx.pop();so.tx.append((x[0],x[1],socket.MSG_CTRUNC,x[3]));return n
  so.sendto=enviar;r=self.consulta(so,0);self.assertEqual(r['asociacion_tx'],'truncada');self.assertIn('error',r)
 def test_cola_no_agotada_rechazada(self):
  so=Socket();so.tx=[(b'x'*48,NS-1,0,())]*50;r=self.consulta(so,0)
  self.assertEqual(r['asociacion_tx'],'cola_no_agotada');self.assertEqual(len(r['cola_tx']),50);self.assertIn('error',r)
 def test_ausente_no_toma_marca_antigua(self):
  so=Socket();so.tx=[(b'x'*48,NS-1,0,())];so.sendto=lambda p,a:len(p);so.p=bytes(48)
  r=self.consulta(so,0);self.assertEqual(r['asociacion_tx'],'ausente');self.assertIsNone(r['tx_kernel_ns'])
 def test_restaurar_timeout_configurado(self):
  so=Socket();so.timeout=.125;self.consulta(so,0);self.assertEqual(so.timeout,.125)
 def test_RATE_detiene_envios_y_conserva_denominador(self):
  so=Socket();so.rx_mode='rate';original=s.una
  def adquirir(so,ip,i,regla):
   so.ns=NS+i*4000000000
   vals=iter([[so.ns,so.ns,so.ns+100],[so.ns+400000,so.ns+400000,so.ns+400100]])
   return original(so,ip,i,lambda:next(vals),regla)
  with patch.object(s.socket,'gethostbyname',return_value=IP),patch.object(s.socket,'socket',return_value=so),patch.object(s,'una',side_effect=adquirir):
   r=s.medir(IP,8,4,.8,regla=d.MODO)
  self.assertEqual(len(so.sent),1);self.assertEqual(len(r['muestras']),8);self.assertEqual(r['validas'],0)
  self.assertEqual([m['i'] for m in r['muestras']],list(range(8)))
  self.assertTrue(all(m['error']=='no_adquirida_tras_RATE' and m['adquirida'] is False for m in r['muestras'][1:]))
  self.assertTrue(all('tx_kernel_ns' not in m and 'respuesta_hex' not in m for m in r['muestras'][1:]))
  self.assertEqual(d.auditar(r,r,{'estado':'valido'},'vip_mismo_reloj')['estado'],'indeterminado')
if __name__=='__main__':unittest.main()
