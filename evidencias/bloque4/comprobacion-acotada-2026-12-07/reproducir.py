"""Reproduccion offline: no abre sockets ni inicia procesos del laboratorio."""
from pathlib import Path
import hashlib,json,sys,tempfile,struct
P=Path(__file__).resolve().parent
R=next(x for x in P.parents if (x/'operacion/sondar_ntp_kernel.py').exists())
sys.path.insert(0,str(R/'operacion'))
import sondar_ntp_kernel as k
import comprobacion_acotada as c
# El doble no usa sistema de sockets. Windows carece de constantes Linux;
# estos valores solo permiten invocar el doble, no representan adquisicion.
for nombre,valor in [('MSG_ERRQUEUE',8192),('MSG_DONTWAIT',64)]:
 if not hasattr(k.socket,nombre):setattr(k.socket,nombre,valor)
plan=json.loads((P/'plan.json').read_text());result=json.loads((P/'resultado.json').read_text());fallo=json.loads((P/'fallo.json').read_text())
assert hashlib.sha256((R/'operacion/sondar_ntp_kernel.py').read_bytes()).hexdigest()==plan['hashes']['sondar_ntp_kernel.py']
class Cola:
 def gettimeout(self):return .8
 def setblocking(self,x):pass
 def settimeout(self,x):pass
 def recvmsg(self,*args):return b'consulta',[],0,None
try:k.recoger_tx(Cola(),b'consulta',{})
except TypeError as e:assert str(e)=="'NoneType' object is not iterable"
else:raise AssertionError('no reproduce TypeError')
class Proceso:
 def poll(self):return 1
ps=c.Procesos(P,plan);ps.ps={'ntp_dc1':Proceso()}
try:ps.comprobar(fallo['epoch']-plan['t0'])
except RuntimeError as e:assert str(e)==fallo['motivo']==result['error']
else:raise AssertionError('no veto de proceso')
with tempfile.TemporaryDirectory() as d:
 b=Path(d)
 for n in ['plan.json','control.json','fallo.json']:(b/n).write_bytes((P/n).read_bytes())
 decision=c.comprobar(b,fallo['epoch'],lambda _:True)
 assert decision['ok'] is False and decision['motivo']==fallo['motivo']
for name in ['captura_sensor.pcap','captura_dc1.pcap']:
 raw=(P/name).read_bytes();assert len(raw)==24 and raw[:4] in [b'\xd4\xc3\xb2\xa1',b'\xa1\xb2\xc3\xd4',b'\x4d\x3c\xb2\xa1']
assert len(json.loads((P/'anclas-saneadas.json').read_text()))==1
assert result['aprobada'] is False and result['parada']['ok'] is True
duracion_extremos=result['fin_epoch']-result['inicio_epoch']
assert 0<=duracion_extremos<240
assert result['duracion_monotonic_s']<240
for line in (P/'SHA256SUMS').read_text().splitlines():
 h,n=line.split('  ',1);assert hashlib.sha256((P/n).read_bytes()).hexdigest()==h,n
print(json.dumps(dict(dictamen='no_aprobada',causa=result['error'],reproduccion_TypeError=True,puerta_operativa=False,duracion_extremos_recalculada_s=duracion_extremos,duracion_wall_registrada_s=result['duracion_wall_s'],diferencia_lecturas_fin_s=result['duracion_wall_s']-duracion_extremos,paquetes_persistidos=0,anclas_registradas=1,c10='no_calculable',parada='cotejada_no_repetida'),indent=2))
