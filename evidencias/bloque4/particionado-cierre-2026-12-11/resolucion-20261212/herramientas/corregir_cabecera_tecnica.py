from pathlib import Path
import argparse,gzip,struct,json,hashlib,shutil,time
ap=argparse.ArgumentParser();ap.add_argument('entrada',type=Path);ap.add_argument('salida',type=Path);a=ap.parse_args()
a.salida.mkdir();(a.salida/'sensor-valid').mkdir()
rows=[]
for src,name in [(a.entrada/'extremo.pcap.gz','extremo.pcap.gz'),(a.entrada/'sensor/live-tecnico.pcap.gz','sensor-valid/live-19700101000000.pcap.gz')]:
 dest=a.salida/name;t=time.monotonic();count=0
 with gzip.open(src,'rb') as fi,gzip.open(dest,'wb',compresslevel=1) as fo:
  h=fi.read(24);assert struct.unpack('<I',h[:4])[0]==0xa1b23c4d
  fo.write(struct.pack('<I',0xa1b2c3d4)+h[4:])
  while True:
   rh=fi.read(16)
   if not rh:break
   sec,frac,n,orig=struct.unpack('<IIII',rh);assert frac<1000000
   body=fi.read(n);assert len(body)==n
   fo.write(rh);fo.write(body);count+=1
 def sha(p):
  h=hashlib.sha256()
  with p.open('rb') as f:
   for b in iter(lambda:f.read(1024**2),b''):h.update(b)
  return h.hexdigest()
 rows.append(dict(origen=str(src),sha_origen=sha(src),destino=name,sha_destino=sha(dest),bytes=dest.stat().st_size,paquetes=count,segundos=time.monotonic()-t))
m=json.loads((a.entrada/'ENTRADAS.json').read_text())
assert rows[0]['paquetes']==m['paquetes_extremo'] and rows[1]['paquetes']==m['paquetes_sensor']
m.update(correccion='Solo cabecera PCAP nano->micro; registros y cuerpos identicos, fracciones escritas originalmente en microsegundos. Se conserva r1.',archivos_verificados=rows)
(a.salida/'ENTRADAS.json').write_text(json.dumps(m,indent=2));print(json.dumps(rows))
