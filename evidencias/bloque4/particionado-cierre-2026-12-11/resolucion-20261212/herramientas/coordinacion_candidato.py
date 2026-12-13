from pathlib import Path
import subprocess,json,time,hashlib
r=Path('/home/uziel/trabajo-cyberflow/v2-uziel-cierre-20261212');o=r/'evidencias/bloque4/particionado-cierre-2026-12-11/resolucion-20261212'
plan=json.loads((o/'plan-despliegue-candidato.json').read_text());pre=json.loads((o/'preflight-candidato-solo-lectura.json').read_text());installer=(o/'herramientas/instalar_candidato.py').read_text()
hosts=[('bastion',None),('sensor1','sensor1'),('clientes','clientes'),('dc1','dc1')]
archive=Path(plan['archivo']);remote='/home/uziel/preparacion-b86e206-candidato.tar'
result=dict(inicio=time.time(),pasos=[],ok=False,autoriza49h=False,capacidad49h='pendiente',tipo='instalacion de candidato preparatorio; no asigna cuota operativa ni inicia ejecucion')
backed=[];started=False
def save():(o/'despliegue-candidato.json').write_text(json.dumps(result,indent=2))
def run(name,host,action):
 config=pre[name]['resultado']
 prefix='CONFIG='+repr(config)+'\nARCHIVE='+repr(str(archive) if host is None else remote)+'\nARCHIVE_HASH='+repr(plan['archivo_sha256'])+'\nNEW_HASHES='+repr(plan['archivos'])+'\nACTION='+repr(action)+'\n'
 guard="assert (pathlib.Path(CONFIG['root'])/'VERSION').read_text().strip()=='43c27453ef9f2efee50cdc2e20a11007cbabc051'\n"
 script=prefix+'import pathlib\n'+guard+installer
 cmd=['sudo','-n','python3','-'] if host is None else ['ssh','-o','BatchMode=yes','-o','StrictHostKeyChecking=yes',host,'sudo -n python3 -']
 x=subprocess.run(cmd,input=script,text=True,capture_output=True,timeout=90)
 row=dict(equipo=name,accion=action,rc=x.returncode,resultado=json.loads(x.stdout) if x.returncode==0 else None,error=x.stderr)
 result['pasos'].append(row);save();print(name,action,x.returncode,flush=True)
 if x.returncode:raise RuntimeError(name+':'+action+':'+x.stderr[-1200:])
try:
 for name,host in hosts:
  assert pre[name]['rc']==0 and not pre[name]['resultado']['procesos_conflictivos']
  if host:subprocess.run(['scp','-q','-o','BatchMode=yes','-o','StrictHostKeyChecking=yes',str(archive),host+':'+remote],check=True,timeout=60)
 # Todos los respaldos verificados antes de modificar el primer equipo.
 for name,host in hosts:run(name,host,'respaldar');backed.append((name,host))
 started=True
 for name,host in hosts:run(name,host,'instalar')
 for name,host in hosts:run(name,host,'verificar')
 result['ok']=True
except Exception as e:
 result['error']=str(e)
 if started:
  for name,host in reversed(backed):
   try:run(name,host,'revertir')
   except Exception as er:result.setdefault('fallos_reversion',[]).append(str(er))
finally:
 result['fin']=time.time();save()
print(json.dumps({k:v for k,v in result.items() if k!='pasos'}));raise SystemExit(0 if result['ok'] else 1)
