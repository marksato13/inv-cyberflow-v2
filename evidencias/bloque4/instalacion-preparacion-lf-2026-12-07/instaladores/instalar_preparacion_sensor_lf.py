#!/usr/bin/python3 -I
"""InstalaciÃ³n exclusiva, con reversiÃ³n; no inicia captura."""
import hashlib,json,os,socket,subprocess
from pathlib import Path
H='d280be992a7a634c5e3add91774b2914fc02c8535634abfb335e339e6139805c'
SRC=Path('/home/m4rk/cyberflow-v2/revisiones/PREP-CAPTURA-20261207/cf_preparacion_captura_lf.py')
DST=Path('/usr/local/sbin/cf-preparacion-captura')
RULE=Path('/etc/sudoers.d/cf-preparacion-captura')
B=Path('/var/lib/cyberflow-respaldos/PREP-CAPTURA-20261207-instalacion-lf')
assert os.geteuid()==0,'Ejecutar en root@cyberflow-sensor'
assert socket.gethostname()=='cyberflow-sensor','Equipo distinto: detener'
raw=SRC.read_bytes();assert hashlib.sha256(raw).hexdigest()==H,'Hash distinto'
assert not DST.exists() and not DST.is_symlink() and not RULE.exists() and not RULE.is_symlink(),'No sobrescribir instalaciÃ³n existente'
assert not B.exists(),'Respaldo existente: revisar, no repetir'
for p in (DST.parent,RULE.parent):
 assert not p.is_symlink() and p.stat().st_uid==0 and not p.stat().st_mode&0o022,'Directorio no protegido'
B.mkdir(mode=0o700,parents=True);os.chmod(B,0o700)
(B/'auxiliar-revisado.py').write_bytes(raw)
rule='m4rk ALL=(root) NOPASSWD: /usr/local/sbin/cf-preparacion-captura comprobar, /usr/local/sbin/cf-preparacion-captura capturar 30, /usr/local/sbin/cf-preparacion-captura parar\n'
temp=B/'sudoers.validar';temp.write_text(rule);temp.chmod(0o440)
subprocess.run(['/usr/sbin/visudo','-cf',str(temp)],check=True)
rollback='''#!/usr/bin/python3 -I
import hashlib,os,subprocess
from pathlib import Path
assert os.geteuid()==0
d=Path('/usr/local/sbin/cf-preparacion-captura');r=Path('/etc/sudoers.d/cf-preparacion-captura')
assert hashlib.sha256(d.read_bytes()).hexdigest()==HASH
assert r.read_text()==RULE
subprocess.run([str(d),'parar'],check=True)
r.unlink();d.unlink()
subprocess.run(['/usr/sbin/visudo','-c'],check=True)
print('REVERSION_OK: estado, candados y evidencias conservados')
'''.replace('HASH',repr(H)).replace('RULE',repr(rule))
(B/'revertir.py').write_text(rollback);(B/'revertir.py').chmod(0o700)
created=[]
try:
 with DST.open('xb') as f:f.write(raw)
 created.append(DST);os.chown(DST,0,0);DST.chmod(0o755)
 with RULE.open('x') as f:f.write(rule)
 created.append(RULE);os.chown(RULE,0,0);RULE.chmod(0o440)
 subprocess.run(['/usr/sbin/visudo','-c'],check=True)
 subprocess.run(['/usr/sbin/runuser','-u','m4rk','--','sudo','-n',str(DST),'comprobar'],check=True)
 result=dict(ok=True,host=socket.gethostname(),sha256=H,propietario='root:root',auxiliar_modo='0755',sudoers_modo='0440',regla=rule,captura_iniciada=False,reversion=str(B/'revertir.py'))
 (B/'resultado.json').write_text(json.dumps(result,indent=2))
 print(json.dumps(result,indent=2));print('PREPARACION_CAPTURA_INSTALADA_VERIFICADA')
except Exception:
 for p in reversed(created):p.unlink()
 raise
