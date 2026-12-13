"""Recepción del fin de componentes del ID, sin ejecutar comandos remotos."""
import json
import os
from pathlib import Path
import select
import signal
import sys


def parar_observador(d, nombre):
    # El descriptor conserva la identidad aunque se reutilice el número de PID.
    guion = {"sondeo-span": "sondeo_span.py", "referencias": "vigilar_referencias.py"}[nombre]
    pid = int((d / (nombre + ".pid")).read_text())
    if pid <= 1:
        raise ValueError("pid_invalido")
    fd = os.pidfd_open(pid)
    try:
        args = (Path("/proc") / str(pid) / "cmdline").read_bytes().decode().rstrip("\0").split("\0")
        if (args[1] != str(Path(__file__).resolve().with_name(guion)) or
                args[args.index("--salida")+1] != str(d / (nombre+".jsonl")) or
                args[args.index("--pid")+1] != str(d / (nombre+".pid"))):
            raise ValueError("observador_ajeno")
        signal.pidfd_send_signal(fd, signal.SIGTERM)
        poll = select.poll()
        poll.register(fd, select.POLLIN)
        if not any(mask & select.POLLIN for _,mask in poll.poll(20000)):
            raise ValueError("observador_sin_confirmar")
    finally:
        os.close(fd)


def referencias(d, ident):
    for rol in ("ext","dns"):
        base = d / ("cf-v2-" + rol + "-" + ident.lower())
        try:
            pid = int(base.with_suffix(".pid-inicial").read_text())
            lines = base.with_suffix(".fin").read_text().splitlines()
            datos = dict(line.split("=",1) for line in lines)
            esperado = dict(LoadState="loaded", ActiveState="inactive", Result="success",
                            ExecMainPID=str(pid), ExecMainCode="1", ExecMainStatus="0", MainPID="0")
            if pid <= 1 or len(lines)!=len(esperado) or datos!=esperado:
                return False
        except (ValueError,OSError):
            return False
    return True


def confirmar(d, ident):
    if not referencias(d,ident) or (d/"referencia-fallida").exists():
        return False
    for nombre in ("contencion", "manifiesto-archivador", "manifiesto-generador"):
        obj = json.loads((d/(nombre+".json")).read_bytes())
        if obj.get("ejecucion")!=ident or obj.get("estado")!="completa":
            return False
        if nombre=="contencion" and (obj.get("confirmado") is not True or obj.get("rc")!=0):
            return False
    return True


if __name__=="__main__":
    d=Path(sys.argv[1])
    if sys.argv[2]=="confirmar":
        sys.exit(0 if confirmar(d,sys.argv[3]) else 4)
    parar_observador(d,sys.argv[2])
