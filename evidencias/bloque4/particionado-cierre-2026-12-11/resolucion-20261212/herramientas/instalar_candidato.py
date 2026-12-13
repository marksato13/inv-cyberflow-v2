import pathlib,json,hashlib,tarfile,os,shutil,subprocess,time
root=pathlib.Path(CONFIG["root"])
backup=pathlib.Path("/var/lib/cyberflow-respaldos/preparacion-b86e206-20261212")
archive=pathlib.Path(ARCHIVE)
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
assert sha(archive)==ARCHIVE_HASH,"archivo candidato alterado"
with tarfile.open(archive) as t:
 payload={m.name:t.extractfile(m).read() for m in t.getmembers() if m.isfile()}
assert set(payload)==set(NEW_HASHES)
assert all(hashlib.sha256(v).hexdigest()==NEW_HASHES[n] for n,v in payload.items())
def current():
 return {n:sha(root/n) if (root/n).is_file() else None for n in CONFIG["archivos"] if n!="VERSION"}
expected={n:(v["sha256"] if v else None) for n,v in CONFIG["archivos"].items() if n!="VERSION"}
if ACTION=="respaldar":
 assert current()==expected,"cambio concurrente de codigo"
 assert not backup.exists(),"respaldo ya existente"
 backup.mkdir(parents=True)
 meta={}
 for n in payload:
  p=root/n
  if p.exists():
   assert not p.is_symlink()
   s=p.stat();dest=backup/n;dest.parent.mkdir(parents=True,exist_ok=True)
   shutil.copy2(p,dest)
   meta[n]={"presente":True,"uid":s.st_uid,"gid":s.st_gid,"modo":s.st_mode&0o777,"sha256":sha(p)}
  else:meta[n]={"presente":False}
 (backup/"meta.json").write_text(json.dumps(meta,indent=2))
 print(json.dumps({"accion":ACTION,"ok":True,"respaldo":str(backup),"archivos":len(meta)}))
elif ACTION=="instalar":
 meta=json.loads((backup/"meta.json").read_text())
 assert current()==expected,"cambio posterior al respaldo"
 for n,data in payload.items():
  p=root/n;p.parent.mkdir(parents=True,exist_ok=True)
  tmp=p.with_name(p.name+".uziel-b86e206.tmp")
  assert not tmp.exists()
  tmp.write_bytes(data)
  m=meta[n]
  uid,gid,mode=(m["uid"],m["gid"],m["modo"]) if m["presente"] else (root.stat().st_uid,root.stat().st_gid,0o644)
  os.chown(tmp,uid,gid);os.chmod(tmp,mode);os.replace(tmp,p)
 print(json.dumps({"accion":ACTION,"ok":True,"hashes":{n:sha(root/n) for n in payload}}))
elif ACTION=="verificar":
 assert all(sha(root/n)==h for n,h in NEW_HASHES.items()),"hash instalado incorrecto"
 for n in payload:
  if n.endswith(".py"):compile((root/n).read_text(),str(root/n),"exec")
 subprocess.run(["bash","-n",str(root/"operacion/cerrar_v2.sh")],check=True)
 subprocess.run(["bash","-n",str(root/"operacion/lanzar_v2.sh")],check=True)
 checks={}
 for n in ["captura/comparar_extremo.py","captura/copias_espejo.py","operacion/cotejo_acotado.py","operacion/v2ctl.py","operacion/vigia_v2.py","operacion/presupuesto_vivo.py","operacion/plan_cierre.py"]:
  p=subprocess.run(["python3","-B",str(root/n),"--help"],capture_output=True,text=True)
  checks[n]=p.returncode
 assert all(v==0 for v in checks.values()),checks
 print(json.dumps({"accion":ACTION,"ok":True,"cli_rc":checks,"version_base":(root/"VERSION").read_text().strip()}))
elif ACTION=="revertir":
 meta=json.loads((backup/"meta.json").read_text())
 for n,m in meta.items():
  p=root/n
  if m["presente"]:
   shutil.copy2(backup/n,p);os.chown(p,m["uid"],m["gid"]);os.chmod(p,m["modo"])
   assert sha(p)==m["sha256"]
  else:
   if p.exists():p.unlink()
 print(json.dumps({"accion":ACTION,"ok":True}))
else:raise ValueError(ACTION)
