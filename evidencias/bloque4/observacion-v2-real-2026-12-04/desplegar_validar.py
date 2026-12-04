import subprocess,json,tarfile,hashlib,datetime,shutil,time,sys,os
from pathlib import Path
ID='OBS-V2-20261204-R1'
base=Path('/home/gadmin/cyberflow-v2/diagnostico-c10')/ID
base.mkdir(exist_ok=False)
manifest=json.loads(Path('/tmp/cf-obs-v2-manifiesto.json').read_text())
stage=base/'nuevo';stage.mkdir()
with tarfile.open('/tmp/cf-obs-v2-paquete.tar') as t:t.extractall(stage,filter='data')
hosts=[('bastion',None,'/home/gadmin/cyberflow-v2'),('sensor','sensor1','/home/m4rk/cyberflow-v2'),('dc1','dcadmin@10.10.10.20','/home/dcadmin/cyberflow-v2')]
def save(n,d):
 with (base/n).open('x') as f:json.dump(d,f,indent=2)
def run(cmd,timeout=90):
 r=subprocess.run(cmd,text=True,capture_output=True,timeout=timeout)
 with (base/'comandos.jsonl').open('a') as f:f.write(json.dumps(dict(epoch=time.time(),cmd=cmd,rc=r.returncode,stdout=r.stdout,stderr=r.stderr))+'\n')
 if r.returncode:raise RuntimeError('rc='+str(r.returncode)+' '+repr(cmd))
 return r.stdout
def remote(host,cmd):return run(['bash','-c',cmd] if host is None else ['ssh','-n','-o','BatchMode=yes','-o','ConnectTimeout=8',host,cmd])
save('plan-despliegue.json',dict(commit='22fd7618a85a462e4e007c93d2384adcab4d500b',codigo='b7a6ecb',regla='observacion_intervalos_v2',limite_bracket_ns=50000,max_gap_s=1.2,ppm=100,duracion_s=600,reintentos=0,cotas_causales=None,utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),manifest=manifest))
procesos=[];handles=[]
try:
 run(['bash','/home/gadmin/cyberflow-v2/codigo/operacion/comprobar_parado.sh'])
 # Inspect every target before any replacement; preserve unexpected files.
 for nombre,host,root in hosts:
  op=root+'/codigo/operacion'
  for n,h in manifest.items():
   assert hashlib.sha256((stage/n).read_bytes()).hexdigest()==h['nuevo']
   salida=remote(host,'if test -f '+op+'/'+n+'; then sha256sum '+op+'/'+n+'; else echo AUSENTE; fi').split()[0]
   if salida!='AUSENTE' and salida not in (h['anterior'],h['nuevo']):raise RuntimeError('hash inesperado '+nombre+'/'+n+': '+salida)
  if host:
   lib=remote(host,'sha256sum '+op+'/libcf_reloj.so').split()[0]
   if lib!='c973bec4bcaaec56a7124c90df714f6253d7d0350835e75d255dbfe49b60259f':raise RuntimeError('biblioteca inesperada '+nombre)
 for nombre,host,root in hosts:
  op=root+'/codigo/operacion';backup=root+'/respaldos/'+ID
  remote(host,'mkdir '+backup+' && tar -czf '+backup+'/operacion-antes.tar.gz -C '+op+' . && sha256sum '+backup+'/operacion-antes.tar.gz')
 for nombre,host,root in hosts:
  op=root+'/codigo/operacion'
  for n in manifest:
   if host:run(['scp',str(stage/n),host+':'+op+'/'+n])
   else:shutil.copy2(stage/n,op+'/'+n)
  hashes=remote(host,'cd '+op+' && sha256sum '+' '.join(manifest))
  for l in hashes.splitlines():
   h,n=l.split();assert manifest[n]['nuevo']==h
  remote(host,'python3 -m compileall -q '+op)
  if host:remote(host,'python3 '+op+'/preflight_nativo.py')
 save('despliegue-completo.json',dict(epoch=time.time(),manifest=manifest))
 # Register measured interval before processes; no generator and no NTP batches.
 desde=int(time.time())+20;hasta=desde+600
 save('plan-600-previo.json',dict(desde_epoch=desde,hasta_epoch=hasta,duracion_s=600,regla='observacion_intervalos_v2',adquirente='nativo',limite_bracket_ns=50000,max_gap_s=1.2,ppm=100,aceptacion='ambos cierres completos; sin fallos/insuficiencias ni dependencias pendientes',generadores=False,reintentos=0,epoch_registro=time.time()))
 for nombre,host,root in hosts[1:]:
  op=root+'/codigo/operacion';rec=root+'/'+ID+'-recursos.json'
  cmd=['ssh','-n','-o','BatchMode=yes',host,'python3 '+op+'/medir_recursos_reloj.py '+rec+' python3 '+op+'/vigilar_reloj_c10.py - --desde-epoch '+str(desde)+' --hasta-epoch '+str(hasta)+' --adquirente nativo --regla observacion_intervalos_v2']
  out=(base/('vigilante-'+nombre+'.jsonl')).open('x');err=(base/('vigilante-'+nombre+'.stderr.txt')).open('x');handles += [out,err]
  procesos.append((nombre,subprocess.Popen(cmd,stdin=subprocess.DEVNULL,stdout=out,stderr=err)))
 save('procesos-600.json',{n:p.pid for n,p in procesos})
 sys.path.insert(0,str(Path('/home/gadmin/cyberflow-v2/codigo/operacion')))
 import observacion_intervalos as obs
 inicio=time.monotonic()
 while any(p.poll() is None for _,p in procesos):
  for n,p in procesos:
   if p.poll() not in (None,0):raise RuntimeError('vigilante rc='+str(p.returncode)+' '+n)
   ruta=base/('vigilante-'+n+'.jsonl')
   if time.monotonic()-inicio>3 and p.poll() is None:
    resultado=obs.comprobar_archivo(ruta,time.time())
    if not resultado['ok']:
     save('alerta-'+n+'.json',resultado);raise RuntimeError('vigilante no conforme '+n)
  if time.time()>hasta+15:raise RuntimeError('plazo cierre 600 vencido')
  time.sleep(.2)
 resultados={}
 for n,p in procesos:
  with (base/('vigilante-'+n+'.jsonl')).open() as f:resultados[n]=obs.auditar((json.loads(l) for l in f),desde,hasta,True)
 save('dictamen-600.json',dict(estado='aprobada' if all(x['ok'] for x in resultados.values()) else 'no_aprobada',resultados=resultados))
 if not all(x['ok'] for x in resultados.values()):raise RuntimeError('auditoria final 600 no aprobada')
except Exception as exc:
 save('fallo.json',dict(error=str(exc),epoch=time.time(),secuencia_detenida=True))
 print('DETENIDO '+str(exc),flush=True)
finally:
 for n,p in procesos:
  if p.poll() is None:
   p.terminate()
   try:p.wait(timeout=5)
   except subprocess.TimeoutExpired:p.kill();p.wait()
 for f in handles:f.close()
 for n,h,r in hosts[1:]:
  try:
   remote(h,"pkill -TERM -f '[v]igilar_reloj_c10.py.*--hasta-epoch "+str(hasta)+"'" ) if 'hasta' in globals() and (base/'fallo.json').exists() else None
   run(['scp',h+':'+r+'/'+ID+'-recursos.json',str(base/(n+'-recursos.json'))]) if procesos else None
  except Exception as exc:
   save(n+'-recursos-pendientes.json',dict(error=str(exc)))
 try:run(['bash','/home/gadmin/cyberflow-v2/codigo/operacion/comprobar_parado.sh'])
 except Exception as exc:save('parada-no-verificada.json',dict(error=str(exc)))
 save('fin-preparacion.json',dict(epoch=time.time(),base=str(base)))
 print(str(base),flush=True)
