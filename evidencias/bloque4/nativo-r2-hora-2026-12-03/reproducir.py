import json,sys
from pathlib import Path
b=Path(__file__).resolve().parent;sys.path.insert(0,str(b.parents[2]/'operacion'))
import auditar_serie_ntp_c10 as s
from vigilar_reloj_c10 import evaluar_lectura
r={}
for n in ('sensor','dc1'):
 xs=[json.loads(l) for l in (b/'tecnica'/(n+'.jsonl')).read_text(encoding='utf-8-sig').splitlines()]
 dur=(xs[-1]['wall_ns']-xs[0]['wall_ns'])/1e9
 v=s.continuidad_entre_tandas(xs,xs[0]['wall_ns']/1e9,xs[-1]['wall_ns']/1e9)
 assert dur>=600 and len(xs)==611 and v['ok']
 assert all(evaluar_lectura(x,xs[i-1] if i else None)['estado']=='valida' for i,x in enumerate(xs))
 r[n]=dict(duracion_s=dur,lecturas=len(xs),continuidad=v)
p=b/'temporal';a=json.loads((p/'tanda-1796274480-dc1.json').read_text());assert len(a['muestras'])==8 and sum('error' not in x for x in a['muestras'])==7
op=json.loads((p/'tanda-1796274480-operativa.json').read_text());assert op['estado']=='indeterminado'
g=json.loads((b/'cierre/resultado-global.json').read_text());assert g['dictamen']=='fallido' and g['global']=='no_aprobada'
print(json.dumps(dict(tecnica=r,tanda_durante_generacion=op,dictamen_global=g['dictamen']),indent=2))
