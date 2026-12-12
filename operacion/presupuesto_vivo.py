"""Presupuesto por montaje: lectura administrativa y decision conservadora."""
import argparse
import json
import math
import os
from pathlib import Path
import shlex
import time

def validar(plan):
    if plan.get("version") != 1 or not plan.get("montajes"):
        raise ValueError("plan_presupuestario_ausente")
    vistos=set()
    for m in plan["montajes"]:
        k=(m["host"],m["dispositivo"])
        if k in vistos: raise ValueError("montaje_duplicado")
        vistos.add(k)
        if m["host"] not in (None,"sensor1"): raise ValueError("host_no_permitido")
        for n in ("libre_inicial","restante","temporales","drenaje","max_consumo_bytes_s"):
            if type(m[n]) is not int or m[n]<0: raise ValueError("provision_invalida:"+n)
        if m["max_consumo_bytes_s"]==0: raise ValueError("envolvente_sin_definir")
    if not 0 < plan["max_hueco_s"] <= 60: raise ValueError("cadencia_invalida")
    return plan

def medir(plan,ejecutor):
    out={}
    for m in plan["montajes"]:
        codigo="import os,json,time;s=os.statvfs("+repr(m["ruta"])+");print(json.dumps(dict(libre=s.f_bavail*s.f_frsize,dispositivo=os.stat("+repr(m["ruta"])+").st_dev,epoch=time.time())))"
        cmd=["python3","-c",codigo] if m["host"] is None else ["ssh",m["host"],"python3 -c "+shlex.quote(codigo)]
        out[m["id"]]=json.loads(ejecutor(cmd))
    return out

def evaluar(plan,actual,previo,ahora):
    validar(plan);razones=[];detalle={}
    for m in plan["montajes"]:
        key=m["id"];a=actual.get(key)
        if not isinstance(a,dict):
            razones.append(key+":medicion_ausente");continue
        try:
            if type(a["libre"]) is not int or a["libre"]<0: raise ValueError()
            if a["dispositivo"]!=m["dispositivo"]:razones.append(key+":montaje_cambio")
            if not math.isfinite(a["epoch"]) or not 0<=ahora-a["epoch"]<=plan["max_hueco_s"]:razones.append(key+":medicion_vencida")
            reserva=(m["libre_inicial"]+4)//5
            umbral=reserva+m["restante"]+m["temporales"]+m["drenaje"]
            detalle[key]=dict(reserva=reserva,umbral=umbral,libre=a["libre"])
            if a["libre"]<umbral:razones.append(key+":espacio_insuficiente")
            if previo and key in previo:
                ant=previo[key];dt=a["epoch"]-ant["epoch"]
                if not 0<dt<=plan["max_hueco_s"]:razones.append(key+":seguimiento_perdido")
                elif ant["libre"]-a["libre"]>m["max_consumo_bytes_s"]*dt:razones.append(key+":crecimiento_excesivo")
        except (KeyError,TypeError,ValueError):razones.append(key+":medicion_invalida")
    return dict(ok=not razones,razones=razones,montajes=detalle)

if __name__=="__main__":
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument("plan",type=Path);a=ap.parse_args()
    from vigia_v2 import ejecutar
    try:
        p=validar(json.loads(a.plan.read_text()));r=evaluar(p,medir(p,ejecutar),None,time.time())
        print(json.dumps(r));raise SystemExit(0 if r["ok"] else 4)
    except (OSError,ValueError,KeyError,RuntimeError) as e:
        print(json.dumps(dict(ok=False,razones=[str(e)])));raise SystemExit(4)
