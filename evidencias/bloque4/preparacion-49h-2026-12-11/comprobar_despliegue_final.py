from pathlib import Path
import json,subprocess,hashlib
b=Path('retoma-preparacion-20261210');cfgs=json.loads((b/'plan-despliegue.json').read_text())['equipos'];expected=hashlib.sha256((b/'instalar_candidato.py').read_bytes()).hexdigest()
body='configs='+repr(cfgs)+'\nexpected='+repr(expected)+'\n'+r'''
import subprocess,json,time
rows=[]
for cfg in configs:
 code="from pathlib import Path\nimport hashlib,subprocess,json\np=Path("+repr(cfg['revision'])+")\nassert hashlib.sha256((p/'instalar_candidato.py').read_bytes()).hexdigest()=="+repr(expected)+"\nassert json.loads((p/'configuracion.json').read_text())=="+repr(cfg)+"\nv=subprocess.run(['python3',str(p/'instalar_candidato.py'),'comprobar',str(p)],capture_output=True,text=True)\nprint(json.dumps({'rc':v.returncode,'stdout':v.stdout,'stderr':v.stderr,'respaldo_existente':(p/'respaldo').exists(),'instalado_existente':(p/'instalado.json').exists()}))"
 cmd=['python3','-'] if cfg['host'] is None else ['ssh','-o','BatchMode=yes','-o','ConnectTimeout=8',cfg['host'],'python3 -']
 p=subprocess.run(cmd,input=code,text=True,capture_output=True,timeout=35)
 rows.append({'equipo':cfg['equipo'],'rc':p.returncode,'resultado':json.loads(p.stdout) if p.returncode==0 else None,'stderr':p.stderr})
print(json.dumps({'epoch':time.time(),'equipos':rows}))
'''
p=subprocess.run([r'C:\Windows\System32\OpenSSH\ssh.exe','-o','BatchMode=yes','gadmin@10.10.10.30','python3 -'],input=body.encode(),capture_output=True,timeout=160)
assert p.returncode==0,p.stderr.decode();(b/'precheck-final-despliegue.json').write_bytes(p.stdout);print(p.stdout.decode())
