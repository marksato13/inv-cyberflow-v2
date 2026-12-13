from pathlib import Path
import json,gzip,struct,sys,random,time
import argparse
ap=argparse.ArgumentParser();ap.add_argument("--codigo",type=Path,required=True);ap.add_argument("--plan",type=Path,required=True);ap.add_argument("--salida",type=Path,required=True);ap.add_argument("--orden",type=Path);a=ap.parse_args()
root=a.codigo.resolve();sys.path.insert(0,str(root/"tests"))
from test_comparar_extremo import trama,sensor_de,SERVIDOR
src=a.plan.resolve();dest=a.salida.resolve();dest.mkdir();(dest/"sensor").mkdir()
conns={}
files={f.name:f for f in src.rglob("transacciones-*.jsonl")}
orden=json.loads(a.orden.read_text())["orden"] if a.orden else sorted(files)
assert set(orden)==set(files) and len(orden)==len(files)
for f in [files[n] for n in orden]:
 for line in f.open():
  r=json.loads(line)
  if r["accion"]=="dns":continue
  k=(r["perfil"],r["conexion_n"])
  v=conns.setdefault(k,dict(bytes=0,t=r["inicio_t_s"],ip=r["origen_ip"],acciones=0))
  v["bytes"]+=r.get("bytes_solicitados") or 0;v["acciones"]+=1
rng=random.Random(20261212);ext=0;sen=0;body=0
header=struct.pack("<IHHIIII",0xa1b2c3d4,2,4,0,0,65535,1)
with gzip.open(dest/"extremo.pcap.gz","wb",compresslevel=1) as e,gzip.open(dest/"sensor/live-19700101000000.pcap.gz","wb",compresslevel=1) as s:
 e.write(header);s.write(header)
 def write(ts,data):
  global ext,sen
  def rec(ts,data):return struct.pack("<IIII",int(ts),int((ts%1)*1000000),len(data),len(data))+data
  e.write(rec(ts,data));ext+=1
  for st,sd in sensor_de([(ts,data)]):s.write(rec(st,sd));sen+=1
 for idx,((perfil,n),v) in enumerate(conns.items()):
  t=1000+v["t"];port=40000+idx%15000;isn=100+(idx%1000000)*16;ip=v["ip"]
  def frame(delta,server=False,seq=0,ack=0,flags=16,carga=0,ipid=0):
   ts,data=trama(t+delta,origen=SERVIDOR if server else ip,destino=ip if server else SERVIDOR,po=80 if server else port,pd=port if server else 80,seq=seq,ack=ack,flags=flags,carga=carga,ipid=ipid%65536)
   if carga:data=data[:-carga]+rng.randbytes(carga)
   write(ts,data)
  frame(0,seq=isn,flags=2);frame(.001,True,seq=900,ack=isn+1,flags=18);frame(.002,seq=isn+1,ack=901)
  seq=901;dt=.003;remaining=v["bytes"]+512+128*v["acciones"];body+=remaining
  while remaining:
   size=min(1200,remaining);frame(dt,True,seq=seq,ack=isn+1,carga=size,ipid=int(dt*1e6))
   seq+=size;frame(dt+.00004,seq=isn+1,ack=seq,ipid=int(dt*1e6)+1)
   dt+=.0001;remaining-=size
  frame(dt,seq=isn+1,ack=seq,flags=17)
manifest=dict(orden_entradas=orden,conexiones=len(conns),paquetes_extremo=ext,paquetes_sensor=sen,bytes_carga_tecnica=body,ficheros={str(f.relative_to(dest)):f.stat().st_size for f in dest.rglob("*") if f.is_file()},modelo="Plan real con latencia cero/exito inyectado; segmentacion tecnica1200 B, un ACK por segmento, sobrecoste conservador fijo. Entropia pseudorandom. No equivale al trafico real ni garantiza una cota de retransmisiones.",concurrentes=1)
(dest/"ENTRADAS.json").write_text(json.dumps(manifest,indent=2));print(json.dumps(manifest))
