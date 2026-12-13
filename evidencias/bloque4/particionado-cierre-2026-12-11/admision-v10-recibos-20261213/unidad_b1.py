"""Una sola unidad técnica inocua. No abre interfaces, no ejecuta el programa experimental."""
import hashlib
import json
import os
from pathlib import Path
import signal
import subprocess as sp
import sys
import time

def orden(*args):
    return sp.check_output(args,timeout=15,text=True,stderr=sp.STDOUT).strip()

def prueba(rol,d):
    from recibo_unidad_v10 import propiedades,administrado
    assert rol in ("srvdmz","dc1")
    limite,senal,tipo=(20258491257,"SIGINT","ext") if rol=="srvdmz" else (73498402,"SIGTERM","dns")
    unidad="cf-v2-"+tipo+"-tecnica-20261213-b1"
    base=unidad+".service"
    assert orden("systemctl","show",base,"-p","LoadState","--value")=="not-found"
    assert Path("/sys/fs/cgroup/cgroup.controllers").is_file()
    assert os.statvfs("/").f_bavail*os.statvfs("/").f_frsize>=(25686049765 if rol=="srvdmz" else 3469785240)
    t=time.monotonic()
    # Solamente el usuario del operador. Mensajes de señal vía journal, sin ruta de escritura privilegiada.
    programa="""import signal,time,os,resource,sys
def parar(s,f):
    print('SIGNAL',s,os.getpid(),flush=True)
    sys.exit(0)
signal.signal(signal.SIGTERM,parar)
signal.signal(signal.SIGINT,parar)
print('READY',os.getpid(),resource.getrlimit(resource.RLIMIT_FSIZE)[0],flush=True)
resource.setrlimit(resource.RLIMIT_FSIZE,(1048576,1048576))
time.sleep(50)
sys.exit(7)"""
    cmd=["sudo","-n","systemd-run","--unit="+unidad,"--uid="+str(os.getuid()),"--property=RuntimeMaxSec=180000",
         "--property=LimitFSIZE="+str(limite),"--property=TimeoutStopSec=15","--property=KillSignal="+senal,
         "--property=KillMode=control-group","--property=PrivateNetwork=yes","--property=NoNewPrivileges=yes",
         "/usr/bin/python3","-IB","-c",programa]
    r=dict(rol=rol,unidad=base,version=orden("systemctl","--version").split()[1],monotono_inicio=t,ok=False,muestras=[])
    def muestra():
        st=os.statvfs("/")
        pi=Path("/proc")/str(r["pid_inicial"])
        r["muestras"].append(dict(s=time.monotonic()-t,libre=st.f_bavail*st.f_frsize,
            bloques=st.f_blocks-st.f_bfree,fd=len(list((pi/"fd").glob("*"))) if pi.exists() else 0))
    try:
        orden(*cmd)
        r["creada"]=True
        m=propiedades(base,["ActiveState","MainPID","ControlGroup","InvocationID","LimitFSIZE","RuntimeMaxUSec","TimeoutStopUSec","KillMode","KillSignal","User"])
        pid=int(m["MainPID"])
        assert pid>1 and m["ActiveState"]=="active"
        r.update(inicio=m,pid_inicial=pid)
        for _ in range(3):
            muestra()
            time.sleep(1)
        u=sp.run(["/usr/bin/busctl","--system","call","org.freedesktop.systemd1","/org/freedesktop/systemd1",
                        "org.freedesktop.systemd1.Manager","RefUnit","s",base],capture_output=True,text=True,timeout=5)
        r["directo_rc"]=u.returncode
        r["directo_error"]=u.stderr.strip()[:180]
        r["recibo"]=administrado(unidad,pid,m["InvocationID"])
        inicial,fin=r["recibo"]["inicio"],r["recibo"]["fin"]
        for q in ("inicio","fin"):
            f="/var/lib/cyberflow-recibos-v10/"+m["InvocationID"]+"."+q+".json"
            huella=orden("sudo","-n","/usr/bin/sha256sum",f).split()[0]
            r["copia_"+q]=huella
            assert huella==r["recibo"][q+"_sha256"]
        r["fin"]=fin
        assert inicial["InvocationID"]==m["InvocationID"]
        assert fin==dict(LoadState="loaded",ActiveState="inactive",Result="success",MainPID="0",
                         ExecMainPID=str(pid),ExecMainCode="1",ExecMainStatus="0")
        assert m["LimitFSIZE"]==str(limite) and m["KillMode"]=="control-group"
        assert int(m["KillSignal"])==getattr(signal,senal)
        assert m["TimeoutStopUSec"]=="15s" and m["RuntimeMaxUSec"] in ("2d 2h","50h")
        time.sleep(1)
        lineas=orden("sudo","-n","journalctl","_SYSTEMD_INVOCATION_ID="+m["InvocationID"],"-o","cat","--no-pager").splitlines()
        eventos=[s for s in lineas if s.startswith(("READY ","SIGNAL "))]
        r["eventos"]=eventos
        assert eventos==["READY %s %s"%(pid,limite),"SIGNAL %s %s"%(int(getattr(signal,senal)),pid)]
        r["ok"]=True
    except Exception as exc:
        r["incidencia"]=type(exc).__name__
        r["detalle"]=str(exc)[:180]
        if isinstance(exc,sp.CalledProcessError):r["rc_orden"]=exc.returncode
    finally:
        if "inicio" in r and propiedades(base,["ActiveState","InvocationID","MainPID"])=={
                k:r["inicio"][k] for k in ("ActiveState","InvocationID","MainPID")}:
            orden("sudo","-n","systemctl","stop",unidad)
        if "pid_inicial" in r:
            muestra()
            r["pid_ausente"]=not Path("/proc",str(r["pid_inicial"])).exists()
            cg=Path("/sys/fs/cgroup")/r["inicio"]["ControlGroup"].lstrip("/")
            r["grupo_vacio"]=not cg.exists() or not any(p.read_text().strip() for p in cg.rglob("cgroup.procs"))
            r["ok"]=r["ok"] and r["pid_ausente"] and r["grupo_vacio"]
        r["segundos"]=time.monotonic()-t
        r["ok"]=r["ok"] and r["segundos"]<240
        with (d/"recibo-unidad.json").open("x") as f:
            json.dump(r,f,indent=2)
    return r

if __name__=="__main__":
    d=Path(__file__).resolve().parent
    sys.path.insert(0,str(d))
    print(json.dumps(prueba(sys.argv[1],d)))
