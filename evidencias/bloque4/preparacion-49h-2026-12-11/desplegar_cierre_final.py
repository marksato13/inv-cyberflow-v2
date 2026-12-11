from pathlib import Path
import json,subprocess,hashlib
b=Path('retoma-preparacion-20261210');gate=json.loads((b/'resultado-final-r2.json').read_text());assert gate['decision']['estado']=='conforme_ensayo_offline'
cfgs=json.loads((b/'plan-despliegue.json').read_text())['equipos']
remote='configs='+repr(cfgs)+'\nexpected='+repr(hashlib.sha256((b/'instalar_candidato.py').read_bytes()).hexdigest())+'\n'+r'''
from pathlib import Path
import json,subprocess,time,traceback
out=Path('/srv/cf-datos/revisiones/CIERRE-43c2745-20261211/coordinacion-final.json')
assert not out.exists(), 'coordinacion ya existente; no repetir'
r={'inicio':time.time(),'pasos':[],'ok':False,'experimentos_iniciados':False}
def save():out.write_text(json.dumps(r,indent=2))
def action(c,a):
 script="from pathlib import Path\nimport hashlib,json,subprocess\np=Path("+repr(c['revision'])+")\nassert hashlib.sha256((p/'instalar_candidato.py').read_bytes()).hexdigest()=="+repr(expected)+"\nassert json.loads((p/'configuracion.json').read_text())=="+repr(c)+"\nv=subprocess.run(['python3',str(p/'instalar_candidato.py'),"+repr(a)+",str(p)],capture_output=True,text=True)\nprint(json.dumps({'rc':v.returncode,'stdout':v.stdout,'stderr':v.stderr}))"
 cmd=['python3','-'] if c['host'] is None else ['ssh','-o','BatchMode=yes','-o','ConnectTimeout=8',c['host'],'python3 -']
 p=subprocess.run(cmd,input=script,text=True,capture_output=True,timeout=60)
 row={'equipo':c['equipo'],'accion':a,'epoch':time.time(),'rc_conexion':p.returncode,'resultado':json.loads(p.stdout) if p.returncode==0 else None,'stderr':p.stderr}
 r['pasos'].append(row);save()
 if p.returncode or row['resultado']['rc']:raise RuntimeError(c['equipo']+':'+a+':fallo')
save();backed=[];install_started=False
try:
 for c in configs:action(c,'comprobar')
 for c in configs:action(c,'respaldar');backed.append(c)
 install_started=True
 for c in configs:action(c,'instalar')
 r['ok']=True
except Exception as e:
 r['error']=str(e)
 if install_started:
  for c in reversed(backed):
   try:action(c,'revertir')
   except Exception as re:r.setdefault('errores_reversion',[]).append(str(re))
r['fin']=time.time();save();print(json.dumps(r))
'''
p=subprocess.run([r'C:\Windows\System32\OpenSSH\ssh.exe','-o','BatchMode=yes','gadmin@10.10.10.30','python3 -'],input=remote.encode(),capture_output=True,timeout=700)
(b/'coordinacion-despliegue.json').write_bytes(p.stdout)
assert p.returncode==0,p.stderr.decode()
r=json.loads(p.stdout);print(json.dumps({'ok':r['ok'],'pasos':[(x['equipo'],x['accion'],x['resultado']['rc'] if x['resultado'] else x['rc_conexion']) for x in r['pasos']],'error':r.get('error')}))
