"""Reproduce la seleccion saneada; no accede al laboratorio ni genera trafico."""
from pathlib import Path
import collections,datetime,hashlib,json,statistics,sys,subprocess
p=Path(__file__).resolve().parent;root=p.parents[2]
read=lambda n:json.loads((p/n).read_text(encoding='utf-8'))
j=read('c10-marcas-reconstruidas.json');rows=j['filas'];assert len(rows)==263 and j['pcap_ficheros']==234
assert j['recalculado_original_igual'] and not j['ambiguedades_paquetes']
precisions=set();errors=[]
for r in rows:
 start=datetime.datetime.fromisoformat(r['inicio_utc'].replace('Z','+00:00'))
 assert start.timestamp()==r['inicio_epoch']
 start_ns=int(start.timestamp())*10**9+start.microsecond*1000
 for m in r['paquetes_marca']:
  assert m['ts']==m['sec']+m['sub']/m['escala']
  assert m['ts']-r['inicio_epoch']==r['desfase_aparente_s']
  assert m['candidatos']==1 and m['origen']==r['origen'] and m['destino']==r['destino']
  assert m['po']==r['origen_puerto'] and m['pd']==r['destino_puerto']
  if r['protocolo']=='dns':assert m['dns_id']==r['dns_id']
  exact_ns=m['sec']*10**9+m['sub']*(10**9//m['escala'])-start_ns
  errors.append(abs(exact_ns/1e9-r['desfase_aparente_s']))
  precisions.add(m['escala'])
assert precisions=={1000000} and max(errors)<1e-6
mid=sorted(rows,key=lambda x:abs(x['desfase_aparente_s']))[131]
assert mid['transaccion_id'].endswith('P1-000000011')
assert round(statistics.median(abs(r['desfase_aparente_s']) for r in rows),6)==.016794
assert all(r['desfase_aparente_s']<0 for r in rows)
ntp=read('ntp-concurrencia.json')['filas'];rates=[x for x in ntp if x['codigo_kod']=='RATE']
assert len(rates)==2 and all(x['origen']=='VIP10' and x['destino']=='DC1' and x['stratum']==0 and x['leap']==3 for x in rates)
q1=next(x for x in ntp if x['origen']=='DC1' and x['po']==59423 and x['sec']==1796617576)
q2=next(x for x in ntp if x['origen']=='DC1' and x['po']==38084)
separation=(q2['sec']-q1['sec'])+(q2['sub']-q1['sub'])/1e6
assert abs(separation-.431712)<1e-12
assert rates[0]['originate_hex']==q2['transmit_hex']
packets=read('dns-paquetes.json');links=read('dns-enlaces-c10.json');rel=read('dns-relaciones.json');verify=read('dns-verificacion.json')
assert len(packets)==522 and collections.Counter(x['referencia'] for x in packets)=={'dc1':174,'sensor':348}
sys.path.insert(0,str(root/'captura'));from extraer_dns_revision import relaciones
assert relaciones(packets)==rel
assert verify['originales_sin_cambios'] and verify['candidatos_antes_despues_identicos']
old=json.loads((p.parent/'hora-adquisicion-v3-2026-12-06/c10-entradas.json').read_text())['dns']['por_transaccion'];old={x['transaccion_id']:x for x in old}
assert len(links['enlaces'])==len(old)==86
for x in links['enlaces']:
 vals=[]
 for key,ids in x['filas'].items():
  assert ids
  for i in ids:
   v=packets[i];vals.append(v)
   assert abs(v['t_ns']-round(old[x['transaccion_id']]['instantes'][key]*1e9))<=links['tolerancia_conversion_float_ns']
 for key in ['cliente','puerto','id','nombre_canonico','qtype']:assert len({v[key] for v in vals})==1
plan=read('comprobacion-acotada.json');assert plan['duracion_maxima_total_s']==240 and not plan['hora_integrada'] and plan['reintentos']==0
slots=plan['ntp']['offsets_envio_s'];assert len(slots)==8 and all(b-a==16 for a,b in zip(slots,slots[1:]))
a,b=plan['captura_relativa_s'];dns=plan['dns']['offsets_envio_s'];assert len(dns)==32 and min(dns)<=a+(b-a)/4 and max(dns)>=a+3*(b-a)/4 and b<240
arch=read('archivador-intervalos.json');assert arch['eventos'][0]['hasta_epoch']==0 and arch['hasta_max_epoch']==1796624280
# Reproduce tambien el dictamen conservado con los modulos del checkout.
r=subprocess.run([sys.executable,str(p.parent/'hora-adquisicion-v3-2026-12-06/reproducir.py')],capture_output=True,text=True);assert r.returncode==0,r.stderr
assert json.loads(r.stdout)['dictamen_recalculado_desde_resumenes']=='no_aprobada'
if (p/'SHA256.json').exists():
 for n,digest in read('SHA256.json').items():assert hashlib.sha256((p/n).read_bytes()).hexdigest()==digest,n
result={'c10_cobertura_mediana_s':.016794,'fila_mediana':mid['transaccion_id'],'filas_cobertura':263,'error_max_float_frente_marcas_enteras_ns':round(max(errors)*1e9,3),'separacion_consultas_dc1_s':separation,'rate_observados':2,'dns_filas':522,'dns_transacciones_c10':86,'dictamen_historico':'no_aprobada','plan_acotado':'coherente_solo_offline_no_ejecutado'}
if (p/'resultado-esperado.json').exists():assert result==read('resultado-esperado.json')
print(json.dumps(result,indent=2))
