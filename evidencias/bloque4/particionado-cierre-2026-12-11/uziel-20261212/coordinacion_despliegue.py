from pathlib import Path
import subprocess,json,time
p=Path.home()/"trabajo-cyberflow/v2-uziel-cierre-20261212";d=p/"evidencias/bloque4/particionado-cierre-2026-12-11/uziel-20261212"
plan=json.loads((d/"plan-despliegue.json").read_text())
pre=json.loads((d/"preflight-instalado.json").read_text())
installer=(d/"instalar_overlay.py").read_text()
archive=p.parent/"cierre-31f152f-candidato.tar"
key="/home/uziel/.ssh/id_ed25519_cyberflow_vms"
hosts=[("bastion",None),("sensor1","10.10.60.11"),("clientes","10.10.20.20"),("dc1","10.10.10.20")]
remote_archive="/home/uziel/cierre-31f152f-candidato.tar"
(d/"despliegue-rechazo-precondicion-31f152f.json").write_bytes((d/"despliegue.json").read_bytes())
result={"inicio":time.time(),"pasos":[],"ok":False,"experimentos":False};backed=[];started=False
def save():(d/"despliegue.json").write_text(json.dumps(result,indent=2))
def execute(name,ip,action):
 config=pre[name]["resultado"];config["archivos"].setdefault("CIERRE-PARTICIONADO.json",None)
 args=["sudo","-n","python3","-"] if ip is None else ["ssh","-o","BatchMode=yes","-o","StrictHostKeyChecking=yes","-o","ForwardAgent=no","-i",key,"uziel@"+ip,"sudo -n python3 -"]
 prefix="CONFIG="+repr(config)+"\nARCHIVE="+repr(str(archive) if ip is None else remote_archive)+"\nARCHIVE_HASH="+repr(plan["archivo_sha256"])+"\nNEW_HASHES="+repr(plan["archivos"])+"\nACTION="+repr(action)+"\n"
 r=subprocess.run(args,input=prefix+installer,capture_output=True,text=True,timeout=60)
 row={"equipo":name,"accion":action,"rc":r.returncode,"resultado":json.loads(r.stdout) if r.returncode==0 else None,"error":r.stderr}
 result["pasos"].append(row);save()
 print(name,action,r.returncode,flush=True)
 if r.returncode: raise RuntimeError(name+":"+action+":"+r.stderr[-700:])
try:
 for name,ip in hosts:
  assert pre[name]["rc"]==0 and not pre[name]["resultado"]["procesos_conflictivos"]
  if ip:
   subprocess.run(["scp","-q","-o","BatchMode=yes","-o","StrictHostKeyChecking=yes","-i",key,str(archive),"uziel@"+ip+":"+remote_archive],check=True,timeout=45)
 for name,ip in hosts:execute(name,ip,"respaldar");backed.append((name,ip))
 started=True
 for name,ip in hosts:execute(name,ip,"instalar")
 for name,ip in hosts:execute(name,ip,"verificar")
 # El arnes fabrica entradas propias; el bloque, comparadores y extractor son los INSTALADOS.
 code=(d/"integracion_cierre.py").read_text().replace('codigo/"evidencias/bloque4/particionado-cierre-2026-12-11/cierre_tecnico.py"','ROOT/"evidencias/bloque4/particionado-cierre-2026-12-11/cierre_tecnico.py"')
 stage="/home/uziel/trabajo-cyberflow/cierre-stage-20261212"
 script="__name__='validacion_instalada'\n__file__="+repr(stage+"/evidencias/bloque4/particionado-cierre-2026-12-11/uziel-20261212/integracion_cierre.py")+"\n"+code+"\nr=ejecutar(Path('/home/m4rk/cyberflow-v2/codigo'))\nprint(json.dumps(r))\nassert len(r['pasos'])==10 and all(x['rc']==0 for x in r['pasos']) and len(r['cuotas'])==2\n"
 args=["ssh","-o","BatchMode=yes","-o","StrictHostKeyChecking=yes","-o","ForwardAgent=no","-i",key,"uziel@10.10.60.11","sudo -n python3 -B -"]
 r=subprocess.run(args,input=script,capture_output=True,text=True,timeout=260)
 if r.stdout:
  (d/"integracion-instalada.json").write_text(r.stdout)
 result["integracion_instalada_rc"]=r.returncode;result["integracion_instalada_stderr"]=r.stderr
 if r.returncode:raise RuntimeError("integracion instalada fallo:"+r.stderr[-700:])
 result["ok"]=True
except Exception as e:
 result["error"]=str(e)
 if started:
  for name,ip in reversed(backed):
   try:execute(name,ip,"revertir")
   except Exception as er:result.setdefault("errores_reversion",[]).append(str(er))
finally:
 result["fin"]=time.time();save()
print(json.dumps({"ok":result["ok"],"error":result.get("error"),"integracion_instalada_rc":result.get("integracion_instalada_rc"),"errores_reversion":result.get("errores_reversion",[])},indent=2))
