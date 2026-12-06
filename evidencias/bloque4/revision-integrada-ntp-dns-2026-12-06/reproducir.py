from pathlib import Path
import sys,json,hashlib,subprocess
p=Path(__file__).resolve().parent
root=p.parents[2]
for name,expected in json.loads((p/'SHA256.json').read_text()).items():
 if hashlib.sha256((root/name).read_bytes()).hexdigest()!=expected:raise SystemExit('SHA256 incorrecto: '+name)
sys.path.insert(0,str(root/'captura'))
from extraer_dns_revision import relaciones
rows=json.loads((p/'dns-paquetes.json').read_text())
expected=json.loads((p/'dns-relaciones.json').read_text())
assert relaciones(rows)==expected
from collections import Counter
v=json.loads((p/'dns-verificacion.json').read_text())
assert len(rows)==v['filas'] and dict(Counter(x['referencia'] for x in rows))==v['por_referencia']
assert sum(x['seleccionados'] for x in v['fuentes'])==len(rows)
print('DNS recalculado: 2520 paquetes; 840 registros DC1; todos con dos candidatos')
assert len(expected)==840 and all(len(x['candidatos_sensor'])==2 for x in expected)
tests=['tests/test_diagnostico_integrado.py', 'tests/test_dns_revision.py', 'tests/test_sonda_adquisicion.py', 'tests/test_ntp_comun.py', 'tests/test_ntp_dos_vip.py', 'tests/test_control_temporal_c10.py', 'tests/test_regla_temporal_prospectiva.py', 'tests/test_observacion_intervalos.py', 'tests/test_arranque_supervision_c10.py', 'tests/test_c10_vigente.py', 'tests/test_c10_componentes.py', 'tests/test_atribucion_c10.py', 'tests/test_contraste_dns.py', 'tests/test_cierre_ventana.py']
raise SystemExit(subprocess.run([sys.executable,'-m','pytest',*tests,'-q','-p','no:cacheprovider'],cwd=root).returncode)
