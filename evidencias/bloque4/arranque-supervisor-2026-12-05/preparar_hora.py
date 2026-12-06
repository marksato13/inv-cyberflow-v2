import subprocess,json,time,datetime,os,hashlib
from pathlib import Path
root=Path('/home/gadmin/cyberflow-v2');op=root/'codigo/operacion'
tecnica=json.loads((root/'diagnostico-c10/ARRANQUE-20261205-R1/resultado.json').read_text());assert tecnica['estado']=='aprobada'
previo=json.loads((root/'diagnostico-c10/OBS-V2-600-20261204-R2/dictamen.json').read_text());assert previo['estado']=='aprobada' and all(x['ok'] for x in previo['resultados'].values())
assert not (root/'diagnostico-c10/OBS-V2-600-20261204-R2/fallo.json').exists()
base=root/'diagnostico-c10'/('OBS-V2-HORA-'+datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%dT%H%M%SZ'));base.mkdir()
def save(n,d):
 with (base/n).open('x') as f:json.dump(d,f,indent=2)
def run(n,cmd):
 r=subprocess.run(cmd,capture_output=True,text=True)
 save(n,dict(cmd=cmd,rc=r.returncode,stdout=r.stdout,stderr=r.stderr,epoch=time.time()))
 if r.returncode:raise RuntimeError(n+': rc='+str(r.returncode))
 return r
save('plan-previo.json',dict(id=base.name,utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),version_base='a27134f+arranque-815b7f97',regla='observacion_intervalos_v2',modo='vip_mismo_reloj',adquirente='nativo',duracion_generacion_s=3600,muestras_por_host=8,limite_lectura_ns=50000,cotas_causales=None,reintentos_automaticos=False,protocolo='observacion_intervalos_v2',fuentes_sha256={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in op.glob('*.py')}))
try:
 run('parada-inicial.json',['bash',str(op/'comprobar_parado.sh')])
 local=root/'codigo/programas/diagnostico-c10-60m.json';h=hashlib.sha256(local.read_bytes()).hexdigest();p=json.loads(local.read_text());assert p['duracion_s']==3600
 r=run('programa-clientes.json',['ssh','-n','clientes','sha256sum /home/adminclientes/cyberflow-v2/codigo/programas/diagnostico-c10-60m.json'])
 assert r.stdout.split()[0]==h=='3b33964d2e9b5541a79a3e8ca30387bcbebf52a16fc229f53c94b3c77eaccfc7'
 ini=int(time.time());fin=ini+10800
 run('exclusion.json',['ssh','-n','sensor1','python3 /home/m4rk/cyberflow-v2/codigo/operacion/exclusion_v1.py --desde '+str(ini-600)+' --hasta '+str(fin+600)])
 run('preflight-laboratorio.json',['bash',str(op/'preflight_lab.sh'),str(ini),str(fin),'10'])
 pre=(int(time.time())//60+3)*60;inicio=pre+600;fin=inicio+3600
 args=['python3',str(op/'ejecutar_supervision_c10.py'),str(base/'control'),'--desde-epoch',str(inicio),'--hasta-epoch',str(fin),'--preflight-desde-epoch',str(pre),'--referencia','10.10.60.1','--modo','vip_mismo_reloj','--regla','observacion_intervalos_v2']
 save('intervalo-previo.json',dict(preflight_epoch=pre,desde_epoch=inicio,hasta_epoch=fin,cmd=args,CF_ADQUIRENTE_RELOJ='nativo'))
 with (base/'supervisor.log').open('x') as log:
  proc=subprocess.Popen(args,env={**os.environ,'CF_ADQUIRENTE_RELOJ':'nativo'},stdin=subprocess.DEVNULL,stdout=log,stderr=subprocess.STDOUT,start_new_session=True)
 save('supervisor-pid.json',dict(pid=proc.pid))
 print(json.dumps(dict(base=str(base),pre=pre,inicio=inicio,fin=fin)))
except Exception as exc:
 save('preparacion-fallo.json',dict(error=str(exc),epoch=time.time()))
 print(json.dumps(dict(base=str(base),fallo=str(exc))))
 raise
