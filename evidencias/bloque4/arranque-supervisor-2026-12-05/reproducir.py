"""Reproduccion offline; no SSH ni ejecucion operativa."""
import json,hashlib,sys,subprocess,tempfile,importlib.util,shutil
from pathlib import Path
from types import SimpleNamespace
b=Path(__file__).resolve().parent;root=b.parents[2]
sys.path.insert(0,str(root/'operacion'))
import observacion_intervalos as o
import ejecutar_supervision_c10 as nuevo
# Los originales historicos no se editan: el aborto se reproduce con su version.
historico=b.parent/'conciliacion-v2-2026-12-04'
spec=importlib.util.spec_from_file_location('supervisor_anterior',b/'supervisor-anterior.py')
anterior=importlib.util.module_from_spec(spec);spec.loader.exec_module(anterior)
h=historico/'preflight-hora/control';fallo=json.loads((h/'fallo.json').read_text())
with tempfile.TemporaryDirectory() as tmp:
 d=Path(tmp)
 for n in ('control.json','vigilante-sensor.jsonl','vigilante-dc1.jsonl'):shutil.copy2(h/n,d/n)
 ps={n:SimpleNamespace(poll=lambda:None) for n in ('sensor','dc1')}
 try:anterior.vigilantes_sanos(ps,d,fallo['epoch'],True)
 except o.ErrorObservacion as e:assert e.resultados==fallo['observaciones']
 else:raise AssertionError('aborto historico no reproducido')
 o._lectores.clear();rs=nuevo.vigilantes_sanos(ps,d,fallo['epoch'],True)
 assert all(r['estado']=='pendiente' and r['permiso']=='solo_observar' for r in rs.values())
v=historico/'validacion';plan=json.loads((v/'plan-previo.json').read_text());dictamen=json.loads((v/'dictamen.json').read_text())
for n in ('sensor1','dc1'):
 with (v/f'vigilante-{n}.jsonl').open() as f:r=o.auditar((json.loads(l) for l in f),plan['desde_epoch'],plan['hasta_epoch'],True)
 assert r==dictamen['resultados'][n] and r['ok']
t=b/'tecnica';r=json.loads((t/'resultado.json').read_text());assert r['estado']=='aprobada' and r['inicializacion_s']<3 and r['fin_comprobacion']-r['inicio']>=10
rs=[json.loads(l) for l in (t/'control/registro.jsonl').read_text().splitlines()]
for n in ('sensor','dc1'):
 estados=[x['observaciones'][n] for x in rs if x['tipo']=='inicializacion']
 assert any(x['lecturas']==0 and x['estado']=='pendiente' for x in estados)
 assert any(x['lecturas']==1 and x['estado']=='pendiente' for x in estados)
 assert estados[-1]['lecturas']>=2 and estados[-1]['ok']
 with (t/f'control/vigilante-{n}.jsonl').open() as f:a=o.Auditor();[a.consumir(json.loads(l)) for l in f]
 assert a.resumen(final=False)['ok']
assert not list((t/'control').glob('tanda-*'))
assert not (t/'control/preflight-aprobado.json').exists()
assert json.loads((t/'parada-final.json').read_text())['rc']==0
print('600 s y aborto historicos conservados; primera pendiente corregida; arranque real de 10 s aprobado')
