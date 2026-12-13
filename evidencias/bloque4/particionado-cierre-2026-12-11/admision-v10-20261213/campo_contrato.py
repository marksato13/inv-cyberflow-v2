"""Prueba local de contratos instalados. No lanza ningún flujo de investigación."""
from pathlib import Path
import os, sys, json, time, copy, hashlib, subprocess
from types import SimpleNamespace
from unittest.mock import patch

def probar(rol,carpeta,operacion):
    sys.path.insert(0,str(operacion))
    import fases_v2 as f
    import plan_cierre as pc
    import guardia_cierre as gc
    inicio=time.monotonic()
    p=carpeta/'contrato.json'
    b=p.read_bytes()
    h=hashlib.sha256(b).hexdigest()
    plan=json.loads(b)
    assert h==(carpeta/'huella').read_text()
    c=pc.contrato(plan)
    r=dict(rol=rol,sha256=h,monotono_inicio=inicio,ok=False)
    assert len(f.contrato(plan,f.PROGRAMA))==6
    cmd=[sys.executable,"-B",str(operacion/"plan_cierre.py"),str(p),"--sha256"]
    assert subprocess.run([*cmd,"0"*64],capture_output=True).returncode!=0
    r["sha_incorrecto_rechazado"]=True
    assert subprocess.run([*cmd,h],capture_output=True).returncode==0
    assert subprocess.run([sys.executable,"-B",str(operacion/"fases_v2.py"),str(p),f.PROGRAMA],capture_output=True).returncode==0
    if rol=="sensor1":
        import fcntl
        import cotejo_acotado as ct
        for lock in ("cierre-analisis.lock","cierre-temporales.lock"):
            with (operacion/lock).open("rb") as fd:
                fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB)
                test=subprocess.run(["flock","-n","-E","75",str(operacion/lock),"true"],capture_output=True)
                assert test.returncode==75
                r[lock]=75
        aux=carpeta/"temporal-tecnico"
        aux.mkdir()
        parcial=aux/"prueba.parcial"
        parcial.write_bytes(b"no modificar")
        with ct.LOCK.open("rb") as fd:
            fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB)
            r["rc_concurrente"]=ct.ejecutar(aux,c["cuota_bytes"],c["reserva_bytes"],carpeta/"log.jsonl",["false"],True,Path("/"))
        assert r["rc_concurrente"]==75 and parcial.read_bytes()==b"no modificar"
        r["previo_intacto"]=True
        try:
            pc.comprobar(c)
        except ValueError as err:
            r["cuota"]=str(err)
        else:
            r["cuota"]="verificada"
        r["ok"]=r["cuota"]=="verificada"
    else:
        import vigilar_referencias as vr
        import vigia_v2 as vg
        import vigilar_cierre_v10 as vc
        import presupuesto_vivo as pv
        plan=pv.validar(plan)
        a=SimpleNamespace(presupuesto_plan=str(p),presupuesto_sha256=h,contencion_v10=True,salida=carpeta/"ref.jsonl",
              registro=carpeta/"vigia.jsonl",estado_remoto="/tecnico/estado.json",ejecucion="V2-TECNICA",
              v2ctl_remoto="/tecnico/v2ctl.py",cada=10)
        v=vr.Vigilante(a,ejecutor=lambda *_:(_ for _ in ()).throw(AssertionError()))
        assert all(v.contrato[m["id"]]["reserva"]==m["reserva_minima"] for m in plan["montajes"])
        r["reserva_unica"]=True
        ordenes=[]
        def transporte(cmd):
            ordenes.append(cmd[1])
            raise RuntimeError("canal_perdido_inyectado")
        vigia=vg.Vigia(a,ejecutor=transporte,dormir=lambda *_:None)
        sim={m["id"]:dict(libre=m["libre_inicial"]-m["imagen_pagada"],dispositivo=m["dispositivo"],epoch=time.time(),
            consumos={x["id"]:0 for x in m["partidas"]}) for m in plan["montajes"]}
        with patch.object(pv,"medir",return_value=sim):
            assert vigia.presupuesto()
        assert not vigia.presupuesto() and vigia.detenido
        r["canal_perdido"]=json.loads((carpeta/"parada-presupuesto.jsonl").read_text().splitlines()[-1])
        assert r["canal_perdido"]["generacion_confirmada"] is False
        assert r["canal_perdido"]["archivo_finalizado"] is False
        r["fallos_medicion"]={}
        for m in plan['montajes']:
            k=m['id']
            errores=[]
            for prueba in range(3):
                x=copy.deepcopy(sim)
                if prueba==0:del x[k]
                if prueba==1:x[k]['dispositivo']+=17
                if prueba==2:x[k]['libre']-=m['fondo_no_atribuido']+1
                fallo=pv.evaluar(plan,x,None,time.time())
                assert not fallo['ok']
                errores+=fallo['razones']
            r['fallos_medicion'][k]=errores
        r["reloj"]=[vc.decision(t,sim,plan['montajes']) for t in (12599,12600,14400)]
        assert r["reloj"][1]["alerta"] and r["reloj"][-1]["detener"]
        # Integrar todos los lectores de montaje, sin simular que la imagen ya existe.
        vista={"montajes":plan["montajes"]}
        muestras=pv.medir(vista,vg.ejecutar)
        r["muestras_reales"]=muestras
        r["seis_sin_admitir_cuota"]=pv.evaluar(plan,muestras,None,time.time())
        r["ok"]=r["seis_sin_admitir_cuota"]["ok"]
    r["duracion_s"]=time.monotonic()-inicio
    assert r["duracion_s"]<240
    return r

if __name__=="__main__":
    d=Path(__file__).resolve().parent
    x=probar(sys.argv[1],d,Path.home()/"cyberflow-v2/codigo/operacion")
    with (d/'resultados.json').open("x") as out:json.dump(x,out)
    print(json.dumps(x))
