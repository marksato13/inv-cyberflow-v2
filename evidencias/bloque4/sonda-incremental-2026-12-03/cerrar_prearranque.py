import subprocess,json,time
from pathlib import Path
id='V2-D60-20261203T140809Z';root=Path('/home/gadmin/cyberflow-v2');e=root/'ejecuciones'/id
p='/home/m4rk/cyberflow-v2/pruebas/'+id;c='/home/m4rk/cyberflow-v2/capturas/'+id
records=[]
def run(cmd):
 r=subprocess.run(cmd,capture_output=True,text=True);records.append(dict(cmd=cmd,rc=r.returncode,stdout=r.stdout,stderr=r.stderr,epoch=time.time()));return r
r=run(['ssh','-n','sensor1','cat '+c+'/manifiesto.json']);assert r.returncode==0
(e/'manifiesto-archivador.json').write_text(r.stdout)
r=run(['ssh','-n','clientes','test -f /home/adminclientes/cyberflow-v2/ejecuciones/'+id+'/manifiesto-fin.json']);assert r.returncode==1
run(['ssh','-n','sensor1','mkdir -p '+p+'/registros'])
r=run(['scp','-r',str(e)+'/.','sensor1:'+p+'/registros/']);assert r.returncode==0
r=run(['ssh','-n','sensor1','python3 /home/m4rk/cyberflow-v2/codigo/operacion/estado_global.py '+id+' --pruebas '+p+' --ejecucion-dir '+p+'/registros --captura-dir '+c]);assert r.returncode==0
(e/'resultado-global.json').write_text(r.stdout)
for name,host,path in [('sensor','sensor1',c),('clientes','clientes','/home/adminclientes/cyberflow-v2/ejecuciones/'+id)]:
 r=run(['ssh','-n',host,'find '+path+' -type f -exec sha256sum {} +']);assert r.returncode==0
 (e/('hashes-'+name+'.txt')).write_text(r.stdout)
(e/'cierre-prearranque.json').write_text(json.dumps(dict(estado='aborto_previo_a_generacion',duracion_generacion_s=0,perfiles_ejecutados=0,sondas_previas=5,manifiesto_generador='ausente: no iniciado',cierre_completo_hora='no aplicable: no hubo periodo util',registros=records),indent=2))
print(json.dumps(dict(resultado=json.loads((e/'resultado-global.json').read_text()),cierre=str(e/'cierre-prearranque.json'))))
