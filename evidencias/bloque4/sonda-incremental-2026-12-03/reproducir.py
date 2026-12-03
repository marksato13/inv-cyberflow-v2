"""Reproduccion sin red de muestras y decisiones publicadas."""
import json,sys,hashlib
from pathlib import Path
b=Path(__file__).resolve().parent
sys.path.insert(0,str(b.parents[2]/'operacion'))
import auditar_ntp_kernel as auditor
import regla_temporal_prospectiva as regla
import validar_reloj_vips as vip
from sondar_ntp_kernel import comparar_adquisiciones
p=b/'temporal'
read=lambda x:json.loads(x.read_text(encoding='utf-8-sig'))
cortes=[json.loads(l) for l in (p/'vigilante-vips.jsonl').read_text(encoding='utf-8-sig').splitlines() if l.strip()]
r=[]
tandas=[]
for f in sorted(p.glob('tanda-*-auditoria.json')):
 t=int(f.name.split('-')[1]);s=read(p/f'tanda-{t}-sensor.json');d=read(p/f'tanda-{t}-dc1.json')
 original=read(f)
 n=original['comparacion']['identidad_vips']['lecturas']
 assert t+30<=cortes[n-1]['wall_ns']/1e9<=t+35
 identidad=vip.validar(cortes[:n],t,t+30)
 a=auditor.auditar(s,d,modo='vip_mismo_reloj',evidencia_vips=identidad)
 assert json.loads(json.dumps(a))==read(f),f
 tandas.append(dict(previsto_epoch=t,sensor1=s,dc1=d,auditoria=a))
 op=regla.evaluar_tanda(a,s,d)
 assert op==read(p/f'tanda-{t}-operativa.json')
 for host in (s,d):
  for x in host['muestras']:
   if 'comparacion_relojes' in x:assert comparar_adquisiciones(x['adquisicion_inicio_ns'],x['adquisicion_fin_ns'])==x['comparacion_relojes']
   if 'error' not in x:
    assert x['adquirente']=='nativo' and x['envio_bytes']==48 and len(bytes.fromhex(x['consulta_hex']))==48
    assert x['tx_kernel_ns']<=x['rx_kernel_ns']
 r.append(dict(epoch=t,estado=op['estado'],comparacion_historica=a.get('comparacion'),validas_sensor=s['validas'],validas_dc1=d['validas']))
from vigilar_reloj_c10 import evaluar_lectura
leer_vig=lambda n:[json.loads(l) for l in (p/f'vigilante-{n}.jsonl').read_text().splitlines() if l.strip()]
vs,vd=leer_vig('sensor'),leer_vig('dc1')
serie=regla.evaluar_serie(tandas,vs,vd,cortes,read(p/'eventos-evaluados-preflight.json'),tandas[0]['previsto_epoch'],tandas[-1]['previsto_epoch'])
assert serie['estado']=='no_apta'
eventos=[json.loads(l) for l in (p/'registro.jsonl').read_text().splitlines()]
corte=next(x['epoch'] for x in eventos if x['tipo']=='preflight_aprobado')
previas=lambda xs:[x for x in xs if x['wall_ns']/1e9<corte]
serie_pre=regla.evaluar_serie(tandas,previas(vs),previas(vd),previas(cortes),read(p/'eventos-evaluados-preflight.json'),tandas[0]['previsto_epoch'],tandas[-1]['previsto_epoch'])
assert serie_pre==read(p/'serie-preflight.json')
alerta=evaluar_lectura(vs[-1],vs[-2])
assert alerta['estado']=='insuficiente' and vs[-1]['lectura_bracket_ns']==61394
assert read(p/'fallo.json')['motivo']=='alerta_reloj'
assert read(b/'cierre/resultado-global.json')['global']=='no_aprobada'
assert read(b/'cierre/cierre-prearranque.json')['duracion_generacion_s']==0
assert not any(x['paso']=='generador' for x in [json.loads(l) for l in (b/'cierre/lanzamiento.jsonl').read_text().splitlines()])
assert read(b/'cierre/control-temporal-preflight.json')['ok'] is False
print(json.dumps(dict(tandas=r,serie_preflight=serie_pre,serie_con_alerta_posterior=serie,alerta=alerta,fallo=read(p/'fallo.json'),generacion_s=0,c10='no evaluado',atribucion='indeterminada'),indent=2))
