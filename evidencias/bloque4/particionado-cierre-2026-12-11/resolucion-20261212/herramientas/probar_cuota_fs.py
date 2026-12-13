from pathlib import Path
import subprocess,json,os,errno
b=Path('/home/uziel/trabajo-cyberflow/cuota-agregada-tecnica-20261212')
assert not b.exists();b.mkdir()
image=b/'cuota.img';mount=b/'montaje';mount.mkdir()
with image.open('xb') as f:f.truncate(64*1024**2)
subprocess.run(['/usr/sbin/mkfs.ext4','-q','-F','-m','0',str(image)],check=True)
mounted=False
try:
 subprocess.run(['mount','-o','loop,nodev,nosuid,noexec',str(image),str(mount)],check=True);mounted=True
 code="""import resource,json,errno,sys
from pathlib import Path
resource.setrlimit(resource.RLIMIT_FSIZE,(48*1024**2,)*2)
p=Path(sys.argv[1]);e=None
try:
 for n in ['a','b']:
  with (p/n).open('wb') as f:
   for _ in range(40):f.write(b'x'*1024**2)
except OSError as exc:e=exc.errno
print(json.dumps(dict(errno=e,ficheros={f.name:dict(logicos=f.stat().st_size,bloques=f.stat().st_blocks*512) for f in p.iterdir() if f.is_file()})))
raise SystemExit(0 if e==errno.ENOSPC else 1)
"""
 r=subprocess.run(['python3','-c',code,str(mount)],capture_output=True,text=True,timeout=30)
 st=os.statvfs(mount)
 out=dict(prueba='cota agregada ext4 en imagen de 64MiB; no propuesta operativa',rc=r.returncode,resultado=json.loads(r.stdout),capacidad_fs=st.f_blocks*st.f_frsize,libre_fs=st.f_bavail*st.f_frsize,imagen_bytes=image.stat().st_size)
 assert r.returncode==0,r.stderr
finally:
 if mounted:subprocess.run(['umount',str(mount)],check=True)
out['montaje_detenido']=not os.path.ismount(mount)
out['loops_restantes']=subprocess.check_output(['/usr/sbin/losetup','-j',str(image)],text=True).strip()
(b/'resultado.json').write_text(json.dumps(out,indent=2));print(json.dumps(out,indent=2))
