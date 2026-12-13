from pathlib import Path
import argparse,sys,json,struct,random,time,subprocess,os,hashlib,gzip
from types import SimpleNamespace
ap=argparse.ArgumentParser();ap.add_argument('--codigo',type=Path,required=True);ap.add_argument('--salida',type=Path,required=True);a=ap.parse_args()
root=a.codigo.resolve();out=a.salida.resolve();out.mkdir();ring=out/'anillo';ring.mkdir()
sys.path[:0]=[str(root/'tests'),str(root/'captura')]
from test_comparar_extremo import trama
import archivar_v2 as ar
rng=random.Random(20261212);t0=int(time.time())-30;n=28000;rows=[]
for k in range(3):
 name=time.strftime('live-%Y%m%d%H%M%S.pcap',time.gmtime(t0+10*k));p=ring/name
 with p.open('wb') as f:
  f.write(struct.pack('<IHHIIII',0xa1b2c3d4,2,4,0,0,65535,1))
  for i in range(n):
   ts,data=trama(t0+k*10+i*9/n,carga=1200,ipid=i%65536,seq=100+1200*i)
   data=data[:-1200]+rng.randbytes(1200);f.write(struct.pack('<IIII',int(ts),int(ts%1*1000000),len(data),len(data))+data)
 rows.append(dict(nombre=name,bytes=p.stat().st_size,sha256=ar.sha256(p)))
# Archivo posterior vacío: permite considerar cerrados todos los originales técnicos.
(ring/time.strftime('live-%Y%m%d%H%M%S.pcap',time.gmtime(t0+30))).write_bytes(struct.pack('<IHHIIII',0xa1b2c3d4,2,4,0,0,65535,1))
(out/'eve.json').write_bytes(b'')
(out/'ENTRADAS.json').write_text(json.dumps(dict(archivos=rows,paquetes=3*n,modelo='cola cerrada tecnica incomprimible; sin escritor de servicios; no maximo de drenaje vivo'),indent=2))
worker=out/'worker.py';worker.write_text("""from pathlib import Path
import sys,json
from types import SimpleNamespace
from unittest.mock import patch
sys.path.insert(0,sys.argv[1]+'/captura')
import archivar_v2 as ar
out=Path(sys.argv[2]);a=SimpleNamespace(raiz=str(out/'capturas'),ejecucion='DRENAJE-TECNICO',anillo=str(out/'anillo'),eve=[str(out/'eve.json')],eve_rotada_patron='{ruta}.1',interfaz='nada',margen_previo=60,hasta_epoch=0,margen_final_s=0,libre_minimo_gb=0,cada=.01,comprimir=True)
arch=ar.Archivador(a);(arch.dir/'PARAR').touch()
counter={'utc':'2026-12-12T00:00:00Z','nic_rx_dropped':0,'nic_rx_packets':0}
with patch.object(ar,'contadores',return_value=counter),patch.object(ar,'relojes',return_value={}):rc=arch.correr()
raise SystemExit(rc)
""")
samples=[];start=time.monotonic()
with (out/'stdout').open('w') as so,(out/'stderr').open('w') as se:
 p=subprocess.Popen([sys.executable,'-B',str(worker),str(root),str(out)],stdout=so,stderr=se)
 while p.poll() is None:
  fs=[f for f in out.rglob('*') if f.is_file()]
  mem={}
  try:mem={x.split(':')[0]:int(x.split()[1]) for x in (Path('/proc')/str(p.pid)/'status').read_text().splitlines() if x.startswith(('VmRSS:','VmSize:'))}
  except OSError:pass
  samples.append(dict(s=time.monotonic()-start,bytes=sum(f.stat().st_size for f in fs if f.exists()),bloques=sum(f.stat().st_blocks*512 for f in fs if f.exists()),**mem))
  if time.monotonic()-start>180:p.kill()
  time.sleep(.02)
 p.wait()
man=json.loads((out/'capturas/DRENAJE-TECNICO/manifiesto.json').read_text())
for row in rows:
 assert ar.sha256(ring/row['nombre'])==row['sha256']
 gz=out/'capturas/DRENAJE-TECNICO/pcap'/(row['nombre']+'.gz')
 h=hashlib.sha256()
 with gzip.open(gz,'rb') as f:
  for b in iter(lambda:f.read(1024**2),b''):h.update(b)
 assert h.hexdigest()==row['sha256']
result=dict(rc=p.returncode,segundos=time.monotonic()-start,muestras=samples,originales_conservados=True,hash_descomprimidos_conformes=True,manifiesto=man,alcance='cola tecnica cerrada de84kpaquetes; plazo margen0 solo fixture, no cambia120soperativos; no acredita maximo con escritores vivos ni colas mayores')
(out/'resultados.json').write_text(json.dumps(result));print(json.dumps({k:v for k,v in result.items() if k!='muestras'}))
