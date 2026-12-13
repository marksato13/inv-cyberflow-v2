from pathlib import Path
import subprocess,json,os,time,sys,resource,hashlib
new=Path('/home/uziel/trabajo-cyberflow/cierre-bin-20261212')
old=Path('/home/uziel/trabajo-cyberflow/cierre-stage-20261212')
fixture=Path('/home/uziel/trabajo-cyberflow/cierre-opt-20261212/fixture-49h');valid=fixture/'sensor-valid';valid.mkdir(exist_ok=True)
os.link(fixture/'sensor/live-tecnico.pcap.gz',valid/'live-19700101000000.pcap.gz') if not (valid/'live-19700101000000.pcap.gz').exists() else None
out=new/'medicion-49h-corregida';out.mkdir()
bootstrap=old/'atribucion-sqlite-20261212/medir-anterior-conservado.py'
rows=[]
def sample(pid,tmp,t0):
 files={}
 for f in tmp.rglob('*'):
  try:
   if f.is_file():s=f.stat();files[(s.st_dev,s.st_ino)]=(s.st_size,s.st_blocks*512,f.name)
  except OSError:pass
 fdroot=Path('/proc')/str(pid)/'fd'
 try:
  for fd in fdroot.iterdir():
   try:
    target=os.readlink(fd)
    if 'sqlite' in target or 'etilqs' in target:
     s=fd.stat();files[(s.st_dev,s.st_ino)]=(s.st_size,s.st_blocks*512,target)
   except OSError:pass
 except OSError:pass
 try:mem={x.split(':')[0]:int(x.split()[1]) for x in (Path('/proc')/str(pid)/'status').read_text().splitlines() if x.startswith(('VmRSS:','VmSize:','VmHWM:'))}
 except OSError:mem={}
 return dict(s=time.monotonic()-t0,bytes=sum(x[0] for x in files.values()),bloques=sum(x[1] for x in files.values()),ficheros=list(files.values()),**mem)
for modo,code in [('binario',new),('referencia',old)]:
 for name,module,args in [
  ('copias','captura/copias_espejo.py',['sensor-valid','--detalle-umbral','0']),
  ('extremo','captura/comparar_extremo.py',['--extremo','extremo.pcap.gz','--sensor','sensor-valid'])]:
  case=out/(modo+'-'+name);case.mkdir();tmp=case/'tmp';tmp.mkdir()
  result=case/'salida.json'
  cmd=[sys.executable,'-B',str(bootstrap),str(code),str(case/'dbstat.json'),str(code/module),*args,'--salida',str(result),'--temporales',str(tmp)]
  env=dict(os.environ,CF_SQLITE_MAX_BYTES=str(8*1024**3),TMPDIR=str(tmp),SQLITE_TMPDIR=str(tmp))
  def lim():resource.setrlimit(resource.RLIMIT_AS,(4000000*1024,)*2)
  t=time.monotonic();samples=[];stop=None
  with (case/'stdout').open('w') as so,(case/'stderr').open('w') as se:
   p=subprocess.Popen(cmd,cwd=fixture,env=env,stdout=so,stderr=se,preexec_fn=lim)
   while p.poll() is None:
    m=sample(p.pid,tmp,t);samples.append(m)
    if m['bloques']>12*1024**3:stop='tope_seguridad_ensayo_12GiB'
    if time.monotonic()-t>(1800 if modo=='binario' else 2700):stop='plazo_tecnico_declarado'
    if stop:p.kill()
    time.sleep(.2)
   p.wait()
  row=dict(modo=modo,paso=name,rc=p.returncode,parada=stop,segundos=time.monotonic()-t,muestras=samples,error=(case/'stderr').read_text()[-1200:])
  rows.append(row);(out/'resultados.json').write_text(json.dumps(rows))
print(json.dumps([dict(modo=r['modo'],paso=r['paso'],rc=r['rc'],pico=max(s['bytes'] for s in r['muestras']),segundos=r['segundos']) for r in rows]))
