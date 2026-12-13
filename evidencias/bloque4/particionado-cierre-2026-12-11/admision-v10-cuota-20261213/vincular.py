"""Vinculación técnica del pago. Sin ejecutar el flujo experimental."""
import hashlib,json,os,sys,subprocess
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

ID="V2-TECNICA-CUOTA-20261213T143900Z"
def sha(b):return hashlib.sha256(b).hexdigest()

def preparar(codigo,d):
    script=(codigo/"lanzar_v2.sh").read_bytes()
    assert script.count(b'--presupuesto-sha256 "$PRESUPUESTO_SHA"')==2
    assert b'REF_LIMITES[@]' in script and b'PRESUPUESTO_ARG[@]' in script
    src=d/"contrato.json"
    p=d/"presupuesto-plan.json"
    assert not p.exists()
    # No se procesa el resto del lanzador. La autorización se mantiene ausente.
    veto=script.split(b"<<'V10' || exit 4\n",1)[1].split(b"\nV10\n",1)[0]
    v=subprocess.run([sys.executable,"-IB","-c",veto.decode(),str(src)],capture_output=True)
    assert v.returncode!=0 and b"plantilla no admitida" in v.stderr
    trozo=script.split(b"<<'PRESUPUESTO'\n",1)[1].split(b"\nPRESUPUESTO\n",1)[0]
    subprocess.run([sys.executable,"-IB","-c",trozo.decode(),str(src),str(p),ID],check=True)
    b=p.read_bytes()
    h=sha(b)
    x=json.loads(b)
    esperado=json.loads(src.read_bytes().decode().replace("{ID}",ID))
    esperado["fuente_sha256"]=sha(src.read_bytes())
    assert esperado==x and x["estado_cuota"]=="comprobada" and x["autoriza_captura"] is False
    assert x["pago_verificado"]["verificada"] and b"{ID}" not in b
    with (d/"presupuesto-plan.sha256").open("x") as salida:print(h,file=salida)
    return p,x,h

def probar(codigo,d):
    sys.path.insert(0,str(codigo))
    import fases_v2 as f
    import vigia_v2 as vg
    import vigilar_referencias as vr
    import plan_cierre as pc
    import presupuesto_vivo as pv
    import vigilar_cierre_v10 as vc
    if sys.platform=="win32":
        from pathlib import PurePosixPath
        pv.Path=pc.Path=PurePosixPath
    p,plan,h=preparar(codigo,d)
    observado=json.loads((d/"lecturas.json").read_bytes())
    assert sha((d/"lecturas.json").read_bytes())==plan["corte_lecturas_sha256"]
    valores={k:x for r in observado.values() for k,x in r["montajes"].items()}
    t=max(m["epoca"] for m in valores.values())
    fondos=f.contrato(plan,f.PROGRAMA)
    c=pc.contrato(plan)
    assert c["reserva_bytes"]==plan["pago_verificado"]["reserva"]
    assert pc.contrato(json.loads(p.read_bytes()))==c
    sal=dict(identificador=ID,autoriza_captura=False,fuente_sha256=plan["fuente_sha256"],
             consumidores={"lanzador":h,"plan_cierre":h},veto_sin_autorizacion=True)
    def sin_red(*a):raise RuntimeError("sin_adquisicion")
    a=SimpleNamespace(presupuesto_plan=str(p),presupuesto_sha256=h,contencion_v10=True,
        salida=d/"referencias.jsonl",registro=d/"vigia.jsonl",estado_remoto="/tecnico/estado.json",
        ejecucion=ID,v2ctl_remoto="/tecnico/v2ctl.py",cada=10)
    vr0=vr.Vigilante(a,ejecutor=sin_red,reloj=lambda:t)
    assert vr0.contrato==fondos
    sal["consumidores"]["referencias"]=json.loads(a.salida.read_bytes())["sha256"]
    # Fotografía en reposo. Cero crédito por artefactos de una captura futura.
    fotos={m["id"]:dict(libre=valores[m["id"]]["libre"],epoch=valores[m["id"]]["epoca"],
        dispositivo=valores[m["id"]]["dispositivo"],consumos={p["id"]:0 for p in m["partidas"]}) for m in plan["montajes"]}
    vigia=vg.Vigia(a,ejecutor=sin_red,reloj=lambda:t,dormir=lambda _:None)
    with patch.object(pv,"medir",return_value=fotos) as lector:
        assert vigia.presupuesto() and not vigia.detenido and lector.call_args.args[0]==plan
    sal["consumidores"]["vigia"]=h
    sal["presupuesto_vigia"]=json.loads((d/"presupuesto.jsonl").read_bytes())
    assert sal["presupuesto_vigia"]["ok"]
    # El monitor recibe las mismas seis lecturas. Solo una vuelta con reloj fijo.
    (d/"inicio-cierre-v10").write_text("1000")
    reloj=SimpleNamespace(time=lambda:1001,monotonic=lambda:2000,sleep=lambda _:(d/"fin-cierre-v10").touch())
    it=iter([fotos[m["id"]] for m in plan["montajes"]])
    with patch.object(vg,"ejecutar",side_effect=lambda *_:json.dumps(next(it))),patch.object(vc,"time",reloj):
        assert vc.main(d,os.getppid())==0
    mon=json.loads((d/"seguimiento-cierre.jsonl").read_bytes())
    assert mon["lecturas"]==fotos and not mon["detener"] and not mon["alerta"] and (d/"control-cierre-ok").exists()
    sal["consumidores"]["monitor"]=mon["sha256"]
    assert set(sal["consumidores"].values())=={h}
    sal["reservas"]={k:x["reserva"] for k,x in fondos.items()}
    assert all(sal["reservas"][k]==x["reserva"] for k,x in sal["presupuesto_vigia"]["montajes"].items())
    return sal

if __name__=="__main__":
    if not __debug__:raise SystemExit(2)
    print(json.dumps(probar(Path(sys.argv[1]).resolve(),Path(sys.argv[2]).resolve()),sort_keys=True))
