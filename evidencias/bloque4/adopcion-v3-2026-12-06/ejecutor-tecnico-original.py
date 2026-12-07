from pathlib import Path
import json,time,subprocess,os,sys,math,hashlib
from types import SimpleNamespace
root=Path('/home/gadmin/cyberflow-v2');op=root/'codigo/operacion'
b=root/'revisiones/ADOPCION-V3-20261207T033000Z/tecnica'
sys.path.insert(0,str(op))
import control_temporal_c10 as ct
import vigia_v2 as vg
def save(n,x):
 with (b/n).open('x') as f:json.dump(x,f,indent=2)
if sys.argv[1]=='preparar':
 b.mkdir(exist_ok=False)
 save('plan.json',dict(commit='7bcc77e913c5244e3234f0a1612e4ae99892dcf1',regla='diagnostico_adquisicion_v3',registrado_epoch=time.time(),duracion_maxima_s=240,generacion=False,reintentos=0,aceptacion=['inicio supervisor <3s','tres tandas de ocho consultas por equipo integras con TX/RX y asociacion TX','protocolo y estados recalculables sin cotas fisicas inventadas','preflight aprobado y controlador conforme','vigia real conforme sin orden de parada','cancelacion tecnica explicita y laboratorio detenido'],fallo='conservar y detener; no continuar a hora'))
 print('plan registrado')
 raise SystemExit(0)
assert sys.argv[1]=='ejecutar'
plan=json.loads((b/'plan.json').read_text());assert not (b/'inicio.json').exists()
start=time.time();deadline=start+plan['duracion_maxima_s'];pre=math.ceil((start+15)/60)*60;desde=pre+600;hasta=desde+3600
save('inicio.json',dict(inicio_epoch=start,fin_limite_epoch=deadline,preflight_desde=pre,desde_plan_no_ejecutado=desde,hasta_plan_no_ejecutado=hasta,plan_sha256=hashlib.sha256((b/'plan.json').read_bytes()).hexdigest()))
c=b/'control'
cmd=['python3',str(op/'ejecutar_supervision_c10.py'),str(c),'--desde-epoch',str(desde),'--hasta-epoch',str(hasta),'--preflight-desde-epoch',str(pre),'--referencia','10.10.60.1','--modo','vip_mismo_reloj','--regla',plan['regla']]
save('comando.json',dict(cmd=cmd,env={'CF_ADQUIRENTE_RELOJ':'nativo'}))
log=(b/'supervisor.log').open('x')
p=subprocess.Popen(cmd,env={**os.environ,'CF_ADQUIRENTE_RELOJ':'nativo'},stdin=subprocess.DEVNULL,stdout=log,stderr=subprocess.STDOUT)
result={'aprobada':False,'generacion':False,'reintentos':0}
try:
 while time.time()<deadline:
  if p.poll() is not None:raise RuntimeError('supervisor_termino:'+str(p.returncode))
  if (c/'fallo.json').exists():raise RuntimeError('supervisor_fallo')
  time.sleep(.5)
 assert (c/'preflight-aprobado.json').exists(),'preflight_ausente'
 check=ct.comprobar(c,solo_preflight=True);save('controlador.json',check);assert check['ok'],check
 args=SimpleNamespace(control_tiempo_dir=str(c),registro=str(b/'vigia.jsonl'),ejecucion='TECNICA-V3-SIN-GENERACION',v2ctl_remoto='/home/adminclientes/cyberflow-v2/codigo/operacion/v2ctl.py')
 v=vg.Vigia(args);ok=v.control_temporal();save('vigia-resultado.json',dict(ok=ok,detenido=v.detenido));assert ok and not v.detenido
 records=[]
 for t in (pre,pre+60,pre+120):
  for host in ('sensor','dc1'):
   data=json.loads((c/f'tanda-{t}-{host}.json').read_text());ms=data['muestras']
   assert len(ms)==8 and all('error' not in m and m.get('regla')==plan['regla'] and isinstance(m.get('tx_kernel_ns'),int) and isinstance(m.get('rx_kernel_ns'),int) for m in ms)
   records.append(dict(tanda=t,equipo=host,consultas=8,inciertas=sum(m['adquisicion_incierta'] for m in ms)))
 result.update(aprobada=True,tandas=records)
except Exception as e:
 result['error']=str(e)
finally:
 result['fin_medicion_epoch']=time.time();result['duracion_medicion_s']=time.time()-start
 if (c/'control.json').exists():
  ct.cancelar(c,'fin_comprobacion_tecnica' if result['aprobada'] else 'fallo_comprobacion_tecnica_sin_reintento')
 try:p.wait(timeout=8)
 except subprocess.TimeoutExpired:p.terminate();p.wait(timeout=5)
 for host in ('sensor1','dcadmin@10.10.10.20'):
  pattern='[v]igilar_reloj_c10.py.*--hasta-epoch '+str(hasta+36)
  r=subprocess.run(['ssh','-n',host,"pkill -TERM -f '"+pattern+"'; rc=$?; test $rc -eq 0 -o $rc -eq 1"],capture_output=True,text=True)
  save('parada-'+('sensor' if host=='sensor1' else 'dc1')+'.json',dict(rc=r.returncode,stdout=r.stdout,stderr=r.stderr))
 r=subprocess.run(['bash',str(op/'comprobar_parado.sh')],capture_output=True,text=True)
 save('parada-final.json',dict(rc=r.returncode,stdout=r.stdout,stderr=r.stderr))
 result['parada_rc']=r.returncode;result['aprobada']=result['aprobada'] and r.returncode==0
 save('resultado.json',result);print(json.dumps(result),flush=True);log.close()
