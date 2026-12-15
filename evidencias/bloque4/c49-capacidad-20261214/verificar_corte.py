"""Presupuesto al corte de recuperación. Lee únicamente las entradas publicadas."""
import json,sys
from pathlib import Path
d=Path(__file__).resolve().parent
raiz=next(p for p in d.parents if (p/'operacion/fases_v2.py').is_file())
sys.path[:0]=[str(raiz/'operacion'),str(raiz/'evidencias/bloque4/c49-relevo-20261214')]
import capacidad,fases_v2
def comprobar(ok,razon):
    if not ok:raise ValueError(razon)
x=json.loads((d/'corte-1900.json').read_bytes())
bk=x['respaldo']
r=x['recibo']
comprobar(bk['post']-bk['pre']==bk['bytes_fisicos'],'recuperación')
comprobar(bk['paquetes']+bk['indices']==bk['archivos']==89,'selección')
comprobar(bk['inicio']<bk['fin']<r['hora'],'orden de lecturas')
comprobar(r['parada']['rc']==0 and len(r['parada']['controles'])==11 and set(r['parada']['controles'].values())=={'ok'},'parada')
comprobar(len(r['checks'])==5 and all(t['ok'] for t in r['checks'].values()) and sum(t['archivos'] for t in r['checks'].values())==71,'inventario previo')
saldos=capacidad.dimensionar(fases_v2,{k:v[0] for k,v in r['saldos'].items()},x['base_sensor'])
for k,s in saldos.items():
    comprobar([s['libre'],s['margen'],s['deficit']]==r['saldos'][k],k)
    print(k,s['margen'],s['deficit'])
comprobar(all(not s['deficit'] for s in saldos.values()),'saldo')
print('Recuperados',bk['bytes_fisicos'],'bytes. Capacidad conforme al corte. Sin habilitación de captura.')
