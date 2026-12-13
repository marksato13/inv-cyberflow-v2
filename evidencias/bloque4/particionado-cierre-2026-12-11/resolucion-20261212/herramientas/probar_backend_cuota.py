from pathlib import Path
import subprocess,json,os,pwd,sys
base=Path(sys.argv[1]);code=Path(sys.argv[2]);assert not base.exists();base.mkdir()
uid=pwd.getpwnam('uziel').pw_uid;gid=pwd.getpwnam('uziel').pw_gid
image=base/'cuota.img';mount=base/'montaje';mount.mkdir()
with image.open('xb') as f:os.posix_fallocate(f.fileno(),0,64*1024**2)
subprocess.run(['/usr/sbin/mkfs.ext4','-q','-F','-m','0',str(image)],check=True)
with image.open('r+b') as f:os.posix_fallocate(f.fileno(),0,64*1024**2);os.fsync(f.fileno())
writer=base/'escribir.py';writer.write_text("""import sys
from pathlib import Path
root=Path(sys.argv[sys.argv.index('--temporales')+1])
for name in ['a','b']:
 with (root/name).open('wb') as f:
  for _ in range(40):f.write(b'x'*1024**2)
""")
mounted=False
try:
 subprocess.run(['mount','-o','loop,nodev,nosuid,noexec',str(image),str(mount)],check=True);mounted=True
 os.chown(base,uid,gid);os.chown(mount,uid,gid)
 sys.path.insert(0,str(code/'operacion'));import plan_cierre as pc
 c=dict(raiz=str(mount),imagen=str(image),montaje_reserva=str(base),cuota_agregada_fs=True,cuota_bytes=64*1024**2,imagen_bytes=64*1024**2,reserva_bytes=1,concurrencia=1,plazo_s=1800,ram_kib=4000000)
 pc.comprobar(pc.contrato(dict(cierre=c)))
 receipt=base/'recibos.jsonl'
 def own():os.setgid(gid);os.setuid(uid)
 cmd=[sys.executable,str(code/'operacion/cotejo_acotado.py'),'--cuota-fs','--montaje-reserva',str(base),'--raiz',str(mount),'--cuota-bytes',str(64*1024**2),'--reserva-bytes','1','--registro',str(receipt),'--',sys.executable,str(writer)]
 x=subprocess.run(cmd,text=True,capture_output=True,preexec_fn=own,timeout=30)
 out=dict(rc=x.returncode,stdout=x.stdout,stderr=x.stderr,contrato=c,recibos=[json.loads(l) for l in receipt.read_text().splitlines()],ficheros={p.name:dict(logicos=p.stat().st_size,bloques=p.stat().st_blocks*512) for p in mount.iterdir() if p.is_file()},imagen_bloques=image.stat().st_blocks*512,prueba='64MiB solo ensayo backend; no cuota operativa')
 assert x.returncode!=0 and out['ficheros']['a']['logicos']==40*1024**2 and 0<out['ficheros']['b']['logicos']<40*1024**2
 assert out['recibos'][0]['cuota_agregada_fs'] is True
finally:
 if mounted:subprocess.run(['umount',str(mount)],check=True)
out['desmontado']=not os.path.ismount(mount);out['loops_restantes']=subprocess.check_output(['/usr/sbin/losetup','-j',str(image)],text=True).strip()
(base/'resultado.json').write_text(json.dumps(out,indent=2));print(json.dumps(out,indent=2))
