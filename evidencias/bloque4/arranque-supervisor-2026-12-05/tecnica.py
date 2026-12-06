import subprocess,json,time,os,signal
from pathlib import Path
root=Path('/home/gadmin/cyberflow-v2');op=root/'codigo/operacion'
b=root/'diagnostico-c10/ARRANQUE-20261205-R1';b.mkdir()
def save(n,d):
 with (b/n).open('x') as f:json.dump(d,f,indent=2)
pre=(int(time.time())//60+4)*60;desde=pre+600;hasta=desde+3600
save('plan-previo.json',dict(duracion_s=10,plazo_inicio_s=3,preflight=pre,desde=desde,hasta=hasta,aceptacion='inicializacion completa <3 s; vivo 10 s; sin fallo, tandas ni generadores',reintentos=0))
cmd=['python3',str(op/'ejecutar_supervision_c10.py'),str(b/'control'),'--desde-epoch',str(desde),'--hasta-epoch',str(hasta),'--preflight-desde-epoch',str(pre),'--referencia','10.10.60.1','--modo','vip_mismo_reloj','--regla','observacion_intervalos_v2']
p=None;resultado={'estado':'no_aprobada'}
try:
 with (b/'supervisor.log').open('x') as f:p=subprocess.Popen(cmd,stdin=subprocess.DEVNULL,stdout=f,stderr=subprocess.STDOUT,env={**os.environ,'CF_ADQUIRENTE_RELOJ':'nativo'})
 limite=time.monotonic()+90
 while not (b/'control/control.json').exists():
  if p.poll() is not None:raise RuntimeError('supervisor termino antes de control')
  if time.monotonic()>limite:raise RuntimeError('sin inicio en 90 s; no modifica plazo interno de 3 s')
  time.sleep(.1)
 cfg=json.loads((b/'control/control.json').read_text());inicio=cfg['iniciado_epoch']
 while time.time()<inicio+10:
  if p.poll() is not None:raise RuntimeError('supervisor termino antes de 10 s')
  if (b/'control/fallo.json').exists():raise RuntimeError('fallo del supervisor')
  time.sleep(.1)
 rs=[json.loads(x) for x in (b/'control/registro.jsonl').read_text().splitlines()]
 fin=next(x for x in rs if x['tipo']=='inicializacion_completa')
 assert 0<=fin['epoch']-inicio<3
 obs=[x for x in rs if x['tipo']=='inicializacion']
 assert obs and all(r['lecturas']>=2 and r['ok'] and r['estado']!='pendiente' for r in obs[-1]['observaciones'].values())
 assert not list((b/'control').glob('tanda-*')) and not (b/'control/preflight-aprobado.json').exists()
 resultado=dict(estado='aprobada',inicio=inicio,fin_comprobacion=time.time(),inicializacion_s=fin['epoch']-inicio,generacion_s=0,tandas=0)
except Exception as e:resultado['error']=str(e)
finally:
 save('resultado.json',resultado)
 if (b/'control/control.json').exists():
  r=subprocess.run(['python3',str(op/'control_temporal_c10.py'),'cancelar',str(b/'control'),'--motivo','fin_comprobacion_tecnica_10s'],capture_output=True,text=True)
  save('cancelacion-comando.json',dict(rc=r.returncode,stdout=r.stdout,stderr=r.stderr))
 for host in ('sensor1','dcadmin@10.10.10.20'):
  orden="pkill -TERM -f '[v]igilar_reloj_c10.py.*--hasta-epoch "+str(float(hasta+36))+"'; rc=$?; test $rc -eq 0 -o $rc -eq 1"
  r=subprocess.run(['ssh','-n',host,orden],capture_output=True,text=True)
  save('parada-'+('sensor' if host=='sensor1' else 'dc1')+'.json',dict(rc=r.returncode,stdout=r.stdout,stderr=r.stderr))
 if p is not None:
  try:p.wait(timeout=10)
  except subprocess.TimeoutExpired:p.terminate();p.wait(timeout=5)
 r=subprocess.run(['bash',str(op/'comprobar_parado.sh')],capture_output=True,text=True)
 save('parada-final.json',dict(rc=r.returncode,stdout=r.stdout,stderr=r.stderr))
 print(json.dumps(resultado));print(r.stdout)
 if r.returncode:raise SystemExit(4)
raise SystemExit(0 if resultado['estado']=='aprobada' else 3)
