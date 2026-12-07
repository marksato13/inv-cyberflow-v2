"""Offline: verificar entrega y ejecutar modulos operativos con dobles."""
import hashlib,json,subprocess,sys
from pathlib import Path
p=Path(__file__).resolve().parent
repo=next(x for x in p.parents if (x/'operacion/sondar_ntp_kernel.py').exists())
for line in (p/'SHA256SUMS').read_text(encoding='utf-8-sig').splitlines():
 h,n=line.split('  ',1);assert hashlib.sha256((p/n).read_bytes()).hexdigest()==h,n
for n,h in json.loads((p/'codigo-sha256.json').read_text()).items():
 assert hashlib.sha256((repo/n).read_bytes()).hexdigest()==h,n
results=[]
for name in ['test_persistencia_aborto.py','test_acotada_absoluta.py','test_auxiliar_acotada.py','test_sonda_cola_tx.py']:
 r=subprocess.run([sys.executable,'-m','unittest','discover','-s','tests','-p',name,'-v'],cwd=repo,capture_output=True,text=True)
 results.append(dict(test=name,rc=r.returncode,stdout=r.stdout,stderr=r.stderr))
print(json.dumps(dict(python=sys.version,resultados=results,sin_trafico=True),indent=2))
raise SystemExit(0 if all(x['rc']==0 for x in results) else 1)
