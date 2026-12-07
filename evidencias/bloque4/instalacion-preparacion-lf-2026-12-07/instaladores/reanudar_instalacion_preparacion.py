#!/usr/bin/python3 -I
import hashlib,json,os,socket,stat,subprocess,time
from pathlib import Path
assert os.geteuid()==0 and socket.gethostname()=='cyberflow-sensor'
B=Path('/var/lib/cyberflow-respaldos/PREP-CAPTURA-20261207-instalacion')
R=B/'reparacion-permisos';R.mkdir(mode=0o700)
paths=[Path('/etc/sudoers.d')/n for n in ('cyberflow-operacio','cyberflow-operacion')]
before=[]
for p in paths:
 s=p.lstat();assert stat.S_ISREG(s.st_mode) and s.st_uid==0 and s.st_gid==0
 assert stat.S_IMODE(s.st_mode)==0o640,(str(p),'permisos distintos: detener')
 raw=p.read_bytes();(R/(p.name+'.original')).write_bytes(raw);(R/(p.name+'.original')).chmod(0o600)
 before.append(dict(path=str(p),modo='0640',uid=s.st_uid,gid=s.st_gid,sha256=hashlib.sha256(raw).hexdigest()))
(R/'antes.json').write_text(json.dumps(before,indent=2))
for p in paths:p.chmod(0o440)
v=subprocess.run(['/usr/sbin/visudo','-c'],capture_output=True,text=True)
(R/'validacion.json').write_text(json.dumps(dict(rc=v.returncode,stdout=v.stdout,stderr=v.stderr),indent=2))
print(v.stdout,v.stderr);v.check_returncode()
H='97d2702d0d28296cf0227f6938dc52c376297e0a582af69cfa08181567200d71'
raw=(B/'auxiliar-revisado.py').read_bytes();assert hashlib.sha256(raw).hexdigest()==H
d=Path('/usr/local/sbin/cf-preparacion-captura');r=Path('/etc/sudoers.d/cf-preparacion-captura')
assert not d.exists() and not d.is_symlink() and not r.exists() and not r.is_symlink()
rule='m4rk ALL=(root) NOPASSWD: /usr/local/sbin/cf-preparacion-captura comprobar, /usr/local/sbin/cf-preparacion-captura capturar 30, /usr/local/sbin/cf-preparacion-captura parar\n'
assert (B/'sudoers.validar').read_text()==rule
created=[]
try:
 with d.open('xb') as f:f.write(raw)
 created.append(d);os.chown(d,0,0);d.chmod(0o755)
 with r.open('x') as f:f.write(rule)
 created.append(r);os.chown(r,0,0);r.chmod(0o440)
 subprocess.run(['/usr/sbin/visudo','-c'],check=True)
 subprocess.run(['/usr/sbin/runuser','-u','m4rk','--','sudo','-n',str(d),'comprobar'],check=True)
 result=dict(ok=True,epoch=time.time(),sha256=H,auxiliar='root:root 0755',sudoers='root:root 0440',reparacion_preexistentes=before,captura_iniciada=False,reversion_auxiliar=str(B/'revertir.py'))
 (B/'resultado.json').open('x').write(json.dumps(result,indent=2))
 print('PREPARACION_CAPTURA_INSTALADA_VERIFICADA')
except Exception:
 for p in reversed(created):p.unlink()
 raise
