"""Envoltorio Linux: recursos acumulados del único hijo, fuera de adquisición."""
import argparse,json,resource,subprocess,time
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('salida',type=Path);p.add_argument('comando',nargs=argparse.REMAINDER)
a=p.parse_args()
if a.salida.exists() or not a.comando: p.error('salida existente o comando ausente')
t=time.monotonic(); r=subprocess.run(a.comando); u=resource.getrusage(resource.RUSAGE_CHILDREN)
a.salida.write_text(json.dumps(dict(rc=r.returncode,elapsed_s=time.monotonic()-t,user_s=u.ru_utime,system_s=u.ru_stime,maxrss_kib=u.ru_maxrss,minor_faults=u.ru_minflt,major_faults=u.ru_majflt,voluntary_context_switches=u.ru_nvcsw,involuntary_context_switches=u.ru_nivcsw,limite='recursos acumulados del hijo; no localiza causalmente pausas ni incluye CPU ready del hipervisor'),indent=2)+'\n')
raise SystemExit(r.returncode)
