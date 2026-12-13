"""Retiene la unidad por D-Bus hasta leer su estado final. No crea servicios."""
import ctypes
import hashlib
import json
import os
import re
from pathlib import Path
import subprocess
import sys

def propiedades(unidad, nombres):
    s = subprocess.check_output(["systemctl","show",unidad,"--no-pager",
                                 "--property="+",".join(nombres)],text=True,timeout=8)
    valores = dict(x.split("=",1) for x in s.splitlines())
    if set(valores)!=set(nombres):
        raise ValueError("propiedades_incompletas")
    return valores

def recoger(unidad, pid):
    if not re.fullmatch(r"cf-v2-(ext|dns)-(v2-[a-z0-9-]+-\d{8}t\d{6}z|tecnica-\d{8}-[a-z0-9]+)",unidad):
        raise ValueError("unidad_ajena")
    if pid<=1:
        raise ValueError("sin_pid_inicial")
    nombre=unidad+".service"
    inicio=propiedades(nombre,["MainPID","ActiveState","ControlGroup","InvocationID"])
    if inicio["ActiveState"]!="active" or inicio["MainPID"]!=str(pid) or not inicio["InvocationID"]:
        raise ValueError("pid_o_estado_cambiado")
    lib=ctypes.CDLL("libsystemd.so.0")
    bus=ctypes.c_void_p()
    if lib.sd_bus_default_system(ctypes.byref(bus))<0:
        raise RuntimeError("sin_bus")
    try:
        rc=lib.sd_bus_call_method(bus,b"org.freedesktop.systemd1",b"/org/freedesktop/systemd1",
                b"org.freedesktop.systemd1.Manager",b"RefUnit",None,None,b"s",nombre.encode())
        if rc<0:
            # Un rechazo de RefUnit no debe dejar una referencia escribiendo.
            # Un stop de seguridad sin recibo sigue siendo un fallo.
            actual=propiedades(nombre,["MainPID","ActiveState","ControlGroup","InvocationID"])
            if actual==inicio and actual["ControlGroup"].endswith("/"+nombre):
                subprocess.run(["sudo","-n","systemctl","stop",unidad],check=True,timeout=35)
            raise OSError(-rc,os.strerror(-rc))
        if inicio!=propiedades(nombre,["MainPID","ActiveState","ControlGroup","InvocationID"]):
            raise ValueError("pid_o_estado_cambiado")
        cg=inicio["ControlGroup"]
        if not cg.startswith("/") or not cg.endswith("/"+nombre):
            raise ValueError("grupo_invalido")
        subprocess.run(["sudo","-n","systemctl","stop",unidad],check=True,timeout=35)
        lista=["LoadState","ActiveState","Result","MainPID","ExecMainPID","ExecMainCode","ExecMainStatus"]
        fin=propiedades(nombre,lista)
        grupo=Path("/sys/fs/cgroup")/cg.lstrip("/")
        if Path("/proc",str(pid)).exists() or (grupo.exists() and
                any(p.read_text().strip() for p in grupo.rglob("cgroup.procs"))):
            raise ValueError("proceso_residual")
        return inicio,fin
    finally:
        lib.sd_bus_flush_close_unref(bus)

def administrado(unidad,pid,invocacion=None):
    if not re.fullmatch(r"cf-v2-(ext|dns)-(v2-[a-z0-9-]+-\d{8}t\d{6}z|tecnica-\d{8}-[a-z0-9]+)",unidad) or pid<=1:
        raise ValueError("identidad_invalida")
    x=propiedades(unidad+".service",["MainPID","ControlGroup","InvocationID","ActiveState"])
    if (x["MainPID"]!=str(pid) or x["ActiveState"]!="active" or
        x["ControlGroup"]!="/system.slice/"+unidad+".service" or
        not re.fullmatch("[0-9a-f]{32}",x["InvocationID"]) or
        (invocacion is not None and x["InvocationID"]!=invocacion)):
        raise ValueError("identidad_cambiada")
    p=subprocess.run(["sudo","-n","/usr/local/sbin/cf-recibo-v10",unidad,str(pid),x["InvocationID"]],
                     text=True,stdout=subprocess.PIPE,timeout=90)
    if not p.stdout:raise RuntimeError("sin_recibo_administrativo")
    r=json.loads(p.stdout)
    if __name__=="__main__":
        print(json.dumps(r,sort_keys=True),file=sys.stderr,flush=True)
    if (p.returncode or not r["ok"] or r["ref_rc"]<0 or r["stop_rc"]!=0 or r["pid"]!=pid or
         r["invocacion"]!=x["InvocationID"] or r["unidad"]!=unidad+".service" or
         any(r["inicio"][k]!=v for k,v in x.items()) or not r["pid_ausente"] or not r["grupo_vacio"]):
        raise ValueError("recibo_no_conforme")
    final={k:v for k,v in r.items() if k not in ("fin_sha256","liberada")}
    if hashlib.sha256((json.dumps(final,sort_keys=True)+"\n").encode()).hexdigest()!=r["fin_sha256"]:
        raise ValueError("recibo_distinto")
    return r

if __name__=="__main__":
    fin=administrado(sys.argv[1],int(sys.argv[2]))["fin"]
    for k,v in fin.items():
        print(k+"="+v)
