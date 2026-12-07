from pathlib import Path
import sys,json,gzip,struct,hashlib,collections,statistics
base=Path('/home/m4rk/cyberflow-v2');sys.path.insert(0,str(base/'codigo/captura'))
import cobertura_v2 as c
id='V2-ADQV3-D60-20261207T040636Z';P=base/'pruebas'/id;CAP=base/'capturas'/id
files=sorted((P/'generador'/id).glob('transacciones-*.jsonl'));txs=[json.loads(l) for f in files for l in f.read_text().splitlines()]
es,cs,index=c.preparar(txs);meta={};ntps=[];sources={};amb=[];hashes={str(f.relative_to(base)):hashlib.sha256(f.read_bytes()).hexdigest() for f in files}
tokens={}
def tok(ip):
 if ip not in tokens:tokens[ip]='IP'+str(len(tokens)+1)
 return tokens[ip]
for f in sorted((CAP/'pcap').glob('*pcap*')):
 hashes[str(f.relative_to(base))]=hashlib.sha256(f.read_bytes()).hexdigest()
 with (gzip.open(f,'rb') if f.suffix=='.gz' else f.open('rb')) as stream:
  hdr=stream.read(24);order,scale={b'\xd4\xc3\xb2\xa1':('<',1000000),b'\xa1\xb2\xc3\xd4':('>',1000000),b'\x4d\x3c\xb2\xa1':('<',1000000000),b'\xa1\xb2\x3c\x4d':('>',1000000000)}[hdr[:4]]
  num=0
  while True:
   head=stream.read(16)
   if not head:break
   sec,sub,n,orig=struct.unpack(order+'IIII',head);raw=stream.read(n);num+=1;ts=sec+sub/scale
   packet=c.decodificar(ts,raw)
   if not packet:continue
   if packet['proto']=='udp' and (packet['po']==123 or packet['pd']==123):
    q=packet['carga']
    ntps.append(dict(sec=sec,sub=sub,escala=scale,ts=ts,origen=packet['origen'],destino=packet['destino'],po=packet['po'],pd=packet['pd'],longitud=len(q),ntp_hex=q.hex(),fichero=f.name,fila=num))
   assigned=c.asignar(packet,index)
   if not assigned:continue
   co,sent=assigned
   k=(packet['proto'],packet['origen'],packet['po'],packet['destino'],packet['pd']);inv=(k[0],k[3],k[4],k[1],k[2]);cands=[]
   for key in (k,inv):
    for candidate in index.get(key,([],0,[]))[2]:
     if candidate['inicio']-c.MARGEN<=ts<=candidate['fin']+c.MARGEN:cands.append(candidate)
   if len(cands)>1:amb.append(dict(ts=ts,candidatos=len(cands),ids=[co['txs'][0]['t']['transaccion_id']]))
   if sent==0:
    meta.setdefault(id if False else co['txs'][0]['t']['transaccion_id'],[]).append(dict(ts=ts,sec=sec,sub=sub,escala=scale,pcap=f.name,fila=num,paquete_sha256=hashlib.sha256(raw).hexdigest(),proto=packet['proto'],origen=tok(packet['origen']),destino=tok(packet['destino']),po=packet['po'],pd=packet['pd'],flags=packet.get('flags'),seq=packet.get('seq'),payload_bytes=len(packet.get('carga',b'')),dns_id=struct.unpack('!H',packet['carga'][:2])[0] if packet['proto']=='udp' and len(packet.get('carga',b''))>=2 else None,candidatos=len(cands)))
   c.observar(co,sent,packet)
for co in cs:c.atribuir(co)
original=json.loads((P/'cobertura/cobertura.json').read_text());old={r['transaccion_id']:r for r in original['por_transaccion']}
rows=[]
for e in es:
 r=e['r'];t=e['t'];delta=r['desfase_aparente_s'];assert delta==old[t['transaccion_id']]['desfase_aparente_s']
 picked=[x for x in meta.get(e['c']['txs'][0]['t']['transaccion_id'],[]) if x['ts']-e['inicio']==delta]
 assert picked,(t['transaccion_id'],delta)
 rows.append(dict(transaccion_id=t['transaccion_id'],perfil=t['perfil'],protocolo=t['protocolo'],inicio_utc=t['inicio_utc'],inicio_epoch=e['inicio'],fin_utc=t['fin_utc'],desfase_aparente_s=delta,conexion_reutilizada=r['conexion_reutilizada'],rango_peticion=r.get('rango_peticion'),dns_id=t.get('dns_id'),origen=tok(t['origen_ip']),destino=tok(t['destino_ip']),origen_puerto=t.get('origen_puerto'),destino_puerto=t.get('destino_puerto'),paquetes_marca=picked))
out={'ejecucion':id,'filas':rows,'ambiguedades_paquetes':amb,'ntp_paquetes':ntps,'hashes_originales':hashes,'cobertura_original_sha256':hashlib.sha256((P/'cobertura/cobertura.json').read_bytes()).hexdigest(),'margen_emparejamiento_s':c.MARGEN,'recalculado_original_igual':True,'pcap_ficheros':len(hashes)-len(files),'errores':[]}
print(json.dumps(out))
