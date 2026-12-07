from pathlib import Path
import json,sys,hashlib,subprocess
p=Path(__file__).resolve().parent;root=p.parents[2]
for n,h in json.loads((p/'SHA256.json').read_text()).items():
 assert hashlib.sha256((p/n).read_bytes()).hexdigest()==h,n
sys.path.insert(0,str(root/'operacion'))
import diagnostico_ntp as d
import observacion_intervalos as o
j=json.loads((p/'tecnica-seleccion.json').read_text());r=j['resultado.json'];plan=j['plan.json']
assert plan['duracion_maxima_s']==240
wall=r['fin_epoch']-j['inicio.json']['inicio_epoch']
assert 0<=wall<=240 and abs(wall-r['duracion_total_wall_s'])<1e-6
assert 0<=r['duracion_total_monotonic_s']<=240 and r['aprobada'] and r['parada']['ok']
count=0
for t in j['tandas']:
 for role in ('sensor','dc1'):
  data=t[role];assert len(data['muestras'])==8
  for m in data['muestras']:
   v=d.validar(m,data['referencia']);assert v['estado_adquisicion']==d.APTO,v
   count+=1
assert count==48
v=json.loads((p/'vigilantes-seleccion.json').read_text())
for role,rs in v.items():
 a=o.auditar(rs,rs[0]['wall_ns']/1e9,rs[-1]['wall_ns']/1e9);assert a['ok'],a
start=j['control']['iniciado_epoch'];end=next(x['epoch'] for x in j['eventos'] if x['tipo']=='inicializacion_completa')
assert 0<=end-start<3
print(json.dumps(dict(tecnica='aprobada',wall_recalculado_s=wall,consultas_recalculadas=count,lecturas={k:len(rs) for k,rs in v.items()},inicializacion_s=end-start,monotonic='cotejado del registro')))
