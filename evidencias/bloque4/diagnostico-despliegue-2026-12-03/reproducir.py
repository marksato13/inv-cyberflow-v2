import json,sys
from pathlib import Path
b=Path(__file__).resolve().parent
sys.path.insert(0,str(b.parents[2]/'operacion'))
from vigilar_reloj_c10 import evaluar_lectura
p=b/'resultado-saneado'
rows=[json.loads(x) for x in (p/'vigilante-dc1.jsonl').read_text(encoding='utf-8-sig').splitlines()]
a,z=rows[-2:]; r=evaluar_lectura(z,a)
assert z['lectura_bracket_ns']==54823 and r['estado']=='insuficiente'
assert 'salto o deriva superior a cota' not in r['alertas']
print(json.dumps(dict(estado='NO_APTA',clasificacion=r,bracket_ns=z['lectura_bracket_ns'],generacion_s=0,tramos_ejecutados=0,tercera_tanda='no_ejecutada'),ensure_ascii=False,indent=2))
