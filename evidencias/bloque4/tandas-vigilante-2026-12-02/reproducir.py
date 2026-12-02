import json,sys
from pathlib import Path
b=Path(__file__).resolve().parent
sys.path.insert(0,str(b.parents[2]/'operacion'))
import regla_temporal_prospectiva as r
import auditar_ntp_kernel as a
import validar_reloj_vips as v
p=b/'resultado-saneado'
read=lambda n:json.loads((p/n).read_text(encoding='utf-8-sig'))
lines=lambda n:[json.loads(x) for x in (p/n).read_text(encoding='utf-8-sig').splitlines()]
c=read('control.json'); vip=lines('vigilante-vips.jsonl'); ts=[]
for t in c['tandas']:
 s=read(f'tanda-{t}-sensor.json'); d=read(f'tanda-{t}-dc1.json')
 audit=a.auditar(s,d,modo='vip_mismo_reloj',evidencia_vips=v.validar(vip,t,t+30))
 ts.append(dict(previsto_epoch=t,sensor1=s,dc1=d,auditoria=audit))
resultado=r.evaluar_serie(ts,lines('vigilante-sensor.jsonl'),lines('vigilante-dc1.jsonl'),vip,read('eventos-evaluados.json'),c['tandas'][0],c['tandas'][-1])
assert resultado==read('serie-tres-tandas.json'), 'Diferencia con dictamen original'
print(json.dumps(resultado,ensure_ascii=False,indent=2))
