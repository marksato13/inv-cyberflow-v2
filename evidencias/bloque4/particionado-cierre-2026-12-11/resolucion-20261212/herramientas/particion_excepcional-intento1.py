from pathlib import Path
import sys,json,struct,gzip,time,subprocess,os,resource
import argparse
ap=argparse.ArgumentParser();ap.add_argument('--codigo',type=Path,required=True);ap.add_argument('--salida',type=Path,required=True);a=ap.parse_args()
root=a.codigo.resolve();out=a.salida.resolve();out.mkdir();(out/'sensor').mkdir()
sys.path.insert(0,str(root/'tests'));from test_comparar_extremo import trama,sensor_de,SERVIDOR,CLIENTE
header=struct.pack('<IHHIIII',0xa1b23c4d,2,4,0,0,65535,1);count=0
with gzip.open(out/'extremo.pcap.gz','wb',compresslevel=1) as e,gzip.open(out/'sensor/live-19700101000000.pcap.gz','wb',compresslevel=1) as s:
 e.write(header);s.write(header)
 def emit(frame):
  global count
  count+=1
  def put(f,row):
   ts,data=row;f.write(struct.pack('<IIII',int(ts),round(ts%1*1000000),len(data),len(data))+data)
  put(e,frame)
  for row in sensor_de([frame]):put(s,row)
 emit(trama(1000,seq=100,flags=2))
 emit(trama(1000.001,origen=SERVIDOR,destino=CLIENTE,po=80,pd=50000,seq=900,ack=101,flags=18))
 emit(trama(1000.002,seq=101,ack=901))
 for i in range(50000):
  emit(trama(1000.003+i*.0001,origen=SERVIDOR,destino=CLIENTE,po=80,pd=50000,seq=901+1200*i,ack=101,carga=1200,ipid=i%65536))
  emit(trama(1000.003+i*.0001+.00004,seq=101,ack=901+1200*(i+1),ipid=i%65536))
 emit(trama(1006,seq=101,ack=60000901,flags=17))
(out/'ENTRADAS.json').write_text(json.dumps(dict(particiones_tcp=1,paquetes_extremo=count,paquetes_sensor=2*count,carga=60000000,segmentos=50000,excepcional_vs_max_solicitado_P3=60000000/4667870,modelo='particion unica tecnica; no trafico experimental')))
rows=[]
for mode in ['memoria','disco']:
 tmp=out/('tmp-'+mode);tmp.mkdir();dest=out/(mode+'.json')
 cmd=[sys.executable,'-B',str(root/'captura/comparar_extremo.py'),'--extremo',str(out/'extremo.pcap.gz'),'--sensor',str(out/'sensor'),'--salida',str(dest),'--margen-s','0']
 if mode=='disco':cmd+=['--temporales',str(tmp)]
 def lim():resource.setrlimit(resource.RLIMIT_AS,(4000000*1024,)*2)
 samples=[];t=time.monotonic();reason=None
 with (out/(mode+'.stdout')).open('w') as so,(out/(mode+'.stderr')).open('w') as se:
  p=subprocess.Popen(cmd,stdout=so,stderr=se,env=dict(os.environ,CF_SQLITE_MAX_BYTES=str(2*1024**3)),preexec_fn=lim)
  while p.poll() is None:
   files={}
   for f in tmp.rglob('*'):
    try:
     if f.is_file():st=f.stat();files[(st.st_dev,st.st_ino)]=(st.st_size,st.st_blocks*512,f.name)
    except OSError:pass
   try:
    for f in (Path('/proc')/str(p.pid)/'fd').iterdir():
     try:
      name=os.readlink(f)
      if 'sqlite' in name or 'etilqs' in name:st=f.stat();files[(st.st_dev,st.st_ino)]=(st.st_size,st.st_blocks*512,name)
     except OSError:pass
    mem={x.split(':')[0]:int(x.split()[1]) for x in (Path('/proc')/str(p.pid)/'status').read_text().splitlines() if x.startswith(('VmRSS:','VmSize:'))}
   except OSError:mem={}
   samples.append(dict(s=time.monotonic()-t,bytes=sum(x[0] for x in files.values()),bloques=sum(x[1] for x in files.values()),files=list(files.values()),**mem))
   if time.monotonic()-t>1800:reason='plazo1800';p.kill()
   time.sleep(.2)
  p.wait()
 rows.append(dict(modo=mode,rc=p.returncode,motivo=reason,segundos=time.monotonic()-t,muestras=samples))
 (out/'resultados.json').write_text(json.dumps(rows))
eq=(out/'memoria.json').exists() and (out/'disco.json').exists() and (out/'memoria.json').read_bytes()==(out/'disco.json').read_bytes()
(out/'equivalencia.json').write_text(json.dumps(dict(identicas=eq,rc=[r['rc'] for r in rows])))
assert eq and all(r['rc']==0 for r in rows)
print('EXCEPCION_CONFORME',eq)
