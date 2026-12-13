"""Control instalado o clon. Solo lectores con dobles, sin red ni lanzamiento."""
from pathlib import Path
import json,hashlib,os,subprocess,sys,copy
from types import SimpleNamespace
from unittest.mock import patch

def sha(b):return hashlib.sha256(b).hexdigest()

def probar(codigo,d):
    sys.path.insert(0,str(codigo))
    import fases_v2 as f
    import presupuesto_vivo as pv
    import vigia_v2 as vg
    import vigilar_referencias as vr
    import vigilar_cierre_v10 as vc
    import plan_cierre as pc
    import guardia_cierre as gc
    if sys.platform=="win32":
        from pathlib import PurePosixPath
        pv.Path=pc.Path=PurePosixPath
    def falla(*a,**k):raise RuntimeError("canal_simulado")
    src=d/"plantilla.json"
    lanzador=(codigo/"lanzar_v2.sh").read_bytes()
    assert lanzador.count(b'--presupuesto-sha256 "$PRESUPUESTO_SHA"')==2
    assert b'REF_LIMITES[@]' in lanzador and b'PRESUPUESTO_ARG[@]' in lanzador
    gate=lanzador.split(b"<<'V10' || exit 4\n",1)[1].split(b"\nV10\n",1)[0]
    veto=subprocess.run([sys.executable,"-IB","-c",gate.decode(),str(src)],capture_output=True)
    assert veto.returncode and b"plantilla no admitida" in veto.stderr
    # Solo la sustitución de ID contenida en el lanzador. No se invoca el shell.
    preparar=lanzador.split(b"<<'PRESUPUESTO'\n",1)[1].split(b"\nPRESUPUESTO\n",1)[0]
    ident="V2-TECNICA-20261213T000000Z"
    p=d/"presupuesto-plan.json"
    assert not p.exists()
    subprocess.run([sys.executable,"-IB","-c",preparar.decode(),str(src),str(p),ident],check=True)
    b=p.read_bytes()
    h=sha(b)
    plan=json.loads(b)
    assert plan["fuente_sha256"]==sha(src.read_bytes()) and not plan["autoriza_captura"]
    assert b"{ID}" not in b
    salida=dict(plantilla=plan["fuente_sha256"],sha256=h,identificador_tecnico=ident,
        veto_lanzador=True,crecimiento={},monitor={},consumidores={"lanzador":h},rechazo_sha={})
    fondos=f.contrato(plan,f.PROGRAMA)
    cli=[sys.executable,"-IB",str(codigo/"plan_cierre.py"),str(p),"--sha256"]
    if sys.platform=="win32":
        # La CLI usa Path para abrir el archivo local y para comprobar rutas Linux.
        # Mantener Path nativo para argparse y simular solo la semántica del contrato.
        cli=[sys.executable,"-IB","-c",
             "import sys,pathlib;sys.path.insert(0,sys.argv.pop(1));import plan_cierre as pc;"
             "original=pc.contrato;pc.contrato=lambda p:(setattr(pc,'Path',pathlib.PurePosixPath),original(p))[1];pc.main()",
             str(codigo),str(p),"--sha256"]
    assert subprocess.run(cli+[h],capture_output=True).returncode==0
    mal="0"*64
    assert subprocess.run(cli+[mal],capture_output=True).returncode!=0
    salida["rechazo_sha"]["plan_cierre"]=True
    salida["consumidores"]["plan_cierre"]=h
    a=SimpleNamespace(presupuesto_plan=str(p),presupuesto_sha256=h,contencion_v10=True,
        salida=d/"referencias.jsonl",registro=d/"vigia.jsonl",estado_remoto="/tecnico/estado.json",
        ejecucion=ident,v2ctl_remoto="/tecnico/v2ctl.py",cada=10)
    refs=vr.Vigilante(a,ejecutor=falla,reloj=lambda:100)
    assert refs.contrato==fondos
    salida["consumidores"]["referencias"]=json.loads(a.salida.read_bytes())["sha256"]
    filas=plan["montajes"]
    simuladas={m["id"]:dict(libre=m["libre_inicial"]-m["imagen_pagada"],epoch=100,
         dispositivo=m["dispositivo"],consumos={q["id"]:0 for q in m["partidas"]}) for m in filas}
    vigia=vg.Vigia(a,ejecutor=falla,reloj=lambda:100,dormir=lambda _:None)
    with patch.object(pv,"medir",return_value=simuladas) as medir:
        assert vigia.presupuesto() and medir.call_args.args[0]==plan
        salida["consumidores"]["vigia"]=h
    for m in filas:
        k=m["id"]
        out={}
        for caso,razon in (("tasa","crecimiento_excesivo"),("ausente","medicion_ausente"),
            ("equipo","montaje_cambio"),("fondo","crecimiento_no_atribuido"),("reserva","espacio_insuficiente")):
            actual=copy.deepcopy(simuladas)
            ant=copy.deepcopy(simuladas)
            for x in ant.values():x["epoch"]-=1
            if caso=="tasa":ant[k]["libre"]+=m["max_consumo_bytes_s"]+1
            if caso=="ausente":del actual[k]
            if caso=="equipo":actual[k]["dispositivo"]+=1
            if caso=="fondo":actual[k]["libre"]-=m["fondo_no_atribuido"]+1
            if caso=="reserva":actual[k]["libre"]=m["reserva_minima"]-1
            x=pv.evaluar(plan,actual,ant,100)
            assert not x["ok"] and k+":"+razon in x["razones"]
            out[caso]=x["razones"]
        salida["crecimiento"][k]=out
    a.presupuesto_sha256=mal
    try:vr.Vigilante(a,ejecutor=falla)
    except ValueError:salida["rechazo_sha"]["referencias"]=True
    else:raise AssertionError("referencia admite huella ajena")
    for motivo,bad in (("ajena",mal),("ausente",None)):
        a.presupuesto_sha256=bad
        v=vg.Vigia(a,ejecutor=falla,reloj=lambda:100,dormir=lambda _:None)
        with patch.object(pv,"medir",side_effect=AssertionError) as leer:
            assert not v.presupuesto() and v.detenido and not leer.called
        salida["rechazo_sha"]["vigia_"+motivo]=True
    for modo,tiempo in (("normal",12599),("aviso",12600),("plazo",14400),
                        ("ausente",24),("reserva",24),("huella",24)):
        rd=d/modo
        rd.mkdir()
        (rd/p.name).write_bytes(b)
        (rd/"presupuesto-plan.sha256").write_text(mal if modo=="huella" else h)
        (rd/"inicio-cierre-v10").write_text(str(20000-tiempo))
        def lecturas():
            for m in filas:
                if modo=="ausente" and m["id"]=="srvdmz":raise OSError("medicion_faltante")
                x=simuladas[m["id"]].copy()
                if modo=="reserva" and m["id"]=="bastion-raiz":
                    x["libre"]=m["reserva_minima"]+60*m["max_consumo_bytes_s"]-1
                yield json.dumps(x)
            raise RuntimeError("lectura_extra")
        it=lecturas()
        reloj=SimpleNamespace(time=lambda:20000,monotonic=lambda:30000,
                      sleep=lambda _: (rd/"fin-cierre-v10").touch())
        with patch.object(vg,"ejecutar",side_effect=lambda *_:next(it)),patch.object(vc,"time",reloj):
            try:rc=vc.main(rd,os.getppid())
            except ValueError as e:
                assert modo=="huella" and str(e)=="plan_cambiado"
                salida["rechazo_sha"]["monitor"]=True
                continue
        linea=json.loads((rd/"seguimiento-cierre.jsonl").read_text())
        assert linea["sha256"]==h and modo!="huella"
        salida["consumidores"]["monitor"]=linea["sha256"]
        assert (rd/"intervencion-cierre").exists()==(tiempo>=12600)
        detener=modo not in ("normal","aviso")
        assert rc==(4 if detener else 0) and (rd/"suspender-cierre").exists()==detener
        assert (rd/"control-cierre-ok").exists()!=detener
        salida["monitor"][modo]={k:linea[k] for k in ("motivos","alerta","detener","segundos")}
        salida["monitor"][modo]["rc"]=rc
    unidades=json.loads((d/"unidades.json").read_bytes())
    for u in unidades:
        raiz=d/u["unidad"].removesuffix(".service")
        raiz.with_suffix(".pid-inicial").write_text(str(u["pid_inicial"]))
        raiz.with_suffix(".fin").write_text("".join(k+"="+v+"\n" for k,v in u["fin"].items()))
    assert gc.referencias(d,"tecnica-20261213-b1")
    raiz.with_suffix(".fin").write_text("LoadState=not-found\n")
    assert not gc.referencias(d,"tecnica-20261213-b1")
    salida["guardia_recibos"]=True
    assert set(salida["consumidores"].values())=={h}
    return salida

if __name__=="__main__":
    if not __debug__:raise SystemExit(2)
    print(json.dumps(probar(Path(sys.argv[1]).resolve(),Path(sys.argv[2]).resolve()),sort_keys=True))
