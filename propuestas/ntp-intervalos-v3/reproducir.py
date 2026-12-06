from pathlib import Path
import hashlib,json,subprocess,sys
p=Path(__file__).resolve().parent
root=p.parents[1]
for name,expected in json.loads((p/'SHA256.json').read_text(encoding='utf-8')).items():
 actual=hashlib.sha256((p/name).read_bytes()).hexdigest()
 if actual!=expected:raise SystemExit('SHA256 incorrecto: '+name)
commands=[[sys.executable,str(p/'test_modelo.py')],[sys.executable,'-m','pytest','tests/test_ntp_comun.py','tests/test_ntp_dos_vip.py','tests/test_control_temporal_c10.py','tests/test_regla_temporal_prospectiva.py','tests/test_observacion_intervalos.py','tests/test_arranque_supervision_c10.py','-v','-p','no:cacheprovider']]
for cmd in commands:
 r=subprocess.run(cmd,cwd=root)
 if r.returncode:raise SystemExit(r.returncode)
print('SHA256 y regresiones offline: OK; sin permiso de generacion real')
