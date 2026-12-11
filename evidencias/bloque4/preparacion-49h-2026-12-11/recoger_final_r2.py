from pathlib import Path
import subprocess,json,base64,io,zipfile,hashlib
b=Path('retoma-preparacion-20261210')
s=(b/'colectar_medicion.py').read_text()
remote='import subprocess\np=subprocess.run(["ssh","-o","BatchMode=yes","sensor1","python3 -"],input='+repr(s)+',text=True,capture_output=True,timeout=240)\nprint(p.stdout)\nraise SystemExit(p.returncode)'
p=subprocess.run([r'C:\Windows\System32\OpenSSH\ssh.exe','-o','BatchMode=yes','gadmin@10.10.10.30','python3 -'],input=remote.encode(),capture_output=True,timeout=260)
assert p.returncode==0,p.stderr.decode()
r=json.loads(p.stdout);raw=base64.b64decode(r.pop('zip_base64'));assert hashlib.sha256(raw).hexdigest()==r['sha256']
d=b/'medicion-r2-final';d.mkdir(exist_ok=False)
with zipfile.ZipFile(io.BytesIO(raw)) as z:
 for n in z.namelist():
  assert not Path(n).is_absolute() and '..' not in Path(n).parts
 z.extractall(d)
for line in (d/'SHA256SUMS').read_text().splitlines():
 h,n=line.split('  ',1);assert hashlib.sha256((d/n).read_bytes()).hexdigest()==h
(b/'recogida-r2.json').write_text(json.dumps(r,indent=2))
print(json.dumps(r))
