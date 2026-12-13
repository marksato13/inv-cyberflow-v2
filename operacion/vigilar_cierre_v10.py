"""Monitorea libre y tiempo durante el cierre, sin controlar servicios externos."""
import hashlib
import json
from pathlib import Path
import os
import sys
import time

def decision(segundos, libres, montajes):
    causas=[]
    if segundos>=14400:
        causas.append("cuatro_horas_agotadas")
    for m in montajes:
        k=m["id"]
        if k not in libres or libres[k]["dispositivo"]!=m["dispositivo"]:
            causas.append(k+":sin_medicion_o_dispositivo")
            continue
        # Una vuelta completa de margen antes de la reserva, incluso con un hueco de 60 s.
        if libres[k]["libre"]<m["reserva_minima"]+60*m["max_consumo_bytes_s"]:
            causas.append(k+":reserva_en_riesgo")
    return dict(segundos=segundos,alerta=segundos>=12600,detener=bool(causas),motivos=causas)

def main(d,ppid):
    import fases_v2 as f
    from vigia_v2 import ejecutar
    ruta=d/"presupuesto-plan.json"
    b=ruta.read_bytes()
    esperado=(d/"presupuesto-plan.sha256").read_text().strip()
    if hashlib.sha256(b).hexdigest()!=esperado:
        raise ValueError("plan_cambiado")
    plan=json.loads(b)
    f.contrato(plan,f.PROGRAMA)
    marca=d/"inicio-cierre-v10"
    if not marca.exists():
        with marca.open("x") as archivo:
            print(time.time(),file=archivo)
    inicial=float(marca.read_text())
    t=time.monotonic()-max(0,time.time()-inicial)
    while os.getppid()==ppid and not (d/"fin-cierre-v10").exists():
        l={}
        antes=time.monotonic()
        for m in plan["montajes"]:
            orden="import os,json;p="+repr(m["ruta"])+";s=os.statvfs(p);print(json.dumps(dict(libre=s.f_bavail*s.f_frsize,dispositivo=os.stat(p).st_dev)))"
            try:
                import shlex
                cmd=["ssh",m["host"],"python3 -c "+shlex.quote(orden)] if m["host"] else ["python3","-c",orden]
                l[m["id"]]=json.loads(ejecutar(cmd))
            except Exception:
                break
        x=decision(time.monotonic()-t,l,plan["montajes"])
        if time.monotonic()-antes>60 or hashlib.sha256(ruta.read_bytes()).hexdigest()!=esperado:
            x["motivos"].append("hueco_o_cambio_de_plan")
            x["detener"]=True
        with (d/"seguimiento-cierre.jsonl").open("a") as out:
            print(json.dumps(dict(x,lecturas=l,sha256=esperado,epoch=time.time())),file=out)
        if x["alerta"]:
            (d/"intervencion-cierre").touch()
        if x["detener"]:
            (d/"suspender-cierre").touch()
            return 4
        (d/"control-cierre-ok").touch()
        for _ in range(20):
            if os.getppid()!=ppid or (d/"fin-cierre-v10").exists():
                return 0
            time.sleep(1)
    return 0

if __name__=="__main__":
    sys.exit(main(Path(sys.argv[1]),int(sys.argv[2])))
