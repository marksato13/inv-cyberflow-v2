import subprocess,json,hashlib,base64
from pathlib import Path
b=Path(__file__).resolve().parent
root=b.parents[2]
ssh=r'C:\Windows\System32\OpenSSH\ssh.exe'
def run(name,src):
 cmd=[ssh,'-o','BatchMode=yes','-o','ConnectTimeout=8','gadmin@10.10.10.30','python3 -']
 r=subprocess.run(cmd,input=src,capture_output=True,text=True,timeout=120)
 with (b/(name+'.json')).open('x') as f:json.dump(dict(rc=r.returncode,stdout=r.stdout,stderr=r.stderr),f,indent=2)
 print(r.stdout,r.stderr)
 if r.returncode:raise SystemExit(r.returncode)
m=json.loads((b.parent/'conciliacion-v2-2026-12-04/manifiesto-por-equipo.json').read_text())
new=(root/'operacion/ejecutar_supervision_c10.py').read_bytes()
old=next(x['hash_objetivo'] for x in m['archivos'] if x['equipo']=='bastion' and x['nombre']=='ejecutar_supervision_c10.py')
src="""import subprocess,json,hashlib,base64,shutil
from pathlib import Path
m=MANIFEST
hosts={'bastion':None,'sensor1':'sensor1','dc1':'dcadmin@10.10.10.20'}
for x in m['archivos']:
 h=hosts[x['equipo']]
 if h:
  r=subprocess.run(['ssh','-n','-o','BatchMode=yes',h,'sha256sum '+x['ruta']],capture_output=True,text=True,timeout=15)
  actual=r.stdout.split()[0] if r.returncode==0 else None
 else:
  p=Path(x['ruta']);actual=hashlib.sha256(p.read_bytes()).hexdigest() if p.exists() else None
 assert actual==x['hash_objetivo'],(x['equipo'],x['ruta'],actual)
print('72 hashes conciliados verificados',flush=True)
p=Path('/home/gadmin/cyberflow-v2/codigo/operacion/ejecutar_supervision_c10.py')
b=Path('/home/gadmin/cyberflow-v2/despliegues/ARRANQUE-20261205-R1');b.mkdir()
backup=b/'ejecutar_supervision_c10.py.anterior';shutil.copy2(p,backup)
assert hashlib.sha256(backup.read_bytes()).hexdigest()==OLD
nuevo=base64.b64decode(DATA)
tmp=b/'ejecutar_supervision_c10.py.nuevo';tmp.write_bytes(nuevo)
compile(nuevo,str(p),'exec')
shutil.copy2(tmp,p.with_suffix('.py.arranque-nuevo'))
p.with_suffix('.py.arranque-nuevo').replace(p)
assert p.read_bytes()==nuevo
r=dict(anterior=OLD,nuevo=hashlib.sha256(nuevo).hexdigest(),respaldo=str(backup),archivo=str(p))
(b/'resultado.json').write_text(json.dumps(r,indent=2))
print(json.dumps(r))
""".replace('MANIFEST',repr(m)).replace('OLD',repr(old)).replace('DATA',repr(base64.b64encode(new).decode()))
run('despliegue',src)
