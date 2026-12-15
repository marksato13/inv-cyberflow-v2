"""Recalcula a partir de la proyección. Opcionalmente coteja blobs de la rama operativa."""
import hashlib,json,sys,subprocess
from pathlib import Path
d=Path(__file__).resolve().parent
raiz=next(p for p in d.parents if (p/'operacion/fases_v2.py').is_file())
sys.path[:0]=[str(raiz/'operacion'),str(raiz/'evidencias/bloque4/c49-relevo-20261214')]
import capacidad,fases_v2
def validar(ok,m):
    if not ok:raise ValueError(m)
def sha(data):return hashlib.sha256(data).hexdigest()
x=json.loads((d/'instalacion-cbd.json').read_bytes())
version=x['version']
c=x['corte']['corte']
validar(version==c['instalado']=='cbd679725c85a368f4e28f5b5ba6522657d9eadd' and x['corte']['rc']==0 and c['programa']==fases_v2.PROGRAMA,'versión')
validar(c['parada']['rc']==0 and list(c['parada']['controles'].values())==['ok']*11,'parada')
validar(c['muestra_completa'] and not c['generacion_habilitada'],'sin lanzamiento')
validar(set(c['verificaciones'])==set(x['inventario']) and len(x['inventario'])==5,'equipos')
blobs={}
for k,files in x['inventario'].items():
    z=c['verificaciones'][k]
    validar(z['ok'] and z['archivos']==len(files),k)
    for n,h in files.items():
        validar(blobs.setdefault(n,h)==h,'inconsistent')
for k,v in x['instalacion'].items():
    validar(v['rc']==0 and v['inicio']<=v['fin']<c['hora'],k)
    for n,z in v['cambios'].items():
        validar(z['identidad'] and z['respaldo']==z['antes'] and z['despues']['sha']==x['inventario'][k][n],n)
        if z['antes']:validar(z['antes']['modo']==z['despues']['modo'],n)
validar(sum(map(len,x['inventario'].values()))==72 and len(x['fuera_inventario'])==4 and len(x['auxiliares'])==2,'denominadores')
validar(blobs.pop('VERSION-C13')==sha((version+'\n').encode()),'versión local')
if len(sys.argv)==2:
    for n,h in {**blobs,**x['fuera_inventario']}.items():
        validar(sha(subprocess.check_output(['git','-C',sys.argv[1],'show',version+':'+n]))==h,n)
    print('Cotejo de Git correcto')
print('72 entradas, 4 dependencias adicionales y 2 auxiliares')
t=x['tecnica']
validar(t['ok'] and t['autoriza'] is False and t['version']==version,'plantilla')
for s in (c['saldos'],t['saldos']):
    validar(s==capacidad.dimensionar(fases_v2,{k:v['libre'] for k,v in s.items()},c['pago']),'presupuesto')
    validar(len(s)==6 and all(v['deficit']==0 for v in s.values()),'déficit')
    print('Margen srv-dmz',s['srvdmz']['margen'])
r=t['evaluacion']
a=r['adquisicion']
validar([m['id'] for m in a]==['sensor1','srvdmz','dc1','clientes','bastion-datos','bastion-raiz'],'orden')
validar(r['ok'] and not r['razones'] and len({m['evaluacion'] for m in a})==1,'evaluación común')
fin=0
for m in a:
    edad=m['evaluacion']-m['epoch']
    validar(m['edad_s']==edad and 0<=edad<=60 and m['estado']=='vigente' and fin<=m['mono_inicio_ns']<=m['mono_fin_ns'],m['id'])
    fin=m['mono_fin_ns']
    print(m['id'],format(edad,'.6f'))
n=x['contador']
validar(n['ok'] and n['ausencia_preservada'] and list(n['disponible'].values())==[True]*5,'NIC')
e=x['ensayo']
validar([z['rc'] for z in e]==[1,1,0] and e[-1]['ok'] and len(e[-1]['pruebas'])==5,'ensayo instalado')
print('Administración conforme al corte. Plantilla técnica sin permiso de captura.')
