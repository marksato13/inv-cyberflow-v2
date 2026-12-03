import subprocess,json,tarfile,hashlib,datetime,shutil
from pathlib import Path
base=Path('/home/gadmin/cyberflow-v2/despliegues/SONDA-INCREMENTAL-20261203-R2')
base.mkdir(exist_ok=False)
stage=base/'nuevo';stage.mkdir()
with tarfile.open('/tmp/cf-cadena-incremental-20261203.tar') as t:t.extractall(stage,filter='data')
names=sorted(p.name for p in stage.iterdir())
def run(cmd):
 r=subprocess.run(cmd,text=True,capture_output=True)
 with (base/'comandos.jsonl').open('a') as f:f.write(json.dumps(dict(utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),cmd=cmd,rc=r.returncode,stdout=r.stdout,stderr=r.stderr))+'\n')
 if r.returncode:raise RuntimeError(str(cmd)+': '+r.stderr)
 return r.stdout
hosts=[('bastion',None,'/home/gadmin/cyberflow-v2'),('sensor','sensor1','/home/m4rk/cyberflow-v2'),('dc1','dcadmin@10.10.10.20','/home/dcadmin/cyberflow-v2')]
for name,host,root in hosts:
 op=root+'/codigo/operacion';backup=root+'/respaldos/SONDA-INCREMENTAL-20261203-R2';args=['bash','-c'] if host is None else ['ssh','-n',host]
 run(args+['mkdir -p '+backup+' && tar -czf '+backup+'/operacion-antes.tar.gz -C '+op+' . && sha256sum '+backup+'/operacion-antes.tar.gz'])
 run(args+['cd '+op+' && for f in '+' '.join(names)+"; do if test -f $f; then sha256sum $f; else printf 'NUEVO %s\\n' $f; fi; done"])
 for n in names:
  if host:run(['scp',str(stage/n),host+':'+op+'/'+n])
  else:shutil.copy2(stage/n,op+'/'+n)
 run(args+['cd '+op+' && sha256sum '+' '.join(names)])
run(['ssh','-n','sensor1','gcc -shared -fPIC -O2 -Wall -Wextra /home/m4rk/cyberflow-v2/codigo/operacion/adquirir_reloj.c -o /home/m4rk/cyberflow-v2/codigo/operacion/libcf_reloj.so'])
run(['scp','sensor1:/home/m4rk/cyberflow-v2/codigo/operacion/libcf_reloj.so',str(base/'libcf_reloj.so')])
run(['scp',str(base/'libcf_reloj.so'),'dcadmin@10.10.10.20:/home/dcadmin/cyberflow-v2/codigo/operacion/libcf_reloj.so'])
for name,host,root in hosts[1:]:
 run(['ssh','-n',host,'python3 '+root+'/codigo/operacion/preflight_nativo.py'])
 run(['ssh','-n',host,'sha256sum '+root+'/codigo/operacion/libcf_reloj.so'])
 run(['ssh','-n',host,'python3 '+root+'/codigo/operacion/sondar_ntp_kernel.py --help'])
run(['python3','/home/gadmin/cyberflow-v2/codigo/operacion/ejecutar_supervision_c10.py','--help'])
print(base)
