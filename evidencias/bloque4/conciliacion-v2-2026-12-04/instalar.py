import subprocess,json,tarfile,hashlib,time,base64,shutil,sys
from pathlib import Path
ID='OBS-V2-CONCILIACION-20261204-R2'
base=Path('/home/gadmin/cyberflow-v2/despliegues')/ID;base.mkdir(exist_ok=False)
m=json.loads(Path('/tmp/cf-obs-r2-manifiesto.json').read_text())
(base/'manifiesto-previo.json').write_text(json.dumps(m,indent=2))
stage=base/'nuevo';stage.mkdir()
with tarfile.open('/tmp/cf-obs-r2-objetivos.tar') as t:t.extractall(stage,filter='data')
hosts={'bastion':(None,'/home/gadmin/cyberflow-v2'),'sensor1':('sensor1','/home/m4rk/cyberflow-v2'),'dc1':('dcadmin@10.10.10.20','/home/dcadmin/cyberflow-v2')}
def save(n,d):
 with (base/n).open('x') as f:json.dump(d,f,indent=2)
def run(cmd):
 r=subprocess.run(cmd,capture_output=True,text=True,timeout=90)
 with (base/'comandos.jsonl').open('a') as f:f.write(json.dumps(dict(epoch=time.time(),cmd=cmd,rc=r.returncode,stdout=r.stdout,stderr=r.stderr))+'\n')
 if r.returncode:raise RuntimeError(repr(cmd)+' rc='+str(r.returncode))
 return r.stdout
def remote(host,cmd):return run(['ssh','-n','-o','BatchMode=yes','-o','ConnectTimeout=8',host,cmd] if host else ['bash','-c',cmd])
def py(host,src):return remote(host,'python3 -c '+__import__('shlex').quote('import base64;exec(base64.b64decode('+repr(base64.b64encode(src.encode()).decode())+'))'))
def comprobar(equipo,clave):
 host,root=hosts[equipo];fs=[x for x in m['archivos'] if x['equipo']==equipo]
 src='import json,hashlib;from pathlib import Path\nfs='+repr(fs)+'\nrs=[]\nfor x in fs:\n p=Path(x["ruta"]);h=hashlib.sha256(p.read_bytes()).hexdigest() if p.is_file() else None;rs.append({"ruta":str(p),"hash":h});assert h==x['+repr(clave)+'],(str(p),h,x['+repr(clave)+'])\nprint(json.dumps(rs))'
 return json.loads(py(host,src))
modificados=[]
try:
 run(['bash','/home/gadmin/cyberflow-v2/codigo/operacion/comprobar_parado.sh'])
 for equipo in hosts:comprobar(equipo,'hash_actual')
 # All checks complete before backing up or replacing any target.
 for equipo,(host,root) in hosts.items():
  backup=root+'/respaldos/'+ID;op=root+'/codigo/operacion'
  remote(host,'mkdir '+backup+' && tar -czf '+backup+'/operacion-antes.tar.gz -C '+op+' . && sha256sum '+backup+'/operacion-antes.tar.gz')
  fs=[x for x in m['archivos'] if x['equipo']==equipo]
  src='import tarfile,hashlib,json\nfs='+repr(fs)+'\nwith tarfile.open('+repr(backup+'/operacion-antes.tar.gz')+') as t:\n for x in fs:\n  if x["hash_actual"] is not None: assert hashlib.sha256(t.extractfile("./"+x["nombre"]).read()).hexdigest()==x["hash_actual"],x["nombre"]\nprint("RESPALDO_VERIFICADO")'
  py(host,src)
 save('respaldos-verificados.json',dict(epoch=time.time(),equipos=list(hosts)))
 for equipo,(host,root) in hosts.items():
  for x in [x for x in m['archivos'] if x['equipo']==equipo and x['accion']=='instalar']:
   src=stage/x['nombre'];assert hashlib.sha256(src.read_bytes()).hexdigest()==x['hash_objetivo']
   modificados.append(x)
   temporal=x['ruta']+'.nuevo-'+ID
   if host:run(['scp',str(src),host+':'+temporal])
   else:shutil.copy2(src,temporal)
   remote(host,'mv '+temporal+' '+x['ruta'])
 for equipo,(host,root) in hosts.items():
  save('hashes-finales-'+equipo+'.json',comprobar(equipo,'hash_objetivo'))
  if host:
   remote(host,'python3 '+root+'/codigo/operacion/preflight_nativo.py')
   for n in ('vigilar_reloj_c10.py','sondar_ntp_kernel.py','medir_recursos_reloj.py'):remote(host,'python3 '+root+'/codigo/operacion/'+n+' --help')
  else:
   op=root+'/codigo/operacion'
   py(host,'import sys;sys.path.insert(0,'+repr(op)+');import observacion_intervalos,control_temporal_c10,vigia_v2,ejecutar_supervision_c10,ejecutar_tres_tandas_ntp,regla_temporal_prospectiva,anotar_observacion_dns;print("IMPORTACIONES_OK")')
   for n in ('ejecutar_supervision_c10.py','ejecutar_tres_tandas_ntp.py','anotar_observacion_dns.py','control_temporal_c10.py'):remote(host,'python3 '+op+'/'+n+' --help')
 run(['bash','/home/gadmin/cyberflow-v2/codigo/operacion/comprobar_parado.sh'])
 save('instalacion-completa.json',dict(epoch=time.time(),estado='preparada_para_validacion_600',regla='observacion_intervalos_v2',version='22fd761',archivos_sustituidos=len(modificados),sin_generadores=True))
 print('INSTALACION_COMPLETA '+str(base),flush=True)
except Exception as exc:
 save('fallo.json',dict(epoch=time.time(),error=str(exc),parcial=bool(modificados)))
 errores=[]
 for x in reversed(modificados):
  host,root=hosts[x['equipo']]
  try:
   if x['hash_actual'] is None:py(host,'from pathlib import Path;p=Path('+repr(x['ruta'])+');p.unlink(missing_ok=True)')
   else:
    src='import tarfile;from pathlib import Path\nwith tarfile.open('+repr(root+'/respaldos/'+ID+'/operacion-antes.tar.gz')+') as t:Path('+repr(x['ruta'])+').write_bytes(t.extractfile('+repr('./'+x['nombre'])+').read())'
    py(host,src)
  except Exception as e:errores.append(str(e))
 for equipo in hosts:
  try:comprobar(equipo,'hash_actual')
  except Exception as e:errores.append(str(e))
 save('reversion.json',dict(errores=errores,restaurada=not errores))
 print('BLOQUEADO '+str(exc),flush=True);raise
