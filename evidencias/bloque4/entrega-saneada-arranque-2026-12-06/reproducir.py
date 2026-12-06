"""Offline, Python >=3.12, biblioteca estandar. No SSH, no generadores."""
import json,hashlib,statistics,collections,datetime,math
from pathlib import Path
B=Path(__file__).resolve().parent
read=lambda n:json.loads((B/n).read_text(encoding='utf-8'))
def comparar(a,b):
 lo,hi,w=b[0]-a[2],b[2]-a[0],b[1]-a[1]
 residual=[w-hi,w-lo]
 estado=('discontinuidad_demostrada' if residual[0]>50000 or residual[1]<-50000 else 'insuficiente' if lo<=0 or a[2]-a[0]>50000 or b[2]-b[0]>50000 or residual[0]<-50000 or residual[1]>50000 else 'valida')
 return estado,[lo,hi],w,residual
T=read('temporal.json');R=read('resultado.json');C=read('configuracion.json');P=read('parada.json')
for host in ('sensor','dc1'):
 for m in T[host]:
  estado,raw,w,residual=comparar(m['adquisicion_inicio_ns'],m['adquisicion_fin_ns'])
  e=m['comparacion_relojes']
  assert (estado,raw,w,residual)==(e['estado'],e['delta_raw_intervalo_ns'],e['delta_realtime_ns'],e['residual_intervalo_ns'])
  assert m['bracket_inicio_ns']==m['adquisicion_inicio_ns'][2]-m['adquisicion_inicio_ns'][0]
 assert len(T[host])==8
m=T['sensor'][6];assert m['bracket_inicio_ns']==102315 and m['comparacion_relojes']['residual_intervalo_ns']==[-178,102280]
assert T['sensor'][5]['comparacion_relojes']['estado']==T['sensor'][7]['comparacion_relojes']['estado']=='valida'
validas={h:sum('error' not in m for m in T[h]) for h in ('sensor','dc1')}
assert validas=={'sensor':7,'dc1':8}
# Regla de integridad de tanda: ninguna muestra errada puede aprobarse.
estado='indeterminado' if any(n!=8 for n in validas.values()) else 'apta_observacional'
assert estado==T['operativa']['estado'] and T['operativa']['fallos']==[]
# Recalcular las aristas registradas del vigilante, sin inventar filas omitidas.
for h in ('sensor','dc1'):
 rs=T['vigilante_'+h]
 for a,b in zip(rs,rs[1:]):
  lo=b['raw_antes_ns']-a['raw_despues_ns'];hi=b['raw_despues_ns']-a['raw_antes_ns'];w=b['wall_ns']-a['wall_ns']
  e=b['observacion']['comparacion_entrante']
  assert e['raw_intervalo_ns']==[lo,hi] and e['residual_intervalo_ns']==[w-hi,w-lo]
  assert e['estado']=='compatible_observacional'
D=read('c10-entradas.json');cov=[abs(x) for x in D['desfases_cobertura_s'] if isinstance(x,(int,float)) and math.isfinite(x)]
epoch=lambda s:datetime.datetime.fromisoformat(s.replace('Z','+00:00')).timestamp()
ini,fin=[epoch(R['archivador'][k]) for k in ('inicio','fin')]
pairs=[];times=[]
for d in D['dns']:
 v=[d['instantes'][k] for k in ('dc1_consulta','sensor1_consulta_primera','dc1_respuesta','sensor1_respuesta_primera')]
 if d['estado']=='comprobado' and all(isinstance(x,(int,float)) and math.isfinite(x) and ini<=x<=fin for x in v):
  pairs.extend([v[0]-v[1],v[2]-v[3]]);times.append(v[0])
assert len(times)>=30 and min(times)<=ini+(fin-ini)/4 and max(times)>=ini+3*(fin-ini)/4
c10={'cobertura_n':len(cov),'cobertura_mediana_s':round(statistics.median(cov),6),'dns_transacciones':len(times),'dns_pares':len(pairs),'dns_mediana_absoluta_s':round(statistics.median(map(abs,pairs)),6),'dns_mediana_firmada_s':round(statistics.median(pairs),6)}
comp=R['revisados']['criterios']['C10']['comprobaciones']
assert c10['cobertura_mediana_s']==comp[-2]['valor']['mediana_absoluta_s']==0.00259
assert c10['dns_mediana_absoluta_s']==comp[-1]['valor']['mediana_absoluta_s']==0.0002
assert c10['dns_mediana_firmada_s']==comp[-1]['valor']['mediana_firmada_s']
assert all(x['resultado']=='ok' for x in D['ntp_inicio']) and len(D['ntp_inicio'])==4
assert all(v==['NTPSynchronized=yes'] for v in D['ntp_fin'].values())
assert R['generador']['entorno_fin']['ntp_sincronizado']=='yes'
assert c10['cobertura_mediana_s']<=.005 and c10['dns_mediana_absoluta_s']<=.005 and R['revisados']['criterios']['C10']['ok'] is True
filas=read('conteos-entradas.json')['filas']
conteos=collections.Counter((d['perfil'],str(d['bloque_id']),str(d['jornada_id'])) for d in filas)
porperfil=collections.Counter(d['perfil'] for d in filas)
tramos={t['id']:{'por_perfil':{p:sum(d['perfil']==p and t['inicio_s']<=d['inicio_t_s']<t['fin_s'] for d in filas) for p in ('P1','P2','P3','P4','P5','P6')},'inicio_s':t['inicio_s'],'fin_s':t['fin_s']} for t in C['programa']['analisis_c10']}
assert len(filas)==R['conciliacion']['total']==1338
assert dict(porperfil)=={k:sum(v.values()) for k,v in R['conciliacion']['por_perfil'].items()}
# Recalcula los motivos de fallo desde manifiestos/invalidacion y criterios publicados.
assert R['generador']['estado']==R['archivador']['estado']=='incompleta'
assert any(x['tipo']=='parada' for x in P['vigia_final']) and P['invalidaciones']
motivos=['generador:incompleta','archivador:incompleta','vigia:paro','supervision:con_invalidaciones']
merged=dict(R['criterios'])
for k,v in R['revisados']['criterios'].items():
 if merged.get(k,{}).get('ok') is None:merged[k]={**merged[k],'ok':v.get('ok')}
motivos += ['criterio:'+k for k in [f'C{i}' for i in range(1,14)]+['C11b'] if merged[k]['ok'] is False]
assert motivos==R['global']['motivos']
dictamen='no_aprobada' if motivos else 'indeterminada'
assert dictamen==R['global']['global'] and R['global']['dictamen']=='fallido'
assert json.loads(P['parada_final']['stdout'].splitlines()[-1])=={'parado':'si','fallos':0,'no_verificados':0}
for n,h in read('SHA256.json').items():assert hashlib.sha256((B/n).read_bytes()).hexdigest()==h,n
print(json.dumps({'ejecucion':C['ejecucion'],'decision_temporal_recalculada':estado,'validas':validas,'c10_recalculado':c10,'conteos_recalculados':[{'perfil':k[0],'bloque':k[1],'jornada':k[2],'n':v} for k,v in sorted(conteos.items())],'conteos_por_tramo':tramos,'motivos_recalculados':motivos,'dictamen_recalculado_desde_resumenes':dictamen,'duracion_desde_primer_perfil_s':C['lanzamiento']['real']['generador_fin_epoch']-C['lanzamiento']['real']['generador_inicio_epoch'],'parada_cotejada':'si'},ensure_ascii=False,indent=2))
