from pathlib import Path
import sys,subprocess,json,os,pwd,hashlib
root=Path(sys.argv[1]).resolve();base=Path(sys.argv[2]).resolve();assert not base.exists();base.mkdir()
image=base/'cuota.img';mount=base/'cuota';mount.mkdir()
with image.open('xb') as f:f.truncate(64*1024**2)
subprocess.run(['/usr/sbin/mkfs.ext4','-q','-F','-m','0',str(image)],check=True)
with image.open('r+b') as f:os.posix_fallocate(f.fileno(),0,64*1024**2);os.fsync(f.fileno())
uid=pwd.getpwnam('uziel').pw_uid;gid=pwd.getpwnam('uziel').pw_gid
os.chown(base,uid,gid)
fixture=base/'fixture';fixture.mkdir();os.chown(fixture,uid,gid)
contract=dict(cierre=dict(raiz=str(mount),imagen=str(image),montaje_reserva=str(base),cuota_agregada_fs=True,cuota_bytes=64*1024**2,imagen_bytes=64*1024**2,reserva_bytes=1,concurrencia=1,plazo_s=1800,ram_kib=4000000))
source_root=Path(sys.argv[3]).resolve() if len(sys.argv)>3 else root
source=(source_root/'evidencias/bloque4/particionado-cierre-2026-12-11/uziel-20261212/integracion_cierre.py').read_text()
source=source.replace('ROOT = Path(__file__).resolve().parents[4]','ROOT = Path('+repr(str(source_root))+')')
source=source.replace('import tempfile','import tempfile\nfrom contextlib import nullcontext')
source=source.replace('with tempfile.TemporaryDirectory(prefix="cf-integracion-") as td:','with nullcontext('+repr(str(fixture))+') as td:')
needle='        bin=d/"bin"; bin.mkdir()'
source=source.replace(needle,"        plan="+repr(contract)+"\n        rawplan=json.dumps(plan,sort_keys=True).encode()\n        (p/'registros/presupuesto-plan.json').write_bytes(rawplan)\n        (p/'registros/presupuesto-plan.sha256').write_text(__import__('hashlib').sha256(rawplan).hexdigest())\n"+needle)
worker=base/'worker.py';worker.write_text("__name__='integracion_nueva'\n"+source+"\nr=ejecutar(Path('/home/m4rk/cyberflow-v2/codigo'))\nPath("+repr(str(base/'resultado-bloque.json'))+").write_text(json.dumps(r,indent=2))\nassert r['rc_bloque']==0 and len(r['pasos'])==10 and all(p['rc']==0 for p in r['pasos']) and len(r['cuotas'])==2 and all(q['cuota_agregada_fs'] for q in r['cuotas'])\n")
mounted=False
try:
 subprocess.run(['mount','-o','loop,nodev,nosuid,noexec',str(image),str(mount)],check=True);mounted=True;os.chown(mount,uid,gid)
 def own():os.setgid(gid);os.setuid(uid)
 x=subprocess.run([sys.executable,'-B',str(worker)],text=True,capture_output=True,env=dict(os.environ,PYTHONDONTWRITEBYTECODE='1'),timeout=240)
 (base/'stdout').write_text(x.stdout);(base/'stderr').write_text(x.stderr);rc=x.returncode
finally:
 if mounted:subprocess.run(['umount',str(mount)],check=True)
receipt=dict(rc=rc,desmontado=not os.path.ismount(mount),loops_restantes=subprocess.check_output(['/usr/sbin/losetup','-j',str(image)],text=True).strip(),alcance='bloque analitico literal cerrar_v2 con expansion real de heredoc, nueva cuota FS64MiB tecnica;32conexiones; no trafico ni cierre vivo')
(base/'recibo.json').write_text(json.dumps(receipt,indent=2));print(json.dumps(receipt));raise SystemExit(rc)
