"""Reproduce aceptación y recursos desde muestras saneadas; no relee PCAP privados."""
import argparse,datetime,gzip,hashlib,json
from pathlib import Path
from evaluar_medicion import evaluar

def verificar(b):
 for line in (b/'SHA256SUMS').read_text().splitlines():
  h,n=line.split('  ',1);assert hashlib.sha256((b/n).read_bytes()).hexdigest()==h,n
 r=json.loads((b/'resumen.json').read_text());plan=json.loads((b/'plan-escala.json').read_text());decision=evaluar(r)
 assert not decision['motivos'],decision
 assert json.loads((b/'estado-final.json').read_text())['rc']==0
 dur=r['final']['fin']-r['final']['inicio'];assert 0<dur<=14400
 tablas=[]
 for f,v in r['fases'].items():
  for p in v['pasos']:
   raw=gzip.decompress((b/f/('muestras-'+p['paso']+'.jsonl.gz')).read_bytes());m=v['muestras'][p['paso']]
   assert hashlib.sha256(raw).hexdigest()==m['sha256_original']
   rows=[json.loads(x) for x in raw.splitlines()];assert len(rows)==m['n']==p['muestras']
   for k,mx in m['maximos_recalculados'].items(): assert max(x.get(k,0) for x in rows)==mx
   assert min(x['libre'] for x in rows)==m['libre_min_recalculado']
  if f!='A':
   k=int(f[3:]);pcaps=[x['nombre'] for x in plan['archivos'] if x['nombre'].startswith('live-')];eves=[x['nombre'] for x in plan['archivos'] if x['nombre'].startswith('eve-')]
   for n,m in v['replicas'].items():
    man=json.loads((b/f/n).read_text())
    if n.startswith('cap/pcap'):
     expected={ 'live-'+(datetime.datetime.strptime(x[5:19],'%Y%m%d%H%M%S')+datetime.timedelta(seconds=i*7200)).strftime('%Y%m%d%H%M%S')+x[19:] for x in pcaps for i in range(k)}
    elif n.startswith('cap/eve'):expected={f'eve-{i}-{x[4:]}' for x in eves for i in range(k)}
    else:expected={'extremo.pcap'}
    assert set(man['sha256'])==expected and len(expected)==m['ficheros']==man['ficheros'],n
  tablas.append(dict(fase=f,pasos=len(v['pasos']),duracion_pasos_s=round(sum(x['duracion_s'] for x in v['pasos']),1),**{k:max(m['maximos_recalculados'][k] for m in v['muestras'].values()) for k in ['VmRSS','VmSize','du_trabajo']}))
 return dict(id='CIERRE-OFFLINE-R2-20261211',decision=decision,duracion_total_s=dur,fases=tablas,limite='Contenido y hashes de originales privados cotejados en laboratorio; se recalculan muestras, integridad del extracto, nombres esperados y decisión, no los análisis de paquetes.')
if __name__=='__main__':
 ap=argparse.ArgumentParser();ap.add_argument('directorio',type=Path);a=ap.parse_args();print(json.dumps(verificar(a.directorio),indent=2))
