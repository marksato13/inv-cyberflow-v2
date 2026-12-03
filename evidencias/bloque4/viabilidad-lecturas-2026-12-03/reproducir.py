"""Analisis offline y ejemplos de propuesta; no abre sockets ni altera evaluadores."""
import json,hashlib,statistics
from fractions import Fraction
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3]
FUENTES=[
 'evidencias/bloque4/nativo-r2-hora-2026-12-03/tecnica/'+n+'.jsonl' for n in ('sensor','dc1')]
FUENTES += ['evidencias/bloque4/'+caso+'/temporal/vigilante-'+n+'.jsonl' for caso in ('nativo-r2-hora-2026-12-03','sonda-incremental-2026-12-03') for n in ('sensor','dc1')]
def arista(a,b):
 L=b[0]-a[2];U=b[2]-a[0];W=b[1]-a[1]
 r=dict(L_ns=L,U_ns=U,W_ns=W,residual_ns=[W-U,W-L])
 if L<=0 or U<L:return dict(r,comparacion='insuficiente')
 if W<=0:return dict(r,comparacion='no_monotonia_observada',cobertura_observacional=U<=1200000000)
 lo,hi=Fraction(W*1000000,U)-1000000,Fraction(W*1000000,L)-1000000
 r['ppm_intervalo']=[float(lo),float(hi)]
 r['comparacion']=('exceso_operativo_demostrado' if hi < -100 or lo > 100 else 'compatible_observacional' if lo>=-100 and hi<=100 else 'insuficiente')
 r['cobertura_observacional']=U<=1200000000
 return r
filas=[]
for nombre in FUENTES:
 p=ROOT/nombre;xs=[json.loads(l) for l in p.read_text(encoding='utf-8-sig').splitlines() if l.strip()]
 bs=[x['lectura_bracket_ns'] for x in xs]
 filas.append(dict(fuente=nombre,sha256=hashlib.sha256(p.read_bytes()).hexdigest(),lecturas=len(xs),duracion_observada_s=(xs[-1]['wall_ns']-xs[0]['wall_ns'])/1e9,bracket_mediano_ns=statistics.median(bs),bracket_max_ns=max(bs),mayores_50000=sum(x>50000 for x in bs),alertas=[x for x in xs if x.get('alerta')]))
p=ROOT/FUENTES[-2];xs=[json.loads(l) for l in p.read_text().splitlines()];a,b=xs[-2:]
triple=lambda x:(x['raw_antes_ns'],x['wall_ns'],x['raw_despues_ns'])
observada=arista(triple(a),triple(b));assert observada['residual_ns']==[-48415,13167];assert observada['comparacion']=='compatible_observacional'
assert b['estado_lectura']=='insuficiente' and b['lectura_bracket_ns']==61394
# Casos tecnicos sinteticos, en ns. No son cotas medidas del laboratorio.
ejemplos={
 'compatible':arista((0,0,100),(1000000000,1000000000,1000000100)),
 'lenta_compatible':arista((0,0,100),(1000000000,1000030000,1000060000)),
 'ambigua':arista((0,0,100),(1000000000,1000120000,1000060000)),
 'exceso_con_lectura_lenta':arista((0,0,100),(1000000000,1002000000,1000060000)),
 'hueco':arista((0,0,100),(2000000000,2000000000,2000000100))}
assert ejemplos['compatible']['comparacion']=='compatible_observacional'
assert ejemplos['lenta_compatible']['comparacion']=='compatible_observacional'
assert ejemplos['ambigua']['comparacion']=='insuficiente'
assert ejemplos['exceso_con_lectura_lenta']['comparacion']=='exceso_operativo_demostrado'
assert ejemplos['hueco']['cobertura_observacional'] is False
print(json.dumps(dict(alcance='analisis offline; propuesta no adoptada; historicos intactos',fuentes=filas,arista_historica=observada,lectura_historica='insuficiente; sin muestra siguiente; no reaprobar',ejemplos_sinteticos=ejemplos,lecturas_planificadas_dos_hosts_sin_margenes={'1h':2*(3600+1),'49h':2*(49*3600+1)},limitacion='no se estima probabilidad de fallo: series cortas y censuradas al abortar'),indent=2))
