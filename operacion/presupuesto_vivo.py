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
    if not 0 < plan.get("drenaje_max_s",0) <= 1800:raise ValueError("plazo_drenaje_ausente_o_invalido")
    if not 0 < plan.get("generacion_confirmacion_s",150) <= 300:raise ValueError("plazo_confirmacion_invalido")
    vistos=set();ids=set()
    for m in plan["montajes"]:
        if m["id"] in ids:raise ValueError("id_montaje_duplicado")
        ids.add(m["id"])
        k=(m["host"],m["dispositivo"])
        if k in vistos: raise ValueError("montaje_duplicado")
        vistos.add(k)
        partes=m.get("partidas")
        if not partes or sum(x["provision"] for x in partes)!=m["restante"]:
            raise ValueError("partidas_no_conciliadas")
        if len({x["id"] for x in partes})!=len(partes):raise ValueError("id_partida_duplicado")
        rutas=[Path(x["ruta"]) for x in partes]
        if any(not x.is_absolute() for x in rutas):raise ValueError("ruta_relativa")
        for i,a in enumerate(rutas):
            if any(a==b or a in b.parents or b in a.parents for b in rutas[i+1:]):
                raise ValueError("partidas_solapadas")
        for x in partes:
            if type(x["provision"]) is not int or x["provision"]<0 or type(x["inicial"]) is not int or x["inicial"]<0:
                raise ValueError("partida_invalida")
        hosts = (None,"sensor1","clientes","dcadmin@10.10.10.20","srvdmz") if plan.get("politica_fases")==10 else (None,"sensor1")
        if m["host"] not in hosts: raise ValueError("host_no_permitido")
        for n in ("libre_inicial","restante","temporales","drenaje","max_consumo_bytes_s"):
            if type(m[n]) is not int or m[n]<0: raise ValueError("provision_invalida:"+n)
        if type(m.get("reserva_minima",0)) is not int or m.get("reserva_minima",0)<0:raise ValueError("reserva_invalida")
        if m["max_consumo_bytes_s"]==0: raise ValueError("envolvente_sin_definir")
    if not 0 < plan["max_hueco_s"] <= 60: raise ValueError("cadencia_invalida")
    if plan.get("politica_fases")==10:
        if __package__:
            from . import fases_v2
        else:
            import fases_v2
        fases_v2.contrato(plan,plan.get("programa_sha256"))
    return plan

def medir(plan,ejecutor):
    out={}
    if "cierre" in plan:
        import inspect
        import plan_cierre as pc
        c=pc.contrato(plan)
        codigo="import os\nfrom pathlib import Path\n"+inspect.getsource(pc.comprobar)+"\ncomprobar("+repr(c)+");print('{}')"
        ejecutor(["ssh","sensor1","python3 -c "+shlex.quote(codigo)])
    for m in plan["montajes"]:
        codigo="import os,json,time;s=os.statvfs("+repr(m["ruta"])+");print(json.dumps(dict(libre=s.f_bavail*s.f_frsize,dispositivo=os.stat("+repr(m["ruta"])+").st_dev,epoch=time.time())))"
        codigo = """import os,json,time,hashlib
from pathlib import Path
m=MOUNTSPEC
seen=set();consumos={}
for parte in m['partidas']:
 p=Path(parte['ruta']);total=0
 if p.is_symlink():raise ValueError('enlace_no_presupuestado')
 if p.exists() and (not os.access(p,os.R_OK) or p.stat().st_dev!=m['dispositivo']):raise ValueError('ruta_inaccesible_o_ajena')
 if not p.exists() and parte.get('requerida',False):raise ValueError('ruta_requerida_ausente')
 for f in ([p] if p.is_file() else p.rglob('*') if p.exists() else []):
  if f.is_symlink():raise ValueError('enlace_no_presupuestado')
  if not f.is_file():continue
  st=f.stat();key=(st.st_dev,st.st_ino)
  if st.st_dev!=m['dispositivo']:raise ValueError('artefacto_en_otro_montaje')
  if key in seen:raise ValueError('inode_duplicado')
  seen.add(key);total+=st.st_blocks*512
 if parte.get('inodo_inicial') is not None:
  if not p.is_file() or p.stat().st_ino!=parte['inodo_inicial']:raise ValueError('identidad_archivo_cambio')
 if parte.get('ancla_sha256'):
  with p.open('rb') as f:
   f.seek(parte['ancla_offset']);raw=f.read(parte['ancla_bytes'])
  if hashlib.sha256(raw).hexdigest()!=parte['ancla_sha256']:raise ValueError('ancla_archivo_perdida')
 delta=total-parte['inicial']
 consumos[parte['id']]=max(0,delta) if parte.get('tipo')=='servicio_rotativo' else delta
st=os.statvfs(m['ruta'])
print(json.dumps(dict(libre=st.f_bavail*st.f_frsize,dispositivo=os.stat(m['ruta']).st_dev,epoch=time.time(),consumos=consumos)))
""".replace("MOUNTSPEC",repr(m))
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
            reserva=max((m["libre_inicial"]+4)//5,m.get("reserva_minima",0))
            restante=0
            for parte in m["partidas"]:
                c=a["consumos"][parte["id"]]
                if type(c) is not int or c<0:raise ValueError("contador_invalido")
                if c>parte["provision"]:razones.append(key+":"+parte["id"]+":provision_excedida")
                if parte.get("tipo")!="servicio_rotativo" and previo and key in previo and c<previo[key]["consumos"].get(parte["id"],0):
                    razones.append(key+":"+parte["id"]+":artefacto_reducido")
                restante+=max(0,parte["provision"]-c)
            # Lo ya escrito disminuye libre Y restante: no se cuenta de nuevo.
            umbral=reserva+restante+m["temporales"]+m["drenaje"]
            detalle[key]=dict(reserva=reserva,umbral=umbral,libre=a["libre"])
            if plan.get("politica_fases")==10 and "fondo_no_atribuido" in m:
                # Solo se descuenta contra el fondo separado de servicios, nunca de la reserva.
                saldo=m["libre_inicial"]-m.get("imagen_pagada",0)-a["libre"]
                ajeno=max(0,saldo-sum(a["consumos"][x["id"]] for x in m["partidas"]))
                fondo=m["fondo_no_atribuido"]
                if type(fondo) is not int or not 0<=fondo<=m["temporales"]:
                    raise ValueError("fondo_invalido")
                if ajeno>fondo:razones.append(key+":crecimiento_no_atribuido")
                umbral-=min(ajeno,fondo)
                detalle[key].update(umbral=umbral,no_atribuido=ajeno,fondo=fondo)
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
