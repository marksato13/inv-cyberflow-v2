"""Verificación pública sin red. Coteja hechos registrados y recalcula el dictamen de preparación."""
from pathlib import Path
import sys,tempfile,os,json,copy
from conciliar import a,repo,b1,prev,sha,leer,cc,construir,pago
from vincular import probar

def manifiesto():
    fichas={}
    for linea in (a/"SHA256SUMS").read_text("utf8").splitlines():
        h,n=linea.split("  ",1)
        p=(repo/n).resolve()
        assert repo in p.parents and n not in fichas and sha(p.read_bytes())==h,n
        fichas[n]=h
    for p in a.iterdir():
        if p.is_file() and p.name!="SHA256SUMS":assert p.relative_to(repo).as_posix() in fichas
    return len(fichas)

def limites(u):
    # Alteraciones únicamente en memoria. La evidencia original permanece intacta.
    k=u["sensor1"]
    q=k["cuota"]
    recibo=leer("recibos")
    for caso in ("importe","loop","offset","permiso","inodo","util","recibo","duplicado"):
        v=copy.deepcopy(q)
        x=copy.deepcopy(recibo)
        if caso=="importe":v["imagen"]["sectores"]-=1
        if caso=="loop":v["fuente"]+="-otro"
        if caso=="offset":v["offset"]=512
        if caso=="permiso":v["montaje"]["modo"]="0o755"
        if caso=="inodo":v["imagen"]["inodo"]+=1
        if caso=="util":v["util"]=3376974739
        if caso=="recibo":x["copia"]["recibos"]["pago.txt"]+=" "
        if caso=="duplicado":v["imagen"]["enlaces"]=2
        try:pago(x,v,k["montajes"]["sensor1"])
        except AssertionError:pass
        else:raise AssertionError("se admitió "+caso)
    p=leer("contrato")
    s=next(m for m in p["montajes"] if m["id"]=="sensor1")
    s["temporales"]+=s["imagen_pagada"]
    s["fondo_no_atribuido"]=s["temporales"]
    try:cc.f.contrato(p,cc.f.PROGRAMA)
    except ValueError as e:assert str(e)=="sensor1:partidas_distintas"
    else:raise AssertionError("doble cargo aceptado")

def previos():
    cli=leer("clientes",b1)
    assert cli["tecnica"]["ok"] and cli["fin"]["estado"]=="incompleta"
    assert cli["fin"]["codigos"]=={"P1":-9} and cli["tecnica"]["rc_tutor"]==0
    assert not cli["posterior"]["procesos"] and not cli["posterior"]["fd_propios"]
    for k in ("dc1","srvdmz"):
        x=leer(k,b1)["tecnica"]
        r=x["recibo"]
        assert x["ok"] and r["ok"] and r["pid_ausente"] and r["grupo_vacio"]
        assert r["fin"]["ExecMainStatus"]=="0" and r["fin"]["ExecMainPID"]==str(x["pid_inicial"])
        assert x["copia_fin"]==r["fin_sha256"]
    control=leer("controles",b1)["resultado"]
    assert control["monitor"]["aviso"]["alerta"]
    assert all(control["monitor"][k]["rc"]==4 for k in ("ausente","reserva","plazo"))
    assert len(control["crecimiento"])==6 and all(len(v)==5 for v in control["crecimiento"].values())
    e=leer("esquema",prev)
    assert sha((repo/e["fuente"]).read_bytes())==e["sha256"]
    assert len(e["orden"])==28 and len(e["perfiles"])==6 and len(e["intervalos"])==14
    assert e["intervalos"][0]["inicio_s"]==0 and e["intervalos"][-1]["fin_s"]==176400

def saldos_finales():
    corte=leer("monitor")
    m=corte["monitor"]
    neto=leer("presupuesto")
    plan=leer("contrato")
    assert corte["rc"]==corte["candado_rc"]==0 and corte["pulso"] and not corte["suspender"]
    assert not m["alerta"] and not m["detener"] and not m["motivos"] and m["segundos"]<60
    assert corte["antes"]<=m["epoch"]<=corte["fin"] and corte["fin"]-corte["antes"]<60
    assert set(neto)==set(m["lecturas"])
    # Recalcular exclusivamente la decisión temporal y de reserva, sin abrir conexiones.
    x=cc.reloj.decision(m["segundos"],m["lecturas"],plan["montajes"])
    assert all(m[k]==v for k,v in x.items())
    saldos={}
    for fila in plan["montajes"]:
        k=fila["id"]
        libre=m["lecturas"][k]["libre"]
        r=neto[k]
        assert m["lecturas"][k]["dispositivo"]==fila["dispositivo"]
        assert max(0,r["libre_base"]-r["pagado"]-libre)<=r["fondo"]
        saldo=libre-r["pendiente"]-r["reserva"]
        assert saldo>=0
        saldos[k]=saldo
    return saldos

def main():
    print(manifiesto(),"SHA-256 correctos")
    previos()
    u=leer("lecturas")
    for k,v in construir().items():
        assert cc.serial(v)==(a/(k+".json")).read_bytes(),k
    limites(u)
    print("Pago, imagen, permisos y loop coherentes. Nueve alteraciones rechazadas.")
    s=leer("sensor1")
    b=leer("bastion")
    assert b["rc"]==s["rc"]==s["fases_rc"]==0 and b["id"]==s["id"]
    assert s["instalado"]==u["sensor1"]["sha256"]["operacion/plan_cierre.py"]
    for n,h in b["h"].items():assert sha((a/n).read_bytes())==h
    with tempfile.TemporaryDirectory() as ruta:
        temp=Path(ruta)
        for n in ("contrato.json","lecturas.json"):
            (temp/n).write_bytes((a/n).read_bytes())
        resultado=probar(repo/"operacion",temp)
        assert resultado==b["resultado"]
        raw=(temp/"presupuesto-plan.json").read_bytes()
        assert raw==(a/"presupuesto-plan.json").read_bytes()
        assert sha(raw)==s["sha256"]==b["huella"]==leer("monitor")["monitor"]["sha256"]
        assert s["resultado"]==json.loads(raw)["cierre"]
        assert not resultado["autoriza_captura"] and resultado["veto_sin_autorizacion"]
        assert len(resultado["consumidores"])==5 and set(resultado["consumidores"].values())=={sha(raw)}
        print("Huella técnica común",sha(raw))
    print("Saldos finales",json.dumps(saldos_finales(),sort_keys=True))
    print("PREPARADO PARA SOLICITAR AUTORIZACIÓN DE LAS 49 H | autoriza_captura=false")

if __name__=="__main__":main()
