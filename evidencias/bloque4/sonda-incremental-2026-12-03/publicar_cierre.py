import subprocess,json,time,sys,shutil,tarfile,hashlib
from pathlib import Path
root=Path('/home/gadmin/cyberflow-v2');id='V2-D60-20261203T140809Z';e=root/'ejecuciones'/id;d=root/'diagnostico-c10/INCREMENTAL-20261203T140233Z'
records=[]
for host,cmd in [('clientes','sha256sum /home/adminclientes/cyberflow-v2/sondas/'+id+'-preflight.jsonl'),('clientes','test ! -d /home/adminclientes/cyberflow-v2/ejecuciones/'+id),('srvdmz','sha256sum /home/adminsrvdmz/cyberflow-v2/extremo/'+id+'.*'),('dcadmin@10.10.10.20','sudo -n sha256sum /var/log/cyberflow-v2/dns-'+id+'.*'),('sensor1','pgrep -af [v]igilar_reloj_c10.py'),('dcadmin@10.10.10.20','pgrep -af [v]igilar_reloj_c10.py')]:
 r=subprocess.run(['ssh','-n',host,cmd],capture_output=True,text=True)
 x=dict(host=host,cmd=cmd,rc=r.returncode,stdout=r.stdout,stderr=r.stderr,epoch=time.time());records.append(x)
 with (e/'cierre-comprobaciones.jsonl').open('a') as f:f.write(json.dumps(x)+'\n')
(e/'cierre-prearranque.json').write_text(json.dumps(dict(estado='aborto_previo_a_generacion',duracion_generacion_s=0,perfiles_ejecutados=0,sondas_previas=5,manifiesto_generador='ausente: no iniciado',cierre_completo_hora='pendiente: no hubo periodo util',incidencia_cierre='primera recopilacion de hashes busco directorio de generacion inexistente; se conserva ausencia y se localizan sondas en su ruta real',registros=records),indent=2))
sys.path.insert(0,str(root/'codigo/operacion'))
from publicar_ntp_dos_vip import publicar
pub=d/'publico';pub.mkdir()
publicar(d/'control',pub/'temporal')
for name in ['serie-preflight.json','preflight-aprobado.json','eventos-evaluados-preflight.json','cancelacion.json']:
 shutil.copy2(d/'control'/name,pub/'temporal'/name)
for name in ['plan-previo.json','intervalo-previo.json','preflight-laboratorio.json','programa-clientes.json','exclusion.json']:
 shutil.copy2(d/name,pub/name)
(pub/'cierre').mkdir()
for name in ['preflight-lab.jsonl','preflight-lab-inicial.jsonl','control-temporal-preflight.json','lanzamiento.jsonl','manifiesto-archivador.json','resultado-global.json','hashes-sensor.txt','cierre-prearranque.json','cierre-comprobaciones.jsonl']:
 shutil.copy2(e/name,pub/'cierre'/name)
files=sorted(p for p in pub.rglob('*') if p.is_file())
assert all(p.suffix in ('.json','.jsonl','.txt') and p.stat().st_size<500000 for p in files)
with tarfile.open(d/'publico-texto.tar','w') as t:
 for p in files:t.add(p,arcname=str(p.relative_to(pub)))
manifest={str(p.relative_to(pub)):dict(bytes=p.stat().st_size,sha256=hashlib.sha256(p.read_bytes()).hexdigest()) for p in files}
(d/'publico-manifest.json').write_text(json.dumps(manifest,indent=2))
print(json.dumps(dict(archivos=len(files),bytes=sum(x['bytes'] for x in manifest.values()),ruta=str(d/'publico-texto.tar'))))
