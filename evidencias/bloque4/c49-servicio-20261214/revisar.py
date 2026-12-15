"""Cotejos públicos de la integración y recálculo de capacidad sin red."""
import hashlib,json,sys,re
from pathlib import Path
d=Path(__file__).resolve().parent
raiz=d.parents[2]
sys.path[:0]=[str(raiz/'operacion'),str(d.parent/'c49-relevo-20261214')]
import capacidad,fases_v2
def validar(x):
    if not x:raise ValueError('Discrepancia en la proyección')
def sha(b):return hashlib.sha256(b).hexdigest()
p=json.loads((d/'control.json').read_bytes())
a=p['servicio']
c=p['diagnostico']
pr=p['comprobacion']
validar(c['instalado']==a['version']=='a4325260be618b8072b843e059b17327d9703632' and c['programa']==fases_v2.PROGRAMA)
validar(a['estado']==dict(ActiveState='inactive',ExitType='cgroup',LoadState='loaded',MainPID='0',NeedDaemonReload='no',NoNewPrivileges='yes',Restart='no',Type='exec',UnitFileState='static'))
validar(not a['activa'] and not a['habilitada'] and p['sin_consumo'] and c['muestra_completa'] and not c['generacion_habilitada'])
validar(c['parada']['rc']==0 and list(c['parada']['controles'].values())==['ok']*11)
validar(a['epoch']<=c['hora']<=c['fin']<pr['inicio']<pr['fin'] and pr['resultado'] and not pr['tty'] and not pr['origen_ssh'])
validar(len(p['controles'])==13 and p['controles']['programa']==c['programa'] and all(x is True for k,x in p['controles'].items() if k!='programa'))
validar(p['modulos']==21 and p['accesos']==4)
v=p['inventario']
validar(set(v)==set(c['verificaciones']) and len(v)==5 and sum(map(len,v.values()))==85)
for k,files in v.items():
    y=c['verificaciones'][k]
    validar(y['ok'] and y['archivos']==len(files))
    if 'VERSION-C13' in files:validar(files['VERSION-C13']==sha((c['instalado']+'\n').encode()))
validar(sha(''.join(h+'  '+n+'\n' for n,h in sorted(v['bastion'].items())).encode())==a['manifiesto'])
validar(all(re.fullmatch('[0-9a-f]{64}',x) for x in p['hashes'].values()))
i=p['pruebas_identidad']
validar(i['base']['propio']=='coordinador ajeno' and i['revision']['propio']=='ok' and i['revision']['descendiente']=='ok')
validar(len(i['revision'])==8 and [k for k,v in sorted(i['revision'].items()) if v=='ok']==['descendiente','propio'])
validar(p['pruebas_regresion']==[32,28])
s=capacidad.dimensionar(fases_v2,c['libres'],c['pago'])
validar(s==c['saldos'] and len(s)==6 and all(v['deficit']==0 and v['margen']>=0 for v in s.values()))
print('Entradas 85. Parada 11/11. Identidad 8. Regresión 60. Accesos de gestión 4.')
print('Servicio independiente',round(pr['fin']-pr['inicio'],3),'s')
for k,x in sorted(s.items()):print(k,x['margen'])
print('Sin inicio ni consumo al corte.')
