"""Retiene la unidad por D-Bus hasta leer su estado final. No crea servicios."""
import ctypes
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

if __name__=="__main__":
    previo,fin=recoger(sys.argv[1],int(sys.argv[2]))
    for k,v in fin.items():
        print(k+"="+v)
