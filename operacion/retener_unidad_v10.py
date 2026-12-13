#!/usr/bin/python3 -I
"""Auxiliar local de propósito único. No crea ni reinicia unidades ni acepta órdenes."""
import ctypes
import hashlib
import json
import os
from pathlib import Path
import re
import socket
import subprocess
import sys
import time

RAIZ=Path("/var/lib/cyberflow-recibos-v10")
ROLES={"vm-ad-dc":("dns",15,73498402),"srv-dmz":("ext",2,20258491257)}
INICIO="Id,LoadState,ActiveState,MainPID,InvocationID,ControlGroup,KillSignal,KillMode,LimitFSIZE,Transient,User"
FINAL="LoadState,ActiveState,Result,MainPID,ExecMainPID,ExecMainCode,ExecMainStatus"
ENTORNO={"LANG":"C","PATH":"/usr/bin:/usr/sbin","SYSTEMD_PAGER":"cat"}

def validar(host,unidad,pid,instancia):
    rol,senal,limite=ROLES[host]
    if (not re.fullmatch(r"cf-v2-"+rol+r"-(?:v2-[a-z0-9-]+-\d{8}t\d{6}z|tecnica-\d{8}-[a-z0-9]+)",unidad)
        or len(unidad)>210 or pid<=1 or not re.fullmatch(r"[a-f0-9]{32}",instancia)
        or int(instancia,16)==0):
        raise ValueError("identidad_no_admitida")
    return senal,limite

def propiedades(nombre,campos):
    b=subprocess.check_output(["/usr/bin/systemctl","show","--no-pager","--property="+campos,nombre],
                              env=ENTORNO,text=True,timeout=8)
    x=dict(f.split("=",1) for f in b.splitlines())
    if set(x)!=set(campos.split(",")):
        raise ValueError("faltan_propiedades")
    return x

def verificar(x,n,pid,inst,senal,limite):
    requeridas=dict(Id=n,MainPID=str(pid),InvocationID=inst,ControlGroup="/system.slice/"+n,
        LoadState="loaded",ActiveState="active",KillMode="control-group",KillSignal=str(senal),
        LimitFSIZE=str(limite),Transient="yes")
    if not all(x.get(k)==v for k,v in requeridas.items()):
        raise ValueError("propiedades_o_identidad_distintas")
    if "-tecnica-" in n and x["User"]!="1000":
        raise ValueError("uid_tecnico_distinto")

def escribir(r,n):
    p=RAIZ/(r["invocacion"]+"."+n+".json")
    b=(json.dumps(r,sort_keys=True)+"\n").encode()
    with p.open("xb") as f:
        f.write(b)
        f.flush()
        os.fsync(f.fileno())
    if sys.platform=="linux":
        fd=os.open(RAIZ,os.O_RDONLY|os.O_DIRECTORY)
        try:os.fsync(fd)
        finally:os.close(fd)
    return hashlib.sha256(b).hexdigest()

def grupo_vacio(cg):
    d=Path("/sys/fs/cgroup")/cg.lstrip("/")
    try:
        return dict(x.split() for x in (d/"cgroup.events").read_text().splitlines())["populated"]=="0"
    except FileNotFoundError:
        return not d.exists()

def ejecutar(host,unidad,pid,inst):
    senal,limite=validar(host,unidad,pid,inst)
    nombre=unidad+".service"
    x=propiedades(nombre,INICIO)
    verificar(x,nombre,pid,inst,senal,limite)
    r=dict(unidad=nombre,invocacion=inst,inicio=x,pid=pid,senal=senal,antes=time.time(),
           auxiliar_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest())
    lib=ctypes.CDLL("libsystemd.so.0")
    bus=ctypes.c_void_p()
    rc=lib.sd_bus_default_system(ctypes.byref(bus))
    if rc<0:raise OSError(-rc,"sin_bus")
    try:
        rc=lib.sd_bus_call_method(bus,b"org.freedesktop.systemd1",b"/org/freedesktop/systemd1",
              b"org.freedesktop.systemd1.Manager",b"RefUnit",None,None,b"s",nombre.encode())
        r["ref_rc"]=rc
        if rc<0:raise OSError(-rc,"RefUnit")
        if propiedades(nombre,INICIO)!=x:
            raise ValueError("identidad_cambiada")
        r["retenida"]=time.time()
        r["inicio_sha256"]=escribir(r,"inicio")
        rc=subprocess.run(["/usr/bin/systemctl","stop",nombre],env=ENTORNO,timeout=35).returncode
        r["stop_rc"]=rc
        r["fin"]=propiedades(nombre,FINAL)
        r["grupo_vacio"]=grupo_vacio(x["ControlGroup"])
        r["pid_ausente"]=not Path("/proc",str(pid)).exists()
        r["comprobado"]=time.time()
        r["ok"]=(rc==0 and r["grupo_vacio"] and r["pid_ausente"] and
          r["fin"]==dict(LoadState="loaded",ActiveState="inactive",Result="success",MainPID="0",
            ExecMainPID=str(pid),ExecMainCode="1",ExecMainStatus="0"))
        r["fin_sha256"]=escribir(r,"fin")
    except Exception as error:
        r.update(ok=False,incidencia=type(error).__name__,errno=getattr(error,"errno",None))
        # No actuar sobre un reemplazo. Un stop de seguridad nunca otorga conformidad.
        if "stop_rc" not in r and propiedades(nombre,INICIO)==x:
            r["seguridad_rc"]=subprocess.run(["/usr/bin/systemctl","stop",nombre],
                                             env=ENTORNO,timeout=35).returncode
        r["error_sha256"]=escribir(r,"error")
    finally:
        lib.sd_bus_flush_close_unref(bus)
    r["liberada"]=time.time()
    return r

if __name__=="__main__":
    if len(sys.argv)!=4 or os.geteuid()!=0 or not sys.flags.isolated or os.environ.get("SUDO_UID")!="1000":
        raise SystemExit(2)
    os.umask(0o077)
    os.chdir("/")
    os.environ.clear()
    os.environ.update(ENTORNO)
    if RAIZ.is_symlink() or not RAIZ.is_dir() or RAIZ.stat().st_uid!=0 or RAIZ.stat().st_mode&0o777!=0o700:
        raise SystemExit(3)
    r=ejecutar(socket.gethostname().split(".")[0].lower(),sys.argv[1],int(sys.argv[2]),sys.argv[3])
    print(json.dumps(r,sort_keys=True))
    raise SystemExit(0 if r["ok"] else 4)
