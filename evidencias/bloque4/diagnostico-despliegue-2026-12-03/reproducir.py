import json,sys
from pathlib import Path
b=Path(__file__).resolve().parent
sys.path.insert(0,str(b.parents[2]/'operacion'))
from vigilar_reloj_c10 import evaluar_lectura
import auditar_ntp_kernel as audit
import validar_reloj_vips as vip
import regla_temporal_prospectiva as regla
p=b/'resultado-saneado'
read=lambda n:json.loads((p/n).read_text(encoding='utf-8-sig'))
lines=lambda n:[json.loads(x) for x in (p/n).read_text(encoding='utf-8-sig').splitlines()]
plan=json.loads((b/'plan-temporal.json').read_text(encoding='utf-8-sig'))
reg=lines('registro.jsonl'); v=lines('vigilante-vips.jsonl'); tandas=[]
for t in (plan['preflight_desde'],plan['preflight_desde']+60):
 s=read(f'tanda-{t}-sensor.json'); d=read(f'tanda-{t}-dc1.json')
 a=audit.auditar(s,d,modo='vip_mismo_reloj',evidencia_vips=vip.validar(v,t,t+30))
 r=regla.evaluar_tanda(a,s,d)
 assert r==read(f'tanda-{t}-operativa.json')
 assert r['estado']=='apta_para_diagnostico'
 assert any(x.get('previsto_epoch')==t and x.get('rc_auditoria')==0 for x in reg)
 tandas.append(dict(epoch=t,**r))
rows=lines('vigilante-dc1.jsonl'); a,z=rows[-2:]; r=evaluar_lectura(z,a)
assert z['lectura_bracket_ns']==54823 and r['estado']=='insuficiente'
assert 'salto o deriva superior a cota' not in r['alertas']
f=read('fallo.json'); assert 'vigilante_dc1_alerta' in f['detalle']
assert any(x.get('tipo')=='fallo' and x.get('detalle')==f['detalle'] for x in reg)
third=plan['preflight_desde']+120
assert not list(p.glob(f'tanda-{third}-*'))
assert not any(x.get('previsto_epoch')==third or x.get('tipo')=='preflight_aprobado' for x in reg)
assert f['epoch']<plan['desde']
assert not (p/'preflight-aprobado.json').exists()
stop=[json.loads(x) for x in (b/'parada-final.jsonl').read_text(encoding='utf-8-sig').splitlines() if x.startswith('{')]
assert stop[-1]==dict(parado='si',fallos=0,no_verificados=0)
print(json.dumps(dict(estado='NO_APTA',tandas=tandas,clasificacion=r,bracket_ns=z['lectura_bracket_ns'],aborto=f,tercera_tanda='ausente_en_registro_y_archivos',generacion='no_habilitada; aborto anterior al inicio y parada final comprobada',limite='la ausencia de archivos no prueba por sí sola ausencia universal de tráfico; requiere originales e inventario operativo'),ensure_ascii=False,indent=2))
