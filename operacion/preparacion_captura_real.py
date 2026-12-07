"""Una preparación separada: 30 s de captura, tres DNS identificados, sin NTP/C10."""
import argparse,json,subprocess,time,sys,shlex,hashlib
from pathlib import Path
FILTER='udp port 53 and host 10.10.20.20 and host 10.10.10.20'

def guardar(p,x):
 with p.open('x') as f:json.dump(x,f,indent=2)

def ejecutar(base):
 base=Path(base);base.mkdir(exist_ok=False)
 # No consumir la captura si falta el permiso/interfaz. Ningun plan acotado se abre.
 checks={}
 for role,host,cmd in [('sensor','sensor1','sudo -n /usr/local/sbin/cf-preparacion-captura comprobar'),('dc1','dcadmin@10.10.10.20','sudo -n tcpdump -D && sudo -n tcpdump --immediate-mode -i ens224 -ddd '+shlex.quote(FILTER))]:
  r=subprocess.run(['ssh','-n',host,cmd],capture_output=True,text=True,timeout=8)
  checks[role]=dict(rc=r.returncode,stdout=r.stdout,stderr=r.stderr)
 guardar(base/'precondiciones.json',checks)
 if checks['sensor']['rc'] or checks['dc1']['rc'] or 'ens224' not in checks['dc1']['stdout']:
  guardar(base/'no-iniciada.json',dict(motivo='permisos_o_interfaz',intento=False));return 3
 t0=int(time.time())+15
 plan=dict(tipo='preparacion_captura_separada',t0=t0,captura_s=[0,30],dns_s=[10,12,14],fin_total_s=40,
           dns_ids=[48000,48001,48002],filtro=FILTER,interfaces={'sensor':'ens37','dc1':'ens224'},
           aceptacion=['tres peticiones y respuestas identificadas en ambas referencias','PCAP estructuralmente integro y con paquetes','cero descartes y contadores concordantes','procesos terminados'],
           intervalo_evaluado_acotada=None,reintentos=0,perfiles=False,ntp=False,continuacion=False)
 guardar(base/'plan.json',plan)
 ps={};files=[];result={'aprobada':False}
 try:
  for role,host,cmd in [('sensor','sensor1',['sudo','-n','/usr/local/sbin/cf-preparacion-captura','capturar','30']),('dc1','dcadmin@10.10.10.20',['sudo','-n','timeout','--signal=INT','--kill-after=2','30','tcpdump','--immediate-mode','-i','ens224','-n','-s','0','-U','-w','-',FILTER])]:
   script='import time,subprocess,sys; t='+str(t0)+'; time.sleep(max(0,t-time.time())); sys.exit(subprocess.call('+repr(cmd)+'))'
   out=(base/(role+'.pcap')).open('xb');err=(base/(role+'.log')).open('x');files.extend([out,err])
   ps[role]=subprocess.Popen(['ssh',host,'python3 -'],stdin=subprocess.PIPE,stdout=out,stderr=err)
   ps[role].stdin.write(script.encode());ps[role].stdin.close()
  script=r'''import socket,struct,time,json
t0=T0
for i,offset in enumerate([10,12,14]):
 r={'id':48000+i,'previsto':t0+offset,'uso':'PREPARACION_EXCLUIDA_DE_C10'}
 try:
  time.sleep(max(0,t0+offset-time.time()))
  if time.time()>t0+offset+.05:raise RuntimeError('slot_perdido')
  q=struct.pack('!HHHHHH',48000+i,256,1,0,0,0)+b'\x06portal\x05cf-v2\x03lab\0'+struct.pack('!HH',1,1)
  with socket.socket(socket.AF_INET,socket.SOCK_DGRAM) as s:
   s.bind(('10.10.20.20',0));s.settimeout(.8);r['puerto']=s.getsockname()[1];r['inicio']=time.time();s.sendto(q,('10.10.10.20',53));answer,peer=s.recvfrom(4096)
   r.update(consulta_hex=q.hex(),respuesta_hex=answer.hex(),fin=time.time())
   if peer!=('10.10.10.20',53) or answer[:2]!=q[:2] or not answer[2]&128 or answer[3]&15:raise ValueError('respuesta_invalida')
 except Exception as e:r['error']=type(e).__name__+':'+str(e)
 print(json.dumps(r),flush=True)
 if 'error' in r:break
'''.replace('T0',str(t0))
  with (base/'consultas.jsonl').open('x') as f,(base/'clientes.log').open('x') as e:
   rc=subprocess.run(['ssh','clientes','python3 -'],input=script,text=True,stdout=f,stderr=e,timeout=max(.01,t0+18-time.time())).returncode
  for role,p in ps.items():p.wait(timeout=max(.01,t0+35-time.time()))
  for f in files:f.flush()
  from integridad_captura import cerrar_manifiesto
  rows=[json.loads(x) for x in (base/'consultas.jsonl').read_text().splitlines()]
  from contraste_dns import pcap
  valid=rc==0 and len(rows)==3 and all('error' not in x for x in rows)
  for role,p in ps.items():
   m=cerrar_manifiesto(base/(role+'.pcap'),base/(role+'.log'),t0,time.time(),p.returncode,False,True)
   frames=[raw for _,raw,_ in pcap(base/(role+'.pcap'))]
   # Sufijo de payload exacto; el lector operativo verifica PCAP Ethernet.
   m['intercambios_identificados']=[dict(id=r['id'],consulta=sum(x.endswith(bytes.fromhex(r['consulta_hex'])) for x in frames),respuesta=sum(x.endswith(bytes.fromhex(r['respuesta_hex'])) for x in frames)) for r in rows if 'respuesta_hex' in r]
   m['preparacion_ok']=m['ok'] and len(m['intercambios_identificados'])==3 and all(x['consulta']>=1 and x['respuesta']>=1 for x in m['intercambios_identificados'])
   guardar(base/(role+'-manifiesto.json'),m);valid=valid and m['preparacion_ok']
  result['aprobada']=bool(valid)
 except Exception as exc:result['error']=type(exc).__name__+':'+str(exc)
 finally:
  # timeout remoto limita independientemente ambas capturas a 30+2 segundos.
  for role,p in ps.items():
   try:p.wait(timeout=max(.01,t0+38-time.time()))
   except subprocess.TimeoutExpired:result['aprobada']=False;result['parada_no_verificada']=role
  for f in files:f.close()
  from integridad_captura import cerrar_manifiesto
  for role,p in ps.items():
   dest=base/(role+'-manifiesto.json')
   if not dest.exists():
    guardar(dest,cerrar_manifiesto(base/(role+'.pcap'),base/(role+'.log'),t0,time.time(),p.poll(),True,p.poll() is not None,result.get('error')))
  if time.time()>t0+40:result['aprobada']=False;result['fuera_plazo']=True
  result.update(fin_epoch=time.time(),sin_continuacion=True)
  guardar(base/'resultado.json',result)
 return 0 if result['aprobada'] else 3

if __name__=='__main__':
 sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'captura'))
 a=argparse.ArgumentParser();a.add_argument('directorio');args=a.parse_args();raise SystemExit(ejecutar(args.directorio))
