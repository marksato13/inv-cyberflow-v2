"""Extracto tabular de paquetes DNS: no publica payload ni reconstruye PCAP.

Lee originales inmutables; selección IPv4 población-servidor. Preserva todos los
registros DNS seleccionados, timestamps enteros, multiplicidad y orden físico.
Mapa biyectivo compartido en memoria; se publican tokens, nunca el mapa.
"""
import argparse
from collections import Counter, defaultdict
import gzip
import hashlib
import json
from pathlib import Path
import socket
import struct

MAGIC={b'\xd4\xc3\xb2\xa1':('<',1000),b'\xa1\xb2\xc3\xd4':('>',1000),b'\x4d\x3c\xb2\xa1':('<',1),b'\xa1\xb2\x3c\x4d':('>',1)}

def sha(p):
 h=hashlib.sha256()
 with open(p,'rb') as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 return h.hexdigest()

def registros(p):
 with (gzip.open if str(p).endswith('.gz') else open)(p,'rb') as f:
  g=f.read(24)
  if len(g)!=24 or g[:4] not in MAGIC:raise ValueError('cabecera_pcap')
  e,scale=MAGIC[g[:4]];v1,v2,_,_,snap,link=struct.unpack(e+'HHiIII',g[4:])
  if (v1,v2)!=(2,4) or link not in (1,113,276) or not 0<snap<=16777216:raise ValueError('formato_pcap')
  i=0
  while True:
   h=f.read(16)
   if not h:break
   if len(h)!=16:raise ValueError('registro_truncado')
   sec,sub,cap,orig=struct.unpack(e+'IIII',h)
   if sub*scale>=10**9 or cap>snap or cap>orig:raise ValueError('longitud_o_tiempo')
   b=f.read(cap)
   if len(b)!=cap:raise ValueError('trama_truncada')
   yield i,sec*10**9+sub*scale,b,orig,link
   i+=1

def nombre(b,pos):
 labels=[];seen=set();end=None
 while True:
  if pos in seen or pos>=len(b) or len(seen)>128:raise ValueError('nombre_dns')
  seen.add(pos);n=b[pos]
  if n==0:return b'.'.join(labels),end or pos+1
  if n&192==192:
   if pos+2>len(b):raise ValueError('puntero_dns')
   end=end or pos+2;pos=((n&63)<<8)|b[pos+1];continue
  if n&192 or pos+1+n>len(b):raise ValueError('etiqueta_dns')
  labels.append(b[pos+1:pos+1+n]);pos+=n+1

def paquete(b,orig,link,pobl,server):
 if link==1:
  if len(b)<14:raise ValueError('ethernet_truncado')
  kind=struct.unpack_from('!H',b,12)[0];off=14;vlans=[]
  while kind in (0x8100,0x88a8):
   if off+4>len(b):raise ValueError('vlan_truncada')
   tag,kind=struct.unpack_from('!HH',b,off);vlans.append(tag&4095);off+=4
 elif link==113:
  if len(b)<16:raise ValueError('sll_truncado')
  off=16;kind=struct.unpack_from('!H',b,14)[0];vlans=[]
 else:
  if len(b)<20:raise ValueError('sll2_truncado')
  off=20;kind=struct.unpack_from('!H',b,0)[0];vlans=[]
 if kind!=0x800:return None,'no_ipv4'
 if len(b)<off+20:raise ValueError('ipv4_truncado')
 src,dst=[socket.inet_ntoa(b[off+k:off+k+4]) for k in (12,16)]
 if not ((src in pobl and dst==server) or (dst in pobl and src==server)):return None,'fuera_poblacion'
 ihl=(b[off]&15)*4;total=struct.unpack_from('!H',b,off+2)[0]
 if b[off]>>4!=4 or ihl<20 or total<ihl:raise ValueError('ipv4_invalido')
 proto=b[off+9];frag=struct.unpack_from('!H',b,off+6)[0]
 if frag&0x3fff:raise ValueError('fragmento_poblacion_no_revisable')
 if proto not in (6,17):return None,'no_tcp_udp'
 u=off+ihl
 if len(b)<u+4:raise ValueError('puertos_poblacion_ilegibles')
 sp,dp=struct.unpack_from('!HH',b,u)
 if 53 not in (sp,dp):return None,'no_dns'
 if proto==6:raise ValueError('dns_tcp_no_soportado')
 if len(b)<off+total or len(b)<u+8:raise ValueError('dns_recortado')
 size=struct.unpack_from('!H',b,u+4)[0]
 if size<20 or u+size>off+total:raise ValueError('udp_dns_invalido')
 dns=b[u+8:u+size];ident,flags,qd,an,ns,ar=struct.unpack_from('!6H',dns)
 if qd!=1:raise ValueError('numero_preguntas_no_soportado')
 name,end=nombre(dns,12)
 if end+4>len(dns):raise ValueError('pregunta_truncada')
 qt,qc=struct.unpack_from('!HH',dns,end)
 pos=end+4
 for _ in range(an+ns+ar):
  _,pos=nombre(dns,pos)
  if pos+10>len(dns):raise ValueError('rr_truncado')
  size_rr=struct.unpack_from('!H',dns,pos+8)[0];pos+=10+size_rr
  if pos>len(dns):raise ValueError('rdata_truncada')
 if pos!=len(dns):raise ValueError('bytes_dns_no_declarados')
 return dict(cliente=src if dp==53 else dst,puerto=sp if dp==53 else dp,id=ident,
             nombre=name.hex(),nombre_canonico=name.lower().hex(),qtype=qt,qclass=qc,
             flags=flags,conteos=[qd,an,ns,ar],sentido='respuesta' if flags&0x8000 else 'consulta',
             vlans=vlans,longitud_ip=total,longitud_udp=size,longitud_capturada=len(b),longitud_original=orig),None

def relaciones(filas):
 idx=defaultdict(list)
 for n,x in enumerate(filas):
  if x['referencia']=='sensor':idx[(x['cliente'],x['puerto'],x['id'],x['nombre_canonico'],x['qtype'],x['sentido'])].append((n,x))
 out=[]
 for n,x in enumerate(filas):
  if x['referencia']!='dc1':continue
  candidatos=idx[(x['cliente'],x['puerto'],x['id'],x['nombre_canonico'],x['qtype'],x['sentido'])]
  out.append({'dc1_fila':n,'candidatos_sensor':[{'fila':i,'dc1_menos_sensor_ns':x['t_ns']-s['t_ns']} for i,s in candidatos if abs(x['t_ns']-s['t_ns'])<=500000000]})
 return out

def extraer(sensor,dc1,salida):
 if salida.exists():raise ValueError('salida_existente')
 pobl={f'10.10.20.{i}' for i in range(21,27)};server='10.10.10.20'
 filas=[];fuentes=[];counts=Counter()
 for ref,paths in [('dc1',[dc1]),('sensor',sorted(sensor.glob('*.pcap*')))]:
  if not paths:raise ValueError('referencia_ausente')
  for j,path in enumerate(paths):
   fid=f'{ref}-{j:04d}';before=sha(path);n=0;kept=0
   for i,t,b,orig,link in registros(path):
    n+=1;x,reason=paquete(b,orig,link,pobl,server)
    if x is None:counts[ref+':'+reason]+=1;continue
    filas.append(dict(x,referencia=ref,archivo=fid,registro=i,t_ns=t));kept+=1
   if sha(path)!=before:raise ValueError('original_cambio')
   fuentes.append(dict(id=fid,sha256=before,registros=n,seleccionados=kept))
 antes=relaciones(filas)
 maps={k:{} for k in ('cliente','puerto','id','nombre','nombre_canonico')}
 public=[]
 for x in filas:
  y=dict(x)
  for k,m in maps.items():
   if x[k] not in m:m[x[k]]=f'{k}-{len(m):06d}'
   y[k]=m[x[k]]
  public.append(y)
 despues=relaciones(public)
 if antes!=despues:raise ValueError('emparejamiento_cambio')
 # Cada campo no saneado debe ser idéntico; inversas prueban ausencia de colisión.
 for original,anon in zip(filas,public):
  for k,v in original.items():
   if k in maps:
    inverse={v:k for k,v in maps[k].items()}
    if inverse[anon[k]]!=v:raise ValueError('mapa_no_biyectivo')
   elif anon[k]!=v:raise ValueError('campo_alterado')
 salida.mkdir(parents=True)
 for name,data in [('paquetes.json',public),('relaciones.json',despues),('verificacion.json',dict(
   ejecucion='V2-ARRANQUE-D60-20261206T031336Z',originales_sin_cambios=True,
   filas=len(public),por_referencia=dict(Counter(x['referencia'] for x in public)),
   candidatos_antes_despues_identicos=True,campos_no_saneados_identicos=True,
   mapas_biyectivos=True,fuentes=fuentes,excluidos=dict(counts),
   alcance='proyeccion de paquetes; no PCAP reconstruido; no valida payload ni manifiestos generador',
   margen_candidatos_ns=500000000))]:
  (salida/name).write_text(json.dumps(data,ensure_ascii=True,indent=2)+'\n',encoding='utf-8')
 print(json.dumps({'filas':len(public),'fuentes':len(fuentes),'antes_despues':'identico'}))

if __name__=='__main__':
 ap=argparse.ArgumentParser();ap.add_argument('sensor',type=Path);ap.add_argument('dc1',type=Path);ap.add_argument('salida',type=Path)
 a=ap.parse_args();extraer(a.sensor,a.dc1,a.salida)
