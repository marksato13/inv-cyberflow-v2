"""Reproduccion offline. No red ni ejecucion de generadores."""
from pathlib import Path
import collections,datetime,hashlib,json,statistics,sys,tempfile
p=Path(__file__).resolve().parent;root=p.parents[2]
sys.path.insert(0,str(root/'operacion'))
import diagnostico_ntp as d
import observacion_intervalos as o
import revisar_criterios as rc
read=lambda n:json.loads((p/n).read_text(encoding='utf-8'))
h=read('ejecucion.json');t=read('temporal.json');c=read('criterios.json');inputs=read('c10-entradas.json');counts=read('conteos-entradas.json')
id=h['hora']['resultado-integrado.json']['ejecucion'];g=h['ejecucion'];total=collections.Counter();estados=[]
for tanda in t['tandas']:
 r=d.auditar(tanda['equipos']['sensor'],tanda['equipos']['dc1'],tanda['identidad'],'vip_mismo_reloj')
 for k in ['estado','fallos','insuficiencias','regla']:
  assert r[k]==tanda['decision'][k],(tanda['previsto_epoch'],k)
 estados.append(r['estado'])
 for ms in r['consultas'].values():
  for m in ms:
   total[m['estado_adquisicion']]+=1
   total['adquisiciones_inciertas']+=bool(m.get('adquisicion_incierta'))
assert estados==[d.APTO]*13+['indeterminado']
assert total['rechazada']==3 and total[d.APTO]==221
bad=t['tandas'][-1]['equipos']['dc1']['muestras']
assert [m['i'] for m in bad if 'error' in m]==[5,6,7]
assert 'adquisicion_fin_ns' not in bad[5] and 'adquisicion_fin_ns' not in bad[7]
q=bytes.fromhex(bad[6]['respuesta_hex']);assert q[1]==0 and q[0]>>6==3 and q[12:16]==b'RATE'
assert bad[6]['paquete_tx_hex']==bad[5]['consulta_hex']!=bad[6]['consulta_hex']
for role,rows in t['vigilantes'].items():
 r=o.auditar(rows,rows[0]['wall_ns']/1e9,rows[-1]['wall_ns']/1e9);assert r['ok'],r
 assert len(rows)==1678
# El evaluador C10 real usa proyecciones exactas de sus entradas intermedias.
with tempfile.TemporaryDirectory() as tmp:
 base=Path(tmp);P=base/id;E=P/'registros';G=P/'generador'/id;CAP=base/'captura';(P/'cobertura').mkdir(parents=True);E.mkdir();G.mkdir(parents=True);CAP.mkdir()
 def put(path,v):path.write_text(json.dumps(v),encoding='utf-8')
 put(P/'cobertura/cobertura.json',inputs['cobertura']);put(P/'calidad-contraste-dns.json',inputs['dns'])
 put(CAP/'manifiesto.json',g['manifiesto-archivador.json']);put(G/'manifiesto-fin.json',g['manifiesto-generador.json']);put(E/'lanzamiento.json',g['lanzamiento.json'])
 (E/'preflight-lab.jsonl').write_text('\n'.join(json.dumps(x) for x in inputs['ntp']['preflight']),encoding='utf-8')
 for n,v in inputs['ntp']['fin'].items():(E/n).write_text('\n'.join(v['lineas']),encoding='utf-8')
 c10=rc.c10(P,E,G,CAP)
 for k in ['ok','comprobaciones','falta_evidencia','requiere_duracion_prolongada']:
  assert c10[k]==c['revisados']['criterios']['C10'][k],k
assert c10['ok'] is False
cov=[abs(r['desfase_aparente_s']) for r in inputs['cobertura']['por_transaccion']]
assert len(cov)==263 and round(statistics.median(cov),6)==0.016794
# DNS: mediana descriptiva calculable, pero no cumple la cobertura temporal exigida.
epoch=lambda x:datetime.datetime.fromisoformat(x.replace('Z','+00:00')).timestamp()
a=g['manifiesto-archivador.json'];start,end=epoch(a['inicio']),epoch(a['fin']);pairs=[];ts=[]
for r in inputs['dns']['por_transaccion']:
 v=[r['instantes'][k] for k in ['dc1_consulta','sensor1_consulta_primera','dc1_respuesta','sensor1_respuesta_primera']]
 if r['estado']=='comprobado' and all(start<=x<=end for x in v):pairs.extend([v[0]-v[1],v[2]-v[3]]);ts.append(v[0])
assert len(ts)==86 and min(ts)>start+(end-start)/4
rows=counts['filas'];profiles=collections.Counter(r['perfil'] for r in rows)
assert len(rows)==c['conciliacion']['total']==263
assert dict(profiles)=={k:sum(v.values()) for k,v in c['conciliacion']['por_perfil'].items()}
tramos={tr['id']:{pr:sum(r['perfil']==pr and tr['inicio_s']<=r['inicio_t_s']<tr['fin_s'] for r in rows) for pr in sorted(profiles)} for tr in counts['tramos']}
assert sum(tramos['T1'].values())==263 and all(sum(tramos[x].values())==0 for x in ['T2','T3','T4','T5'])
# Dictamen desde estados documentados y criterios; no reanaliza PCAP ni EVE privados.
assert g['manifiesto-generador.json']['estado']==a['estado']=='incompleta'
assert any(x['tipo']=='parada' for x in g['vigia.jsonl']) and h['supervision']['invalidaciones.jsonl']
merged=dict(c['originales'])
for k,v in c['revisados']['criterios'].items():
 if merged.get(k,{}).get('ok') is None:merged[k]={**merged.get(k,{}),'ok':v.get('ok')}
motivos=['generador:incompleta','archivador:incompleta','vigia:paro','supervision:con_invalidaciones']
motivos+=['criterio:'+k for k in [f'C{i}' for i in range(1,14)]+['C11b'] if merged[k]['ok'] is False]
assert motivos==g['resultado-global.json']['motivos']
assert g['resultado-global.json']['global']=='no_aprobada' and motivos
assert h['hora']['resultado-integrado.json']['reintentos']==0
stop=h['hora']['parada-final-integrada.json'];assert stop['rc']==0 and json.loads(stop['stdout'].splitlines()[-1])=={'parado':'si','fallos':0,'no_verificados':0}
real=g['lanzamiento.json']['real']
result={'ejecucion':id,'dictamen_recalculado_desde_resumenes':'no_aprobada','tandas':len(estados),'consultas':dict(total),'vigilantes_por_equipo':1678,'duracion_generador_s':real['generador_fin_epoch']-real['generador_inicio_epoch'],'por_perfil':dict(profiles),'por_tramo':tramos,'c10':{'ok':c10['ok'],'cobertura_mediana_s':round(statistics.median(cov),6),'dns_n':len(ts),'dns_mediana_descriptiva_s':round(statistics.median(map(abs,pairs)),6),'dns_cobertura_inicio':False,'primer_dns_epoch':min(ts),'ultimo_dns_epoch':max(ts),'inicio_captura_epoch':start,'fin_captura_epoch':end},'motivos':motivos,'parada_cotejada':'si'}
if (p/'SHA256.json').exists():
 for n,digest in read('SHA256.json').items():assert hashlib.sha256((p/n).read_bytes()).hexdigest()==digest,n
if (p/'resultado-esperado.json').exists():assert result==read('resultado-esperado.json')
print(json.dumps(result,ensure_ascii=False,indent=2))
