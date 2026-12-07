"""Regresiones operativas: adquisición, diario, captura y puerta de veto."""
import json,sys,tempfile,unittest,struct
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'operacion'))
from test_sonda_cola_tx import Socket,NS,IP
import sondar_ntp_kernel as k
import sonda_absoluta as sa
import calendario_acotado as cal
import integridad_captura as ic
import comprobacion_acotada as ar
import trabajador_acotada as trabajador
from test_acotada_absoluta import plan

class Persistencia(unittest.TestCase):
 def setUp(self):
  for p in [patch.object(k,'kernel_sello',side_effect=lambda x:x),patch.object(k.socket,'MSG_ERRQUEUE',8192,create=True),patch.object(k.socket,'MSG_DONTWAIT',64,create=True)]:p.start();self.addCleanup(p.stop)
 def consulta(self,so,adquirir=None):
  so.ns=NS;vals=iter([[NS,NS,NS+100],[NS+400000,NS+400000,NS+400100]])
  return k.una(so,IP,0,adquirir or (lambda:next(vals)),cal.REGLA)
 def test_tx_none_contrato_peticion_marca_y_ambiguedad(self):
  for modo in ('normal','sin_marca','ambigua','ajena'):
   with self.subTest(modo=modo):
    so=Socket();orig=so.sendto
    def send(p,a):
     n=orig(p,a);x=so.tx.pop();item=(b'ajena' if modo=='ajena' else x[0],None if modo=='sin_marca' else x[1],x[2],None);so.tx.append(item)
     if modo=='ambigua':so.tx.append(item)
     return n
    so.sendto=send
    if modo=='normal':r=self.consulta(so);self.assertEqual(r['asociacion_tx'],'unica_por_peticion')
    else:
     with self.assertRaises(k.Rechazo) as e:self.consulta(so)
     r=e.exception.evidencia
    self.assertIsNone(r['cola_tx'][0]['origen'])
 def test_timeout_conserva_tx(self):
  so=Socket();so.rx_mode='timeout'
  with self.assertRaises(k.Rechazo) as e:self.consulta(so)
  self.assertEqual(e.exception.evidencia['tx_kernel_ns'],NS+100000)
  self.assertEqual(e.exception.evidencia['error_tipo'],'TimeoutError')
 def test_excepcion_despues_rx_conserva_respuesta_y_cola(self):
  so=Socket();calls=[]
  def adquirir():
   if calls:raise TypeError('despues_rx')
   calls.append(1);return [NS,NS,NS+100]
  with self.assertRaises(k.Rechazo) as e:self.consulta(so,adquirir)
  r=e.exception.evidencia;self.assertIn('respuesta_hex',r);self.assertIn('cola_tx',r);self.assertEqual(r['error_tipo'],'TypeError')
 def test_diario_no_pierde_consulta_anterior_por_excepcion(self):
  class S(Socket):
   def bind(self,a):self.bound=(a[0],34567)
   def getsockname(self):return self.bound
  t=[1000.];clock=cal.Reloj(lambda:t[0],lambda:t[0],lambda dt:t.__setitem__(0,t[0]+dt))
  with tempfile.TemporaryDirectory() as td,patch.object(k,'una',side_effect=[{'i':0,'prueba':'primera'},k.Rechazo('inesperada',{'respuesta_hex':'abcd','error_tipo':'TypeError'})]):
   path=Path(td)/'consulta.jsonl';r=sa.medir(IP,'10.10.10.46',1000,path,clock,lambda *a:S())
   rows=[json.loads(x) for x in path.read_text().splitlines()]
   self.assertEqual(len(rows),8);self.assertEqual(rows[0]['prueba'],'primera');self.assertEqual(rows[1]['respuesta_hex'],'abcd');self.assertEqual(r['validas'],1)
 def test_aborto_paquete_cabecera_y_manifiesto_incompleto(self):
  with tempfile.TemporaryDirectory() as td:
   b=Path(td);p=b/'a.pcap';log=b/'a.log'
   header=struct.pack('<IHHIIII',0xa1b2c3d4,2,4,0,0,65535,1)
   packet=struct.pack('<IIII',1000,0,4,4)+b'ABCD'
   p.write_bytes(header+packet);log.write_text('1 packets captured\n0 packets dropped by kernel\n')
   m=ic.cerrar_manifiesto(p,log,999,1001,0,True,True)
   self.assertFalse(m['ok']);self.assertEqual(m['pcap_inspeccion']['paquetes'],1);self.assertEqual(p.read_bytes(),header+packet)
   self.assertFalse(ic.manifiesto_valido({'ok':True},p));self.assertFalse(ic.manifiesto_valido(m,p))
   p.write_bytes(header);m=ic.cerrar_manifiesto(p,log,999,1001,0,False,True);self.assertFalse(m['ok'])
   ar.guardar(b/'plan.json',plan());ar.guardar(b/'fallo.json',{'motivo':'captura_no_integra'});self.assertFalse(ar.comprobar(b,1048,lambda _:True)['ok'])
 def test_trabajador_aborta_tras_primer_paquete_y_escribe_manifiesto(self):
  handlers={};t=[1008.];events=[]
  with tempfile.TemporaryDirectory() as td:
   b=Path(td)
   class P:
    pid=123
    done=False
    def poll(self):return 0 if self.done else None
    def wait(self,timeout):events.append('wait');self.done=True;return 0
   proc=P()
   def pop(cmd,stdout,stderr):
    (b/'captura_dc1.pcap').write_bytes(struct.pack('<IHHIIII',0xa1b2c3d4,2,4,0,0,65535,1)+struct.pack('<IIII',1008,0,4,4)+b'ABCD')
    stderr.write('1 packets captured\n0 packets dropped by kernel\n');stderr.flush();return proc
   def sig(n,h):old=handlers.get(n);handlers[n]=h;return old
   def sleep(dt):t[0]+=dt;handlers[trabajador.signal.SIGTERM](15,None)
   with patch.object(trabajador.signal,'SIGHUP',1,create=True),patch.object(trabajador.signal,'SIGALRM',14,create=True),patch.object(trabajador.signal,'signal',side_effect=sig),patch.object(trabajador.time,'time',side_effect=lambda:t[0]),patch.object(trabajador.time,'sleep',side_effect=sleep),patch.object(trabajador,'ticks',return_value='inicio'),patch.object(trabajador.subprocess,'Popen',side_effect=pop),patch.object(trabajador.subprocess,'run',side_effect=lambda *a,**kw:events.append('stop')):
    rc=trabajador.ejecutar_captura(b,'captura_dc1','ens224',1000)
   m=json.loads((b/'captura_dc1-manifiesto.json').read_text());self.assertEqual(rc,3);self.assertEqual(events,['stop','wait']);self.assertTrue(m['terminado']);self.assertTrue(m['parcial']);self.assertEqual(m['pcap_inspeccion']['paquetes'],1)
 def test_preparacion_sin_permiso_no_arranca(self):
  import preparacion_captura_real as prep
  from unittest.mock import Mock
  with tempfile.TemporaryDirectory() as td,patch.object(prep.subprocess,'run',return_value=Mock(returncode=1,stdout='',stderr='sin permiso')),patch.object(prep.subprocess,'Popen') as pop:
   b=Path(td)/'unica';self.assertEqual(prep.ejecutar(b),3);pop.assert_not_called();self.assertFalse((b/'plan.json').exists())
 def test_auxiliar_preparacion_separado_sin_rearmar_historico(self):
  import cf_preparacion_captura as h
  import cf_captura_acotada as old
  self.assertNotEqual(h.STATE,old.STATE);self.assertEqual(h.MAX,30)
  self.assertIn('--immediate-mode',h.comando(30))
  with self.assertRaises(ValueError):h.comando(30.01)
if __name__=='__main__':unittest.main()
