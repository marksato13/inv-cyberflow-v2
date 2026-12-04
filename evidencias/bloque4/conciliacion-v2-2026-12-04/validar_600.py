import subprocess,json,time,sys,os,hashlib
from pathlib import Path
ID='OBS-V2-600-20261204-R2'
base=Path('/home/gadmin/cyberflow-v2/diagnostico-c10')/ID;base.mkdir(exist_ok=False)
op=Path('/home/gadmin/cyberflow-v2/codigo/operacion')
sys.path.insert(0,str(op));import observacion_intervalos as obs
hosts={'sensor1':('sensor1','/home/m4rk/cyberflow-v2'),'dc1':('dcadmin@10.10.10.20','/home/dcadmin/cyberflow-v2')}
def save(n,d):
 with (base/n).open('x') as f:json.dump(d,f,indent=2)
def run(cmd):
 r=subprocess.run(cmd,capture_output=True,text=True,timeout=45)
 with (base/'comandos.jsonl').open('a') as f:f.write(json.dumps(dict(epoch=time.time(),cmd=cmd,rc=r.returncode,stdout=r.stdout,stderr=r.stderr))+'\n')
 if r.returncode:raise RuntimeError(repr(cmd)+' rc='+str(r.returncode))
 return r.stdout
procesos={};salidas=[];desde=hasta=None
try:
 estado=json.loads(Path('/home/gadmin/cyberflow-v2/despliegues/OBS-V2-CONCILIACION-20261204-R2/instalacion-completa.json').read_text())
 assert estado['estado']=='preparada_para_validacion_600'
 run(['bash',str(op/'comprobar_parado.sh')])
 desde=int(time.time())+15;hasta=desde+600
 save('plan-previo.json',dict(id=ID,epoch_registro=time.time(),desde_epoch=desde,hasta_epoch=hasta,duracion_evaluada_s=600,adquirente='nativo',regla=obs.MODO,intervalo_s=1,max_gap_s=1.2,max_ppm=100,max_bracket_ns=50000,frescura_s=3,muestreo_control_s=.2,aceptacion='ambos cierres completos, aristas integras, sin fallo ni insuficiencia obligatoria ni dependencia pendiente',limite='compatibilidad observacional; no continuidad fisica garantizada ni atribucion causal',generadores=False,ntp_tandas=False,reintentos=0,cotas_causales=None,version='22fd761',hashes={n:hashlib.sha256((op/n).read_bytes()).hexdigest() for n in ('vigilar_reloj_c10.py','observacion_intervalos.py','adquirir_reloj.py','medir_recursos_reloj.py')}))
 for nombre,(host,root) in hosts.items():
  remoto=root+'/codigo/operacion';rec=root+'/'+ID+'-recursos.json'
  cmd=['ssh','-n','-o','BatchMode=yes','-o','ConnectTimeout=8',host,'python3 '+remoto+'/medir_recursos_reloj.py '+rec+' python3 '+remoto+'/vigilar_reloj_c10.py - --desde-epoch '+str(desde)+' --hasta-epoch '+str(hasta)+' --adquirente nativo --regla '+obs.MODO]
  salida=(base/('vigilante-'+nombre+'.jsonl')).open('x');err=(base/('vigilante-'+nombre+'.stderr.txt')).open('x');salidas += [salida,err]
  procesos[nombre]=subprocess.Popen(cmd,stdin=subprocess.DEVNULL,stdout=salida,stderr=err)
  save('comando-'+nombre+'.json',dict(cmd=cmd,pid=procesos[nombre].pid,epoch=time.time()))
 comienzo=time.monotonic();ultimo_registro=0
 while True:
  resultados={}
  for n,p in procesos.items():
   if p.poll() not in (None,0):
    resultados[n]=obs.comprobar_archivo(base/('vigilante-'+n+'.jsonl'),time.time())
    save('alerta-'+n+'.json',dict(epoch=time.time(),rc=p.returncode,resultado=resultados[n]));raise RuntimeError('vigilante salida no cero '+n)
   if time.monotonic()-comienzo>3 and p.poll() is None:
    resultados[n]=obs.comprobar_archivo(base/('vigilante-'+n+'.jsonl'),time.time())
    if not resultados[n]['ok']:
     save('alerta-'+n+'.json',dict(epoch=time.time(),resultado=resultados[n]));raise RuntimeError('vigilante no conforme '+n)
  if time.monotonic()-ultimo_registro>=10:
   with (base/'supervision.jsonl').open('a') as f:f.write(json.dumps(dict(epoch=time.time(),resultados=resultados))+'\n')
   ultimo_registro=time.monotonic()
  if all(p.poll() is not None for p in procesos.values()):break
  if time.time()>hasta+15:raise RuntimeError('plazo cierre excedido')
  time.sleep(.2)
 resultados={}
 for n in procesos:
  with (base/('vigilante-'+n+'.jsonl')).open() as f:resultados[n]=obs.auditar((json.loads(l) for l in f),desde,hasta,True)
 save('dictamen.json',dict(estado='aprobada' if all(x['ok'] for x in resultados.values()) else 'no_aprobada',resultados=resultados,epoch=time.time()))
 if not all(x['ok'] for x in resultados.values()):raise RuntimeError('auditoria de cierre insuficiente')
except Exception as exc:
 save('fallo.json',dict(error=str(exc),epoch=time.time(),repetir=False))
 print('DETENIDO '+str(exc),flush=True)
finally:
 if (base/'fallo.json').exists() and hasta is not None:
  for n,(h,r) in hosts.items():
   try:
    # Only this run, matched by unique deadline; rc=1 means no matching process.
    run(['ssh','-n',h,"pkill -TERM -f '[v]igilar_reloj_c10.py.*--hasta-epoch "+str(hasta)+"'; rc=$?; test $rc -eq 0 -o $rc -eq 1"])
   except Exception as e:save(n+'-parada-error.json',dict(error=str(e)))
 for n,p in procesos.items():
  try:p.wait(timeout=10)
  except subprocess.TimeoutExpired:p.terminate();p.wait(timeout=5)
 for f in salidas:f.close()
 for n,(h,r) in hosts.items():
  if n in procesos:
   try:run(['scp',h+':'+r+'/'+ID+'-recursos.json',str(base/(n+'-recursos.json'))])
   except Exception as e:save(n+'-recursos-ausentes.json',dict(error=str(e)))
 if (base/'fallo.json').exists() and desde is not None:
  resultados={}
  for n in procesos:
   try:
    with (base/('vigilante-'+n+'.jsonl')).open() as f:resultados[n]=obs.auditar((json.loads(l) for l in f),desde,hasta,True)
   except Exception as e:resultados[n]={'ok':False,'error':str(e)}
  save('dictamen-aborto.json',dict(estado='no_aprobada',resultados=resultados,epoch=time.time()))
 try:
  salida=run(['bash',str(op/'comprobar_parado.sh')]);(base/'parada-final.jsonl').write_text(salida)
 except Exception as e:save('parada-no-verificada.json',dict(error=str(e)))
 save('fin.json',dict(epoch=time.time(),base=str(base),estado='no_aprobada' if (base/'fallo.json').exists() else 'aprobada'))
 print(str(base),flush=True)
