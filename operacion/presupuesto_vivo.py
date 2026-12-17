"""Presupuesto por montaje: lectura administrativa y decision conservadora."""
import argparse
import json
import math
import os
from pathlib import Path
import shlex
import time

MAX_RAFAGA_BYTES = 16 * 1024 * 1024
MAX_RAFAGA_SEGUNDOS = 16
TOLERANCIA_MEDICION_S = 600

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

def medir(plan,ejecutor,*,reloj=time.time,traza=None,vivo=False):
    out={}
    if "cierre" in plan:
        import inspect
        import plan_cierre as pc
        c=pc.contrato(plan)
        codigo="import os\nfrom pathlib import Path\n"+inspect.getsource(pc.comprobar)+"\ncomprobar("+repr(c)+");print('{}')"
        ejecutor(["ssh","sensor1","python3 -c "+shlex.quote(codigo)])
    # Mantener el orden relativo en cada grupo. Terminar en el reloj evaluador
    # evita que el último sello provenga de otro equipo. Sin espera ni reintento.
    orden=plan["montajes"]
    if plan.get("politica_fases")==10:
        orden=sorted(orden,key=lambda m:m["host"] is None)
    for m in orden:
        codigo = """import os,json,time,hashlib
from pathlib import Path
m=MOUNTSPEC
vivo=VIVO
def contabilizar(m):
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
 return consumos
error=None
try:
 consumos=contabilizar(m)
except (ValueError,OSError) as exc:
 if not vivo:raise
 consumos={}
 error=type(exc).__name__
st=os.statvfs(m['ruta'])
print(json.dumps(dict(libre=st.f_bavail*st.f_frsize,dispositivo=os.stat(m['ruta']).st_dev,epoch=time.time(),consumos=consumos,**({'error_contabilidad':error} if error else {}))))
""".replace("VIVO", repr(vivo)).replace("MOUNTSPEC", repr(m))
        cmd=["python3","-c",codigo] if m["host"] is None else ["ssh",m["host"],"python3 -c "+shlex.quote(codigo)]
        fila={"id":m["id"],"inicio":reloj(),"mono_inicio_ns":time.monotonic_ns()}
        if traza is not None:
            traza.append(fila)
        try:
            out[m["id"]]=json.loads(ejecutor(cmd))
        except Exception as exc:
            fila["error"]=type(exc).__name__
            if not vivo:
                raise
        finally:
            fila.update(fin=reloj(),mono_fin_ns=time.monotonic_ns())
            s=out.get(m["id"])
            if isinstance(s,dict):
                fila["epoch"]=sello(s.get("epoch"))
    return out

def sello(x):
    if type(x) not in (int,float):
        return None
    return x if math.isfinite(x) else str(x)

def vigencia(marca,ahora,limite):
    if type(marca) not in (float,int):
        return "ausente_o_invalida",None
    if not math.isfinite(marca):
        return "no_finita",None
    if type(ahora) not in (int,float) or not math.isfinite(ahora):
        return "evaluador_invalido",None
    edad=ahora-marca
    if not math.isfinite(edad):
        return "edad_no_finita",None
    if edad<0:
        return "adelantada",edad
    return ("antigua" if edad>limite else "vigente"),edad

def ciclo(plan,ejecutor,previo,reloj=time.time,*,vivo=False):
    traza=[]
    try:
        actual=medir(plan,ejecutor,reloj=reloj,traza=traza,**({"vivo":True} if vivo else {}))
        ahora=reloj()
        r=evaluar(plan,actual,previo,ahora,vivo=vivo)
        for key, montaje in r["montajes"].items():
            actual[key]["exceso_consumo_bytes"] = montaje.get("exceso_consumo_bytes", 0)
        for x in traza:
            a=actual.get(x["id"])
            t=a.get("epoch") if isinstance(a,dict) else None
            x["estado"],x["edad_s"]=vigencia(t,ahora,plan["max_hueco_s"])
            x["evaluacion"]=sello(ahora)
    except Exception as exc:
        actual={}
        r=dict(ok=False,razones=["medicion_o_plan_ausente:"+type(exc).__name__])
    r["adquisicion"]=traza
    return actual,r

def exceso_consumo(anterior, libre, segundos, tasa):
    """Acumula el consumo sobre la tasa sin guardar crédito de periodos ociosos."""
    consumido = max(0, anterior["libre"] - libre)
    return max(0, anterior.get("exceso_consumo_bytes", 0) + consumido - tasa * segundos)

def evaluar(plan,actual,previo,ahora,*,vivo=False):
    validar(plan);razones=[];alertas=[];detalle={}
    for m in plan["montajes"]:
        key=m["id"];a=actual.get(key)
        if not isinstance(a,dict):
            razones.append(key+":medicion_ausente");continue
        try:
            if type(a["libre"]) is not int or a["libre"]<0: raise ValueError()
            if a["dispositivo"]!=m["dispositivo"]:
                razones.append(key+":montaje_cambio")
                if vivo:continue
            estado,_=vigencia(a["epoch"],ahora,plan["max_hueco_s"])
            if estado=="ausente_o_invalida":raise ValueError("epoch_invalido")
            if estado!="vigente":
                razones.append(key+":medicion_vencida")
                if vivo:continue
            reserva=max((m["libre_inicial"]+4)//5,m.get("reserva_minima",0))
            if vivo:
                detalle[key]=dict(reserva=reserva,libre=a["libre"])
                if a.get("error_contabilidad"):
                    alertas.append(dict(montaje=key,motivo="contabilidad_inaccesible",
                                        error=a["error_contabilidad"]))
                    continue
            restante=0
            for parte in m["partidas"]:
                c=a["consumos"][parte["id"]]
                if type(c) is not int or c<0:
                    if not vivo:raise ValueError("contador_invalido")
                    alertas.append(dict(montaje=key,partida=parte["id"],motivo="contador_invalido",consumo=c))
                    c=0
                if c>parte["provision"]:
                    if vivo:alertas.append(dict(montaje=key,partida=parte["id"],motivo="provision_excedida",consumo=c,provision=parte["provision"]))
                    else:razones.append(key+":"+parte["id"]+":provision_excedida")
                if parte.get("tipo")!="servicio_rotativo" and previo and key in previo and c<previo[key]["consumos"].get(parte["id"],0):
                    if vivo:alertas.append(dict(montaje=key,partida=parte["id"],motivo="artefacto_reducido",consumo=c))
                    else:razones.append(key+":"+parte["id"]+":artefacto_reducido")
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
                if ajeno>fondo:
                    if vivo:alertas.append(dict(montaje=key,motivo="crecimiento_no_atribuido",no_atribuido=ajeno,fondo=fondo))
                    else:razones.append(key+":crecimiento_no_atribuido")
                umbral-=min(ajeno,fondo)
                detalle[key].update(umbral=umbral,no_atribuido=ajeno,fondo=fondo)
            if a["libre"]<umbral:
                if vivo:alertas.append(dict(montaje=key,motivo="espacio_proyectado_insuficiente",libre=a["libre"],umbral=umbral))
                else:razones.append(key+":espacio_insuficiente")
            if previo and key in previo:
                ant=previo[key];dt=a["epoch"]-ant["epoch"]
                if not 0<dt<=plan["max_hueco_s"]:
                    if vivo:alertas.append(dict(montaje=key,motivo="seguimiento_perdido",intervalo_s=dt))
                    else:razones.append(key+":seguimiento_perdido")
                else:
                    tasa = m["max_consumo_bytes_s"]
                    exceso = exceso_consumo(ant, a["libre"], dt, tasa)
                    detalle[key]["exceso_consumo_bytes"] = exceso
                    limite = min(MAX_RAFAGA_BYTES, MAX_RAFAGA_SEGUNDOS * tasa)
                    if exceso > limite:
                        alertas.append(dict(
                            montaje=key, motivo="crecimiento_excesivo",
                            epoch_previo=ant["epoch"], epoch=a["epoch"], intervalo_s=dt,
                            libre_previo=ant["libre"], libre=a["libre"],
                            tasa_max_bytes_s=tasa, exceso_consumo_bytes=exceso,
                            limite_rafaga_bytes=limite,
                        ))
        except (KeyError,TypeError,ValueError):razones.append(key+":medicion_invalida")
    return dict(ok=not razones,razones=razones,alertas=alertas,montajes=detalle)


def remediar(m, ejecutor, desde):
    """Limita la limpieza a la caché de paquetes y al journal histórico del montaje."""
    codigo = """import json, os, subprocess
from pathlib import Path
m, desde = ARGUMENTOS
def mismo_montaje(ruta):
    return ruta.exists() and ruta.stat().st_dev == m['dispositivo']
def libre():
    ruta = Path(m['ruta'])
    if not mismo_montaje(ruta):
        raise RuntimeError('montaje_cambio')
    s = os.statvfs(ruta)
    return s.f_bavail * s.f_frsize
def ejecutar(orden):
    try:
        p = subprocess.run(prefijo + orden, capture_output=True, text=True, timeout=6)
        return dict(rc=p.returncode)
    except (OSError, subprocess.TimeoutExpired) as exc:
        return dict(error=type(exc).__name__)
antes = libre()
prefijo = ['sudo', '-n'] if m['host'] in ('srvdmz', 'dcadmin@10.10.10.20') else []
acciones = {}
for base in (Path('/var/log/journal'), Path('/run/log/journal')):
    if not mismo_montaje(base):
        continue
    try:
        for directorio in sorted(base.iterdir()):
            if directorio.is_symlink() or not directorio.is_dir() or not mismo_montaje(directorio):
                continue
            archivados = [p for p in directorio.iterdir() if p.name.endswith(('.journal', '.journal~'))
                          and ('@' in p.name or p.name.endswith('.journal~'))]
            if any(p.is_symlink() or p.stat().st_mtime >= desde for p in archivados):
                acciones[str(directorio)] = dict(estado='journal_de_la_captura_preservado')
                continue
            acciones[str(directorio)] = ejecutar(['journalctl', '--directory=' + str(directorio),
                                                 '--vacuum-size=128M'])
    except OSError as exc:
        acciones[str(base)] = dict(error=type(exc).__name__)
if prefijo and mismo_montaje(Path('/var/cache/apt/archives')):
    acciones['apt'] = ejecutar(['apt-get', 'clean'])
despues = libre()
print(json.dumps(dict(libre_antes=antes, libre_despues=despues,
                      bytes_liberados=max(0, despues-antes), acciones=acciones)))
""".replace("ARGUMENTOS", repr((m, desde)))
    comando = ["python3", "-c", codigo]
    if m["host"] is not None:
        comando = ["ssh", m["host"], "python3 -c " + shlex.quote(codigo)]
    return json.loads(ejecutor(comando))


def medir_libre(m, ejecutor):
    codigo = """import json, os
ruta = RUTA
s = os.statvfs(ruta)
print(json.dumps(dict(libre=s.f_bavail*s.f_frsize, dispositivo=os.stat(ruta).st_dev)))
""".replace("RUTA", repr(m["ruta"]))
    comando = ["python3", "-c", codigo]
    if m["host"] is not None:
        comando = ["ssh", m["host"], "python3 -c " + shlex.quote(codigo)]
    lectura = json.loads(ejecutor(comando))
    if lectura["dispositivo"] != m["dispositivo"] or type(lectura["libre"]) is not int or lectura["libre"] < 0:
        raise ValueError("medicion_libre_invalida")
    return lectura["libre"]


if __name__=="__main__":
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument("plan",type=Path);a=ap.parse_args()
    from vigia_v2 import ejecutar
    try:
        p=validar(json.loads(a.plan.read_text()));_,r=ciclo(p,ejecutar,None)
        print(json.dumps(r));raise SystemExit(0 if r["ok"] else 4)
    except (OSError,ValueError,KeyError,RuntimeError) as e:
        print(json.dumps(dict(ok=False,razones=[str(e)])));raise SystemExit(4)
