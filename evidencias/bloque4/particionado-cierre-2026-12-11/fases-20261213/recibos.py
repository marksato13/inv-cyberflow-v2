"""Ensayo diferencial de cierre. Solo procesos Python propios, sin sudo ni tráfico."""
import json
import os
from pathlib import Path
import signal
import subprocess
import sys
import time
from unittest.mock import patch

raiz = Path(__file__).resolve().parents[4]
sys.path.insert(0,str(raiz/"operacion"))
import guardia_cierre as g
import contencion_v2 as c
import estado_global as eg
import fases_v2 as f
import vigilar_referencias as vr
import v2ctl
from types import SimpleNamespace


def main(d):
    d.mkdir()
    ident="V2-FIN-20261213T000000Z"
    r={}
    for nombre in ("contencion","manifiesto-generador","manifiesto-archivador"):
        (d/(nombre+".json")).write_text(json.dumps(dict(ejecucion=ident,estado="completa",confirmado=True,rc=0)))
    assert not g.confirmar(d,ident)
    for rol in ("ext","dns"):
        p=d/("cf-v2-"+rol+"-"+ident.lower())
        p.with_suffix(".pid-inicial").write_text("4711\n")
        fin=p.with_suffix(".fin")
        ok=("LoadState=loaded\nActiveState=inactive\nMainPID=0\nResult=success\n"
            "ExecMainPID=4711\nExecMainCode=1\nExecMainStatus=0\n")
        fin.write_text(ok)
    assert g.confirmar(d,ident)
    r["confirmacion_con_dos_recibos"]=True
    (d/"lanzamiento.json").write_text(json.dumps(dict(contencion_v10=True,programa_sha256=f.PROGRAMA)))
    (d/"presupuesto-plan.json").write_text(json.dumps(dict(politica_fases=10,programa_sha256=f.PROGRAMA)))
    for k,valor in (("sin_rc",ok.split("ExecMainStatus")[0]),("otro_pid",ok.replace("4711","14")),
                    ("unidad_descargada",ok.replace("loaded","not-found")),("rc_fallido",ok.replace("Status=0","Status=1")),
                    ("senal",ok.replace("Code=1","Code=2"))):
        fin.write_text(valor)
        assert not g.confirmar(d,ident)
        ev=eg.evaluar(ident,d,d,d)
        assert ev["global"]=="no_aprobada" and "contencion:referencia_no_confirmada" in ev["motivos"]
        r[k]=ev["global"]
    fin.write_text(ok)
    (d/"referencia-fallida").touch()
    assert not g.confirmar(d,ident)
    # Un PID ajeno no recibe señales, incluso si aparece en el fichero esperado.
    guion=d/"sondeo_span.py"
    guion.write_text("import time;time.sleep(30)")
    pid=d/"sondeo-span.pid"
    testigo=subprocess.Popen([sys.executable,"-c","import time;time.sleep(30)"])
    propio=c.hijo_local([sys.executable,str(guion),"--salida",str(d/"sondeo-span.jsonl"),"--pid",str(pid)])
    try:
        with patch.object(g,"__file__",str(d/"guardia_cierre.py")):
            pid.write_text(str(testigo.pid))
            try:
                g.parar_observador(d,"sondeo-span")
            except ValueError:
                pass
            else:
                raise AssertionError("PID incorrecto aceptado")
            pid.write_text(str(propio.pid))
            g.parar_observador(d,"sondeo-span")
        assert propio.wait(timeout=2)==-signal.SIGTERM and testigo.poll() is None
        r.update(testigo_intacto=True,rc_observador=propio.returncode)
    finally:
        for x in (testigo,propio):
            if x.poll() is None:
                x.kill()
            x.wait()
    # El nieto pierde al tutor y termina antes de cerrar el descriptor heredado.
    # Un subreaper local permite leer el RC incluso después de salir el padre.
    import ctypes
    assert ctypes.CDLL(None).prctl(36,1,0,0,0)==0
    tutor=subprocess.Popen([sys.executable,"-B",__file__,"--tutor"],stdout=subprocess.PIPE,text=True)
    nieto=int(tutor.stdout.readline())
    assert tutor.wait(timeout=5)==0
    for _ in range(300):
        p,status=os.waitpid(nieto,os.WNOHANG)
        if p==nieto:
            break
        time.sleep(.01)
    assert p==nieto and os.waitstatus_to_exitcode(status)==-signal.SIGKILL
    r["rc_al_perder_tutor"]=os.waitstatus_to_exitcode(status)
    # La reserva puede peligrar antes del piso de 1 GB y debe pedir la parada.
    ordenes=[]
    def simular(h,cmd):
        if "systemctl stop" in cmd:
            ordenes.append(cmd)
            return 0,""
        return (0,"vivo 10 22000000000") if h=="srvdmz" else (0,"active 10 10 35100000000")
    a=SimpleNamespace(contencion_v10=True,salida=d/"tecnica.jsonl",ejecucion=ident,
         generador_desde=1,generador_hasta=2,minimo_gb_srvdmz=1,minimo_gb_dc1=1)
    vr.Vigilante(a,ejecutor=simular,reloj=lambda:1).paso()
    assert ordenes==["sudo -n systemctl stop cf-v2-ext-"+ident.lower()]
    r["parada_previa_al_piso"]=True
    r["python"]=sys.version.split()[0]
    print(json.dumps(r,indent=2,sort_keys=True))

if __name__=="__main__":
    if sys.argv[1]=="--tutor":
        hijo=c.hijo_local([sys.executable,"-c","import time;time.sleep(6)"])
        print(hijo.pid,flush=True)
    else:
        main(Path(sys.argv[1]).resolve())
