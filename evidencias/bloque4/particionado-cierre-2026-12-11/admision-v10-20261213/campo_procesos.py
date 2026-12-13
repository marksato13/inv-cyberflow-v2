"""Caso técnico único por equipo. Ejecutar desde la cuenta del operador con carpeta nueva."""
import hashlib
import json
import os
from pathlib import Path
import resource
import signal
import subprocess
import sys
import time
from types import SimpleNamespace
from unittest.mock import patch

def escribir(p,obj):
    with p.open("x") as f:
        json.dump(obj,f,sort_keys=True)
        f.flush()
        os.fsync(f.fileno())

def hora():
    return time.monotonic()

def huella(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()

# El doble nunca importa un cliente ni usa una interfaz. Límite duro de 1 MiB.
DOBLE="""import os,signal,resource,time
from pathlib import Path
signal.signal(signal.SIGTERM,signal.SIG_IGN)
resource.setrlimit(resource.RLIMIT_FSIZE,(1048576,1048576))
d=Path(__file__).parent
with (d/'datos.parcial').open('xb',buffering=0) as f:
    (d/'listo').write_text(str(os.getpid()))
    for _ in range(215):
        f.write(bytes(4096))
        time.sleep(1)
"""

def interno(d,rol):
    from contencion_v2 import hijo_local,vigilar
    if rol=="sensor1":
        p=hijo_local([sys.executable,"-IB",str(d/"doble.py")])
        for _ in range(100):
            if (d/"listo").exists(): break
            time.sleep(.025)
        (d/"PERMISO_ARCHIVO").touch(exist_ok=False)
        return vigilar(d,p,time.time()+10,time.time()+215)
    import v2ctl as ctl
    a=SimpleNamespace(ejecucion=d.name,programa=d/"programa.json",contencion_v10=True,
                      requiere_permiso=True,permiso_gracia_s=120,permiso_max_s=90)
    (d/"PERMISO_CAPTURA").touch(exist_ok=False)
    with patch.object(ctl,"RAIZ",d.parent),patch.object(ctl,"GEN",d),patch.object(
         ctl.prg,"cargar",return_value={"perfiles":{"P1":{"origen":"tecnico"}}}),patch.object(
         ctl,"entorno",return_value={}),patch.object(ctl,"relojes",return_value={}):
        return ctl.supervisar(a)

def medir(d,rol,t0):
    ahora=hora()
    arch=d/"datos.parcial"
    vol=os.statvfs(d)
    pid=int((d/"listo").read_text()) if (d/"listo").exists() and (d/"listo").stat().st_size else None
    vivo=False
    fd=0
    if pid:
        try:
            desc=Path("/proc")/str(pid)/"fd"
            vivo=desc.is_dir()
            fd=sum(x.resolve()==arch for x in desc.iterdir())
        except (FileNotFoundError,ProcessLookupError):
            pass
        except PermissionError:
            # El núcleo puede retirar acceso al hijo entre SIGKILL y wait.
            # Registrar la laguna sin interrumpir al padre que debe guardar su RC.
            fd=None
    io=Path("/sys/fs/cgroup/io.stat")
    return dict(s=round(ahora-t0,5),pid=pid,vivo=vivo,fd=fd,
                disponible=vol.f_bavail*vol.f_frsize,bytes=arch.stat().st_size if arch.exists() else 0,
                bloques=arch.stat().st_blocks*512 if arch.exists() else 0,
                wbytes_cgroup=sum(int(v.split("=")[1]) for v in io.read_text().split() if v.startswith("wbytes=")) if os.access(io,os.R_OK) else None)

def caso(d,rol):
    t0=hora()
    assert rol in ("clientes","sensor1") and not d.exists()
    d.mkdir(mode=0o700)
    assert os.statvfs(d).f_bavail*os.statvfs(d).f_frsize>(98580122927 if rol=="sensor1" else 2793920053)
    (d/"original").write_bytes(b"tecnico-v10"*512)
    orig=huella(d/"original")
    (d/"inventario.jsonl").write_text('{"previo":true}\n')
    inv=huella(d/"inventario.jsonl")
    (d/"programa.json").write_text("{}")
    stub=d/("clientes_lab_v2.py" if rol=="clientes" else "doble.py")
    stub.write_text(DOBLE)
    ingreso=d.parent/"campo_procesos.py"
    # El tutor es monohilo, el observador es otro proceso.
    proceso=subprocess.Popen([sys.executable,"-IB",str(ingreso),rol,str(d),"interno"])
    registros=[]
    try:
        for i in range(232):
            fila=medir(d,rol,t0)
            registros.append(fila)
            with (d/"segundos.jsonl").open("a") as out:
                print(json.dumps(fila),file=out)
            if proceso.poll() is not None:
                break
            time.sleep(max(0,t0+i+1-hora()))
        assert proceso.poll() is not None
        t1=hora()
        assert proceso.returncode==(1 if rol=="sensor1" else 0)
        m=json.loads((d/("manifiesto.json" if rol=="sensor1" else "manifiesto-fin.json")).read_text())
        assert m["estado"]=="incompleta"
        if rol=="sensor1":
            fin=json.loads((d/"contencion.json").read_text())
            assert fin["rc"]==-9 and fin["confirmado"] and fin["motivo"]=="canal_vencido"
            assert 150<=fin["fases"][1]["s"]<153 and 180<=fin["fases"][2]["s"]<184
        else:
            assert m["motivo"]=="sin_permiso_captura" and m["codigos"]=={"P1":-9}
            assert 105<=t1-t0<116
            fin={k:m[k] for k in ("codigos","motivo","terminacion_forzada")}
        copia=huella(d/"datos.parcial")
        for _ in range(10):
            time.sleep(1)
            registros.append(medir(d,rol,t0))
            assert huella(d/"datos.parcial")==copia
        assert huella(d/"original")==orig and huella(d/"inventario.jsonl")==inv
        assert any(x["fd"] for x in registros) and not registros[-1]["vivo"]
        assert all(x["fd"] is not None for x in registros[-10:])
        assert not Path("/proc",str(proceso.pid)).exists()
        assert 0<registros[-1]["bytes"]<=1048576 and hora()-t0<240
        return dict(ok=True,rol=rol,rc_tutor=proceso.returncode,recibo=fin,parcial=copia,
                    estado=m["estado"],s_fin=t1-t0,s_total=hora()-t0,monotono_inicio=t0,
                    pid_tutor=proceso.pid,muestras=registros,original=orig,inventario=inv,
                    estabilidad_s=10,procesos_y_fd_propios=0,
                    muestras_fd_ilegibles=sum(x["fd"] is None for x in registros))
    finally:
        if proceso.poll() is None:
            proceso.kill()
            proceso.wait(timeout=3)

if __name__=="__main__":
    os.umask(0o077)
    sys.path.insert(0,str(Path.home()/"cyberflow-v2/codigo/operacion"))
    rol,d=sys.argv[1],Path(sys.argv[2]).resolve()
    if len(sys.argv)>3:
        sys.exit(interno(d,rol))
    res=caso(d,rol)
    escribir(d/"recibo-tecnico.json",res)
    print(json.dumps(res))
