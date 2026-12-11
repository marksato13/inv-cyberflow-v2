from pathlib import Path
import json,subprocess,base64
b=Path('retoma-preparacion-20261210');repo=Path('C:/Users/markp/Desktop/PY-MEGATRON/PY - PERSONAL/TESIS/CYBERFLOW/cyberflow-v2')
configs=json.loads((b/'plan-despliegue.json').read_text())['equipos'];tests={n:base64.b64encode((repo/'tests'/n).read_bytes()).decode() for n in ['test_volumen_datos.py','test_lectura_incremental.py','test_comprimir_cierre.py']}
body='configs='+repr(configs)+'\ntests='+repr(tests)+'\n'+r'''
from pathlib import Path
import json,subprocess,time
rows=[]
for cfg in configs:
 script='cfg='+repr(cfg)+'\n'+r"""
from pathlib import Path
import sys,json,subprocess,ctypes,shutil,hashlib,time
p=Path(cfg['revision']);sys.path.insert(0,str(p));import instalar_candidato as i
i.sin_ejecucion();i.comprobar(cfg,p,'despues')
base=Path(cfg['base'])/'codigo';assert (base/'VERSION').read_text().strip()==cfg['commit']
r={'equipo':cfg['equipo'],'epoch':time.time(),'hashes_ok':True,'archivos':{n:i.sha(base/n) for n in cfg['archivos']},'version':(base/'VERSION').read_text().strip(),'libre_bytes':shutil.disk_usage(base).free,'python':sys.version,'respaldo':json.loads((p/'respaldo.json').read_text()),'instalado':json.loads((p/'instalado.json').read_text()),'procesos':{}}
for patron in ['[a]rchivar_v2.py','[c]lientes_lab_v2.py','[h]ora_integrada.py','[h]ora_controlador.py','[e]jecutar_supervision_c10.py']:
 v=subprocess.run(['pgrep','-f',patron],capture_output=True,text=True);r['procesos'][patron]={'rc':v.returncode,'pids':v.stdout.strip()};assert v.returncode==1
if cfg['native_sha256']:
 lib=base/'operacion/libcf_reloj.so';assert hasattr(ctypes.CDLL(str(lib)),'cf_clock_read');r['native_sha256']=i.sha(lib)
if cfg['equipo']=='bastion':
 sys.path.insert(0,str(base/'operacion'));import volumen_datos as vd
 r['volumen']=vd.comprobar();assert r['volumen']['ok'];r['rutas']={s:str(vd.ruta(s)) for s in ('ejecuciones','supervision','tmp')}
 v=subprocess.run(['systemctl','show',r'srv-cf\x2ddatos.mount','--property=LoadState,ActiveState,NeedDaemonReload'],capture_output=True,text=True);r['montaje_systemd']={'rc':v.returncode,'stdout':v.stdout}
(p/'verificacion-final.json').write_text(json.dumps(r,indent=2));print(json.dumps(r))
"""
 cmd=['python3','-'] if cfg['host'] is None else ['ssh','-o','BatchMode=yes','-o','ConnectTimeout=8',cfg['host'],'python3 -']
 v=subprocess.run(cmd,input=script,text=True,capture_output=True,timeout=45)
 rows.append({'equipo':cfg['equipo'],'rc':v.returncode,'resultado':json.loads(v.stdout) if v.returncode==0 else None,'stderr':v.stderr})
 assert v.returncode==0,rows[-1]
b=Path(configs[0]['revision'])/'verificacion-regresiones';b.mkdir();(b/'tests').mkdir();(b/'tmp').mkdir();(b/'operacion').symlink_to(Path(configs[0]['base'])/'codigo/operacion',target_is_directory=True)
import base64,os
for n,raw in tests.items():(b/'tests'/n).write_bytes(base64.b64decode(raw))
env=dict(os.environ,PYTHONPATH='/srv/cf-datos/compresion-candidata-20261211-r1/dependencias',PYTEST_DISABLE_PLUGIN_AUTOLOAD='1',PYTHONDONTWRITEBYTECODE='1',TMPDIR=str(b/'tmp'))
cmd=['python3','-m','pytest',str(b/'tests'),'-q','-p','no:cacheprovider']
v=subprocess.run(cmd,capture_output=True,text=True,env=env,timeout=120)
r={'equipos':rows,'regresiones':{'orden':cmd,'rc':v.returncode,'stdout':v.stdout,'stderr':v.stderr},'fin':time.time()}
(Path(configs[0]['revision'])/'verificacion-coordinada.json').write_text(json.dumps(r,indent=2));print(json.dumps(r))
'''
p=subprocess.run([r'C:\Windows\System32\OpenSSH\ssh.exe','-o','BatchMode=yes','gadmin@10.10.10.30','python3 -'],input=body.encode(),capture_output=True,timeout=320)
assert p.returncode==0,p.stderr.decode();(b/'verificacion-despliegue.json').write_bytes(p.stdout)
r=json.loads(p.stdout);print(json.dumps({'equipos':[(x['equipo'],x['rc']) for x in r['equipos']],'regresiones':r['regresiones']}))
