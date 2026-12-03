"""Simulación técnica reproducible, sin red ni relojes del laboratorio.

Genera y conserva en el directorio indicado todos los registros sintéticos.
Mide escritura/evaluación, replay, CPU del proceso y pico de memoria del proceso.
"""
import argparse
import ctypes
import hashlib
import json
import os
from pathlib import Path
import platform
import sys
import time
sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'operacion'))
import observacion_intervalos as o


def memoria():
    if os.name == 'nt':
        from ctypes import wintypes
        class Contadores(ctypes.Structure):
            _fields_=[('cb',wintypes.DWORD),('PageFaultCount',wintypes.DWORD)]+[(n,ctypes.c_size_t) for n in ('PeakWorkingSetSize','WorkingSetSize','QuotaPeakPagedPoolUsage','QuotaPagedPoolUsage','QuotaPeakNonPagedPoolUsage','QuotaNonPagedPoolUsage','PagefileUsage','PeakPagefileUsage')]
        kernel=ctypes.WinDLL('kernel32',use_last_error=True)
        kernel.GetCurrentProcess.argtypes=[];kernel.GetCurrentProcess.restype=wintypes.HANDLE
        api=ctypes.WinDLL('psapi',use_last_error=True).GetProcessMemoryInfo
        api.argtypes=[wintypes.HANDLE,ctypes.POINTER(Contadores),wintypes.DWORD];api.restype=wintypes.BOOL
        c=Contadores();c.cb=ctypes.sizeof(c)
        if not api(kernel.GetCurrentProcess(),ctypes.byref(c),c.cb):raise ctypes.WinError(ctypes.get_last_error())
        return dict(pico_proceso_bytes=c.PeakWorkingSetSize,working_set_bytes=c.WorkingSetSize,metodo='GetProcessMemoryInfo; pico acumulado del proceso, incluye interprete')
    import resource
    rss=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    return dict(pico_proceso_bytes=rss if sys.platform=='darwin' else rss*1024,metodo='getrusage SELF; pico acumulado del proceso')


def ejecutar(destino,duracion,caso):
    destino.mkdir(parents=True,exist_ok=False)
    resultados=[]
    for host in ('sensor','dc1'):
        m=o.Maquina();ruta=destino/(host+'.jsonl');h=hashlib.sha256()
        inicio=time.perf_counter();cpu=time.process_time();max_paso=0
        with ruta.open('wb') as f:
            for i in range(duracion+1):
                if caso=='hueco' and host=='dc1' and i==duracion//2:continue
                raw=1_000_000+i*1_000_000_000
                b=60000 if caso!='limpio' and i%1200 in (100,101) else 200
                salto=2_000_000 if caso=='fallo' and host=='sensor' and i>=duracion-10 else 0
                d=dict(equipo=host,raw_antes_ns=raw-b//2,raw_despues_ns=raw+b//2,
                       raw_ns=raw,wall_ns=1_000_000_000_000+i*1_000_000_000+salto,lectura_bracket_ns=b)
                paso=time.perf_counter()
                d['observacion']=m.observar(d)
                linea=(json.dumps(d,separators=(',',':'))+'\n').encode()
                f.write(linea);h.update(linea)
                max_paso=max(max_paso,time.perf_counter()-paso)
            cierre=dict(tipo='cierre_observacion',protocolo=o.MODO,desde_epoch=1000,hasta_epoch=1000+duracion,resumen=m.resumen(1000,1000+duracion,True))
            linea=(json.dumps(cierre,separators=(',',':'))+'\n').encode();f.write(linea);h.update(linea)
        escritura=time.perf_counter()-inicio;cpu_escritura=time.process_time()-cpu
        memoria_escritura=memoria()
        inicio=time.perf_counter();cpu=time.process_time()
        lector=o.Lector();lector.actualizar(ruta)
        replay=lector.auditor.resumen(1000,1000+duracion,exigir_cierre=True)
        lectura=time.perf_counter()-inicio;cpu_lectura=time.process_time()-cpu
        assert replay==cierre['resumen'],(host,caso,replay,cierre)
        esperado=not ((caso=='hueco' and host=='dc1') or (caso=='fallo' and host=='sensor'))
        assert replay['ok']==esperado
        inicio=time.perf_counter()
        for _ in range(100):lector.actualizar(ruta)
        sin_novedad=(time.perf_counter()-inicio)/100
        resultados.append(dict(host=host,caso=caso,duracion_sintetica_s=duracion,lecturas=m.n,
            bytes=ruta.stat().st_size,sha256=h.hexdigest(),escritura_y_evaluacion_s=escritura,
            cpu_escritura_y_evaluacion_s=cpu_escritura,replay_s=lectura,cpu_replay_s=cpu_lectura,
            max_paso_escritura_s=max_paso,consulta_incremental_sin_novedad_media_s=sin_novedad,
            memoria_tras_escritura=memoria_escritura,memoria_tras_replay=memoria(),resultado=replay))
    return dict(tipo='simulacion_tecnica_no_investigacion',plataforma=platform.platform(),python=sys.version,
                limitacion='no mide scheduling real, transporte SSH, captura ni estabilidad temporal del laboratorio',resultados=resultados)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('destino',type=Path);p.add_argument('--duracion',type=int,choices=(3600,176400),required=True)
    p.add_argument('--caso',choices=('limpio','lentas','hueco','fallo'),required=True)
    a=p.parse_args();r=ejecutar(a.destino,a.duracion,a.caso)
    (a.destino/'resultado.json').write_text(json.dumps(r,indent=2),encoding='utf-8')
    print(json.dumps(r,indent=2))
