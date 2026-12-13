from pathlib import Path
import os,subprocess,json
base=Path('/srv/cf-datos/reproduccion-uziel-20261212')
image=base/'cuota-propuesta-4GiB.img';mount=base/'montaje-cuota-propuesta';assert not image.exists() and not mount.exists();mount.mkdir()
size=4*1024**3
with image.open('xb') as f:f.truncate(size)
subprocess.run(['/usr/sbin/mkfs.ext4','-q','-F','-m','0',str(image)],check=True)
with image.open('r+b') as f:os.posix_fallocate(f.fileno(),0,size);os.fsync(f.fileno())
mounted=False
try:
 subprocess.run(['mount','-o','loop,nodev,nosuid,noexec',str(image),str(mount)],check=True);mounted=True
 s=os.statvfs(mount)
 out=dict(imagen_logicos=size,imagen_fisicos=image.stat().st_blocks*512,fs_capacidad=s.f_blocks*s.f_frsize,fs_libre_usable=s.f_bavail*s.f_frsize,reservados_fs=(s.f_bfree-s.f_bavail)*s.f_frsize,fuente='ext4 nuevo -m0, preasignacion tras mkfs; instrumento en bastion, no cuota operativa deSensor')
finally:
 if mounted:subprocess.run(['umount',str(mount)],check=True)
out.update(desmontado=not os.path.ismount(mount),loops_restantes=subprocess.check_output(['/usr/sbin/losetup','-j',str(image)],text=True).strip())
(base/'cuota-propuesta-4GiB.json').write_text(json.dumps(out,indent=2));print(json.dumps(out))
