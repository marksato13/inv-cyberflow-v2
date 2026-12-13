import importlib.util,pathlib,subprocess,sys,os,time,json,resource
root=pathlib.Path("/home/uziel/trabajo-cyberflow/cierre-stage-20261212")
spec=importlib.util.spec_from_file_location("a",root/"evidencias/bloque4/particionado-cierre-2026-12-11/cierre_tecnico.py")
a=importlib.util.module_from_spec(spec);spec.loader.exec_module(a)
base=root/"capacidad-nueva-20261212";base.mkdir()
out=[]
for count in [32768,131072]:
 d=base/str(count);d.mkdir();a.preparar(d,count)
 for name,module,args in a.plan(True):
  if name not in ["calidad_copias","calidad_extremo"]:continue
  env=dict(os.environ,CF_SQLITE_MAX_BYTES=str(357912576),TMPDIR=str(d/"tmp"),SQLITE_TMPDIR=str(d/"tmp"))
  def limits():resource.setrlimit(resource.RLIMIT_AS,(4000000*1024,)*2)
  t=time.monotonic();samples=[]
  with (d/(name+".stdout")).open("w") as so,(d/(name+".stderr")).open("w") as se:
   p=subprocess.Popen([sys.executable,"-B",str(root/module),*args],cwd=d,env=env,stdout=so,stderr=se,preexec_fn=limits)
   while p.poll() is None:
    samples.append(dict(s=time.monotonic()-t,bytes=a.bytes_dir(d/"tmp"),**a.observar(p.pid)))
    if time.monotonic()-t>240:p.kill()
    time.sleep(.05)
   p.wait()
  row=dict(conexiones=count,paso=name,rc=p.returncode,duracion_s=time.monotonic()-t,muestras=samples,temporales_finales=a.bytes_dir(d/"tmp"),stderr=(d/(name+".stderr")).read_text()[-1000:])
  out.append(row);(base/"mediciones.json").write_text(json.dumps(out))
print(json.dumps([dict(conexiones=r["conexiones"],paso=r["paso"],rc=r["rc"],pico=max(x["bytes"] for x in r["muestras"]),duracion_s=r["duracion_s"]) for r in out]))
