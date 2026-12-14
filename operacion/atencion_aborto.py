"""Continuación local de un aborto de presupuesto C49 confirmado, sin permisos de arranque."""
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import time

def evento(d,tipo,**datos):
    with (d/"atencion-aborto.jsonl").open("a") as f:
        print(json.dumps(dict(tipo=tipo,utc_epoch=time.time(),**datos),sort_keys=True),file=f)
        f.flush()
        os.fsync(f.fileno())

def comprobar(d,ident,sha,candado):
    import fases_v2
    if not re.fullmatch(r"V2-C49-[0-9]{8}T[0-9]{6}Z",ident) or d.name!=ident or d.resolve()!=d:
        raise ValueError("directorio_ajeno")
    if candado.is_symlink() or candado.read_text().split()[:2]!=[ident,"desde"]:
        raise ValueError("candado_ajeno")
    raw=(d/"presupuesto-plan.json").read_bytes()
    if sha!=hashlib.sha256(raw).hexdigest() or sha!=(d/"presupuesto-plan.sha256").read_text().strip():
        raise ValueError("plan_cambiado")
    p=json.loads(raw)
    fases_v2.contrato(p,fases_v2.PROGRAMA)
    l=json.loads((d/"lanzamiento.json").read_bytes())
    if (p.get("ejecucion")!=ident or p.get("autoriza_captura") is not True
            or l.get("ejecucion")!=ident or l.get("presupuesto_sha256")!=sha
            or l.get("contencion_v10") is not True or l.get("programa_sha256")!=fases_v2.PROGRAMA
            or l.get("tipo_ejecucion")!="captura_definitiva" or l.get("codigo_version")!=p["candidato"]
            or not all(k in l.get("planificado",{}) for k in ("archivador_desde_epoch","captura_hasta_epoch"))):
        raise ValueError("identidad_o_contrato")
    if any(os.path.lexists(d/n) for n in ("inicio-cierre-v10","fin-cierre-v10","cierre.jsonl",
                "cierre-rechazado.json","adjudicacion-cierre-v10","atencion-reclamada")):
        raise ValueError("cierre_previo")
    parada=json.loads((d/"parada-presupuesto.jsonl").read_bytes())
    if (not parada["motivo"].startswith("presupuesto:") or
        any(parada.get(k) is not True for k in ("generacion_confirmada","archivo_solicitado","archivo_finalizado"))):
        raise ValueError("parada_no_confirmada")
    with (d/"presupuesto.jsonl").open() as f:
        ultimo=None
        for linea in f:
            ultimo=json.loads(linea)
    if (not ultimo or ultimo.get("ok") is not False or not ultimo.get("razones")
            or parada["motivo"]!="presupuesto:"+",".join(ultimo["razones"])):
        raise ValueError("veto_no_acreditado")
    drenaje=[json.loads(x) for x in (d/"drenaje-presupuesto.jsonl").read_bytes().splitlines()]
    recibo=drenaje[-2]["recibo"]
    if (drenaje[-1].get("finalizado") is not True or drenaje[-1].get("estado")!="incompleta"
            or recibo.get("ejecucion")!=ident or recibo.get("confirmado") is not True
            or type(recibo.get("rc")) is not int):
        raise ValueError("drenaje_no_acreditado")
    return parada["motivo"]

def atender(d,ident,sha,candado,ejecutar=subprocess.run):
    """El vigía ya dejó de renovar. Una sola llamada, sin esperar al visor ni al auditor."""
    import guardia_cierre
    try:
        motivo=comprobar(d,ident,sha,candado)
        with (d/"atencion-reclamada").open("x") as f:
            print(ident,sha,file=f)
            f.flush()
            os.fsync(f.fileno())
        evento(d,"cierre_solicitado",motivo=motivo,sha256=sha)
        cmd=["bash",str(Path(__file__).resolve().with_name("cerrar_v2.sh")),ident,"--solo-aborto"]
        with (d/"atencion-salida.txt").open("xb") as out:
            rc=ejecutar(cmd,stdin=subprocess.DEVNULL,stdout=out,stderr=subprocess.STDOUT).returncode
        evento(d,"salida_cierre",rc=rc)
        rechazo=json.loads((d/"cierre-rechazado.json").read_bytes())
        if (rc!=4 or rechazo.get("global")!="no_aprobada"
                or rechazo.get("motivos")!=["fin_no_acreditado"]
                or candado.read_text().split()[0]!=ident or not guardia_cierre.referencias(d,ident)
                or (d/"referencia-fallida").exists()):
            raise ValueError("revisar_cierre_y_recibos")
        evento(d,"aborto_con_recibos",rc=rc,dictamen="no_aprobada")
        return True
    except Exception as exc:
        (d/"intervencion-aborto").touch(exist_ok=True)
        evento(d,"intervencion",error=type(exc).__name__,motivo=str(exc)[:120])
        return False
