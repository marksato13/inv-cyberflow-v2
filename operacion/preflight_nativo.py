"""Preflight de ABI y comando; las llamadas son integración, no puerta temporal."""
import ctypes,json,platform,subprocess,sys,time,resource
from pathlib import Path
from adquirir_reloj import cargar,leer
b=Path(__file__).parent
lib,fn=cargar(); assert fn.restype is ctypes.c_int
assert fn.argtypes==[ctypes.POINTER(ctypes.c_int64)]
raw0=time.clock_gettime_ns(time.CLOCK_MONOTONIC_RAW); w0=time.time_ns()
a,w,z=leer(fn)
w1=time.time_ns();raw1=time.clock_gettime_ns(time.CLOCK_MONOTONIC_RAW)
assert raw0<=a<=z<=raw1 and w0<=w<=w1
for name in ('vigilar_reloj_c10.py','medir_recursos_reloj.py'):
 r=subprocess.run([sys.executable,str(b/name),'--help'],capture_output=True,text=True); assert r.returncode==0,r.stderr
r=subprocess.run(['ldd',str(b/'libcf_reloj.so')],capture_output=True,text=True);assert r.returncode==0 and 'not found' not in r.stdout
print(json.dumps(dict(estado='compatible',arquitectura=platform.machine(),python=sys.version,dependencias=r.stdout,tipos='int64_t[3], retorno int',lectura=[a,w,z],bracket_ns=z-a,limite='integracion ABI, no certifica estabilidad'),indent=2))

