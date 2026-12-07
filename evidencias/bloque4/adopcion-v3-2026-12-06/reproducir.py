from pathlib import Path
import hashlib,json,sys
p=Path(__file__).resolve().parent;root=p.parents[2]
for n,h in json.loads((p/'SHA256.json').read_text()).items():
 assert hashlib.sha256((p/n).read_bytes()).hexdigest()==h,n
sys.path.insert(0,str(root/'operacion'))
import diagnostico_ntp as d
import observacion_intervalos as o
j=json.loads((p/'tecnica-seleccion.json').read_text())
decision=json.loads((p/'dictamen-revisado.json').read_text())
actual=j['resultado.json']['fin_medicion_epoch']-j['inicio.json']['inicio_epoch']
assert actual>j['plan.json']['duracion_maxima_s']==240
assert j['resultado.json']['aprobada'] is True and decision['dictamen']=='no_aprobado'
assert decision['hora_integrada_iniciada'] is False
count=0
for t in j['tandas']:
 for role in ('sensor','dc1'):
  data=t[role];assert len(data['muestras'])==8
  for m in data['muestras']:
   r=d.validar(m,data['referencia']);assert r['estado_adquisicion']==d.APTO,r
   count+=1
assert count==48
v=json.loads((p/'vigilantes-seleccion.json').read_text())
for role,rs in v.items():
 assert len(rs)==230
 r=o.auditar(rs,rs[0]['wall_ns']/1e9,rs[-1]['wall_ns']/1e9)
 assert r['ok'],r
start=j['control']['iniciado_epoch'];end=next(x['epoch'] for x in j['eventos'] if x['tipo']=='inicializacion_completa')
assert 0<=end-start<3
table=json.loads((p/'dns-420-a-419.json').read_text());rows=table['intercambios']
extract=root/'evidencias/bloque4/revision-integrada-ntp-dns-2026-12-06/dns-paquetes.json'
assert hashlib.sha256(extract.read_bytes()).hexdigest()==table['extracto_sha256']
packets=json.loads(extract.read_text());used=[]
for x in rows:
 q,r=packets[x['consulta_fila']],packets[x['respuesta_fila']]
 assert q['t_ns']==x['consulta_ns'] and r['t_ns']==x['respuesta_ns']
 assert q['sentido']=='consulta' and r['sentido']=='respuesta'
 assert all(q[k]==r[k]==v for k,v in x['clave_tokens'].items())
 if x['uso_c10']:used.append(x['transaccion_id'])
assert len(rows)==420 and len(used)==len(set(used))==419
assert [x['motivo'] for x in rows if not x['uso_c10']]==['sonda_preflight_v2ctl_fuera_generador']
stop=json.loads((p/'parada-final-verificada.json').read_text());assert stop['rc']==0 and not stop['hora_preparada_o_iniciada']
print(json.dumps(dict(dictamen='no_aprobado',duracion_recalculada_s=actual,consultas=count,lecturas_por_equipo=230,intercambios=420,c10_historico=419,exclusion_preflight=1,hora_iniciada=False)))
