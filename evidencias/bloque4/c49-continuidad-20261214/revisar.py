"""Revisión de la proyección. Sin acceso al laboratorio."""
from pathlib import Path
import json,re
d=Path(__file__).resolve().parent
x=json.loads((d/'control.json').read_bytes())
def exigir(cond):
    if not cond:raise ValueError('evidencia discordante')
g=x['gestion']
exigir(g['fin']>g['inicio'] and not g['tty'] and not g['sesion_ssh'])
exigir(len(g['resultados'])==10 and all(v=={'rc':0,'ok':True} for v in g['resultados'].values()))
exigir(x['agente']==[1,1,255] and x['visor_remoto_rc']==4)
exigir(x['unidad']['rc']==0 and not x['unidad']['instalada'] and x['unidad']['estado']=='not-found')
exigir(x['congelado']==[32,28,20] and sum(x['congelado'])==80)
exigir(x['clon']==x['congelado'][:2] and x['primer_clon_rc']==1)
exigir(all(re.fullmatch('[0-9a-f]{64}',h) for h in x['hashes'].values()))
p=x['destino']
exigir(all(p[k] is True for k in ('interfaz','velocidad','mtu','servicios')) and 0<=int(p['anillo'])<15)
t=1700000000.12375
s=float('%.3f'%t)
exigir(s>t and s==1700000000.124)
print('Gestión',len(g['resultados']),round(g['fin']-g['inicio'],3),'s')
print('Casos técnicos',sum(x['congelado']),'de ellos cotejados en el clon corregido',sum(x['clon']))
print('Marca redondeada',s,'posterior a',t)
print('Bloqueado para lanzamiento al corte.')
