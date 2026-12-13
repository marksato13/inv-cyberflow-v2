"""Guardián local de un único archivador V2. Nunca señaliza PID leídos de disco."""
import argparse
import json
import os
from pathlib import Path
import re
import signal
import subprocess
import sys
import time

# Clientes deja de producir tras 90 s sin renovación o 120 s sin primer permiso.
# El corte independiente de emergencia no acredita el fin de Clientes.
SIN_CANAL = 150
GRACIA = 30


def hijo_local(argv, **kwargs):
    """Sólo supervisores Linux monohilo. Si desaparece el padre, impedir escrituras huérfanas."""
    import ctypes
    import threading
    if sys.platform != "linux" or threading.active_count()!=1:
        raise RuntimeError("guardian_linux_monohilo_requerido")
    padre = os.getpid()
    prctl = ctypes.CDLL(None).prctl

    def vincular():
        # PR_SET_PDEATHSIG antes de exec, seguido del cotejo para la carrera de fork.
        if prctl(1,signal.SIGKILL,0,0,0)!=0 or os.getppid()!=padre:
            os._exit(125)

    return subprocess.Popen(argv,preexec_fn=vincular,**kwargs)

def guardar(path, obj):
    tmp = path.with_suffix(".tmp-contencion")
    with tmp.open("x",encoding="utf-8") as f:
        json.dump(obj,f,sort_keys=True)
        f.flush()
        os.fsync(f.fileno())
    os.replace(tmp,path)
    fd = os.open(path.parent,os.O_DIRECTORY)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)

def vigilar(carpeta, hijo, activar_antes, tope, *, canal=SIN_CANAL, gracia=GRACIA, paso=.25):
    """hijo es el Popen creado aquí. gzip y la copia se ejecutan en ese mismo proceso."""
    inicio = time.monotonic()
    absoluto = time.time()
    limite = inicio + (tope-absoluto)
    activar = inicio + (activar_antes-absoluto)
    pulso = carpeta/"PERMISO_ARCHIVO"
    ultimo = motivo = None
    vence = None
    fases = []
    def evento(nombre):
        fases.append(dict(fase=nombre,s=time.monotonic()-inicio))
    def pedir(*_):
        nonlocal motivo
        motivo = motivo or "senal_local"
    anterior = signal.signal(signal.SIGTERM,pedir)
    try:
        evento("vigilando")
        while hijo.poll() is None:
            ahora = time.monotonic()
            if ahora >= limite:
                motivo = motivo or "tope_fijo"
            try:
                marca = pulso.stat().st_mtime_ns
                if marca != ultimo:
                    edad = time.time()-marca/1e9
                    if edad < -1 or edad >= canal or (ultimo is not None and marca < ultimo):
                        motivo = motivo or "marca_invalida"
                    ultimo = marca
                    vence = ahora+canal-max(0,edad)
            except FileNotFoundError:
                if ultimo is not None:
                    motivo = motivo or "pulso_perdido"
            except OSError:
                motivo = motivo or "pulso_ilegible"
            if vence is not None and ahora >= vence:
                motivo = motivo or "canal_vencido"
            if vence is None and ahora >= activar:
                motivo = motivo or "canal_no_activado"
            if (carpeta/"PARAR").exists():
                motivo = motivo or "parada_solicitada"
            if motivo:
                evento("term")
                hijo.terminate()
                try:
                    hijo.wait(timeout=gracia)
                except subprocess.TimeoutExpired:
                    evento("kill")
                    hijo.kill()
                    try:
                        hijo.wait(timeout=5)
                    except subprocess.TimeoutExpired:
                        evento("sin_confirmacion")
                break
            time.sleep(paso)
    except BaseException:
        motivo = "error_guardian"
        if hijo.poll() is None:
            hijo.kill()
            try:
                hijo.wait(timeout=5)
            except subprocess.TimeoutExpired:
                evento("sin_confirmacion")
    finally:
        signal.signal(signal.SIGTERM,anterior)
    confirmado = hijo.poll() is not None
    if confirmado:
        evento("recolectado")
    carpeta.mkdir(exist_ok=True)
    man = carpeta/"manifiesto.json"
    try:
        m = json.loads(man.read_bytes())
        valido = isinstance(m,dict) and m.get("ejecucion")==carpeta.name and m.get("estado")=="completa"
    except (OSError,ValueError):
        valido = False
    ok = confirmado and hijo.returncode == 0 and valido and not motivo
    r = dict(ejecucion=carpeta.name, estado="completa" if ok else "incompleta",
             motivo=motivo or ("normal" if ok else "salida_o_manifiesto_invalido"),
             rc=hijo.returncode, confirmado=confirmado, fases=fases)
    guardar(carpeta/"contencion.json",r)
    if not ok and confirmado:
        if not man.exists():
            guardar(man,dict(r,pcap_completo=False,eve_completo=False))
        guardar(carpeta/"estado.json",dict(r,estado="fallo"))
    return 0 if ok else 1

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--activar-antes",type=int,required=True)
    p.add_argument("--tope",type=int,required=True)
    p.add_argument("args",nargs=argparse.REMAINDER)
    a=p.parse_args()
    argv=a.args[1:]
    if a.args[:2]!=["--","--ejecucion"] or not re.fullmatch(r"V2-[A-Z0-9-]+-\d{8}T\d{6}Z",argv[1]):
        p.error("identificador de ejecución inválido")
    dest=Path.home()/"cyberflow-v2"/"capturas"/argv[1]
    if dest.exists() or not time.time()<a.activar_antes<a.tope:
        p.error("destino reutilizado o calendario vencido")
    arch=Path(__file__).resolve().parents[1]/"captura"/"archivar_v2.py"
    h=hijo_local([sys.executable,"-B",str(arch),*argv,"--limites-v10"])
    return vigilar(dest,h,a.activar_antes,a.tope)

if __name__=="__main__":
    sys.exit(main())
