"""Verifica esta entrega desde un clon. Sin red, sudo, procesos de campo ni lectura de originales."""
from pathlib import Path
import ast
from collections import Counter
import gzip
import hashlib
import json
import re
import sys

if not __debug__:
    raise SystemExit("No usar -O ni PYTHONOPTIMIZE")
base=Path(__file__).resolve().parent
repo=base.parents[3]
def sha(datos):
    return hashlib.sha256(datos).hexdigest()
def leer(n):
    return json.loads((base/(n+".json")).read_bytes())
def archivo(n):
    p=(repo/n).resolve()
    assert repo in p.parents
    return p.read_bytes()

def manifiesto():
    fichas={}
    for linea in (base/"SHA256SUMS").read_text("utf8").splitlines():
        h,n=linea.split("  ",1)
        assert n not in fichas and h==sha(archivo(n)),n
        fichas[n]=h
    for p in base.iterdir():
        if p.is_file() and p.name!="SHA256SUMS":
            assert p.relative_to(repo).as_posix() in fichas,p
    return fichas

def instalado(fichas):
    despliegue=leer("despliegue")
    assert set(despliegue)=={"bastion","sensor1","clientes","dc1","srvdmz"}
    for rol,v in despliegue.items():
        for n,m in v["dependencias"].items():
            assert fichas[n]==(m if isinstance(m,str) else m["sha256"])
        if rol in ("dc1","srvdmz"):
            assert v["sin_instalacion"]
            continue
        assert v["respaldo"]["rc"]==0 and v["importaciones"]
        assert v["candidato_inicial"]==v["respaldo"]["sha"]==leer("lecturas")["candidato"]
        assert len(v["destino"])==v["respaldo"]["archivos"]=={"bastion":10,"sensor1":9,"clientes":2}[rol]
        assert set(v["antes"])==set(v["destino"])
        for n,m in v["destino"].items():
            assert fichas[n]==m["sha256"],n
            if v["antes"][n]:
                assert all(v["antes"][n][k]==m[k] for k in ("uid","gid","modo")),n
        if rol=="bastion":
            aj=v["ajuste"]
            assert aj["ok"] and aj["dependencias_intactas"] and aj["commit"]==v["version_efectiva"]
            for n,z in aj["archivos"].items():
                assert z["destino"]==v["destino"][n] and z["antes"]["sha256"]!=fichas[n]
        else:
            assert v["version_efectiva"]==v["candidato_inicial"]
    e=leer("esquema")
    assert fichas[e["fuente"]]==e["sha256"]
    variables={}
    for node in ast.parse(archivo(e["fuente"])).body:
        if isinstance(node,ast.Assign) and isinstance(node.targets[0],ast.Name):
            ident=node.targets[0].id
            if ident in ("FEATURE_NAMES_NEW","FEATURE_NAMES_V1"):
                variables[ident]=ast.literal_eval(node.value)
    assert list(variables["FEATURE_NAMES_V1"]+variables["FEATURE_NAMES_NEW"])==e["orden"]
    assert len(e["orden"])==len(set(e["orden"]))==28
    prog=json.loads(archivo("programas/captura-49h.json"))
    assert prog["duracion_s"]==176400
    assert e["perfiles"]=={k:v["origen"] for k,v in prog["perfiles"].items()}
    campos=("jornada","id","inicio_s","fin_s","particion")
    assert e["intervalos"]==[{k:b[k] for k in campos} for b in prog["bloques"]]
    t=0
    for b in e["intervalos"]:
        assert b["inicio_s"]==t<b["fin_s"]
        t=b["fin_s"]
    assert t==176400 and len(e["intervalos"])==14
    print("Instalación cotejada 10 + 9 + 2 | 28 características | 14 intervalos")

def fondos(fichas):
    import copy
    import subprocess
    import contrato_campo as cc
    import regresion_incidentes
    datos=leer("lecturas")
    plan,calculo=cc.construir(datos)
    pruebas=cc.casos(plan)
    for n,v in (("contrato",plan),("presupuesto",calculo),("casos",pruebas)):
        assert cc.serial(v)==(base/(n+".json")).read_bytes(),n
    assert not plan["autoriza_captura"] and plan["estado_cuota"]=="pendiente"
    assert plan["programa_sha256"]==fichas["programas/captura-49h.json"]
    assert cc.f.contrato(plan,plan["programa_sha256"])==calculo
    # Solo el validador Python embebido. No se ejecuta el lanzador de shell.
    guardia=archivo("operacion/lanzar_v2.sh").split(b"<<'V10' || exit 4\n",1)[1].split(b"\nV10\n",1)[0]
    veto=subprocess.run([sys.executable,"-IB","-c",guardia.decode(),str(base/"contrato.json")],
                        capture_output=True)
    assert veto.returncode!=0 and b"plantilla no admitida" in veto.stderr,veto.stderr
    be=leer("contrato-bastion")
    se=leer("contrato-sensor1")
    assert be["sha256"]==se["sha256"]==sha(cc.serial(plan))
    assert be["sha_incorrecto_rechazado"] and se["sha_incorrecto_rechazado"]
    assert be["reserva_unica"] and be["ok"]
    assert be["reloj"]==[pruebas[str(t)] for t in (12599,12600,14400)]
    canal=be["canal_perdido"]
    assert not canal["generacion_confirmada"] and not canal["archivo_finalizado"]
    medidas=be["muestras_reales"]
    evaluacion=cc.pv.evaluar(plan,medidas,None,max(v["epoch"] for v in medidas.values()))
    assert evaluacion==be["seis_sin_admitir_cuota"] and evaluacion["ok"]
    assert set(medidas)==set(calculo) and len(calculo)==6
    for k,m in calculo.items():
        fila=next(x for x in plan["montajes"] if x["id"]==k)
        t=max(v["epoch"] for v in medidas.values())
        merma=copy.deepcopy(medidas)
        merma[k]["libre"]=m["reserva"]-1
        assert k+":espacio_insuficiente" in cc.pv.evaluar(plan,merma,None,t)["razones"]
        assert k+":reserva_en_riesgo" in cc.reloj.decision(1,merma,plan["montajes"])["motivos"]
        previo=copy.deepcopy(medidas)
        for x in previo.values():x["epoch"]-=1
        previo[k]["libre"]+=fila["max_consumo_bytes_s"]+1
        assert k+":crecimiento_excesivo" in cc.pv.evaluar(plan,medidas,previo,t)["razones"]
        assert be["fallos_medicion"][k]==sum((pruebas[k][c] for c in ("ausente","dispositivo","crecimiento")),[])
        assert m["saldo"]==m["libre"]-m["pico"]-m["reserva"]>=0
        assert datos["montajes"][k]["dispositivo"]==medidas[k]["dispositivo"]
        assert medidas[k]["libre"]>=m["pico"]+m["reserva"]
        print(k,"saldo con coste íntegro",m["saldo"])
    assert se["previo_intacto"] and se["rc_concurrente"]==se["cierre-analisis.lock"]==se["cierre-temporales.lock"]==75
    assert not se["ok"] and se["cuota"]=="cuota_fs_no_montada" and not datos["cuota"]["verificada"]
    assert all(regresion_incidentes.probar().values())
    print("6 montajes | 24 negativos + reserva y tasa por montaje | 3 tiempos | veto de plantilla y canal")

def ultimo_corte():
    import saldo
    import contrato_campo
    calculo=saldo.calcular()
    assert contrato_campo.serial(calculo)==(base/"saldo.json").read_bytes()
    assert all(f["espacio_suficiente"] for f in calculo.values())
    despliegue=leer("despliegue")
    u=leer("ultima")
    r=leer("rastros")
    assert set(u)==set(r)==set(despliegue)
    assert u["bastion"]["transferencia_rc"]==0
    for k,v in u.items():
        assert v["hashes_iguales"]==len(despliegue[k]["dependencias"])+len(despliegue[k].get("destino",{}))
        assert not v["procesos"] and not v["fd_propios"] and not v["captura_marcada"]
        assert r[k]["candidatos_propios"]==r[k]["fd_tecnicos"]==r[k]["denegados_con_marca"]==0
        if k=="bastion":continue
        assert v["previsto"]["limite_s"]==240 and v["previsto"]["commit"]==leer("lecturas")["candidato"]
        if k in ("clientes","sensor1"):
            assert v["previsto"]["esperado"]=="incompleta_-9"
            assert v["arnes"]=="9f9f1b57737369affaaeba5cad16e36dc988ccc797bd65f027e4c10fd3350eb7"
            assert r[k]["pids_ausentes"] and r[k]["sha256_parcial"]==leer(k)["parcial"]
        else:
            assert v["previsto"]["esperado"]=="inactiva_rc0"
            assert v["arnes"]=="b536e7ffb1a3000af9d73dcdf60c37adcd894e3452753ee2287374644a86ed2a"
            assert r[k]["pid_ausente"] and r[k]["cgroup_ausente"]
    print("Saldo posterior", {k:f["saldo"] for k,f in calculo.items()})
    print("Sin procesos ni FD técnicos visibles. Directorios FD restringidos",sum(x["denegados"] for x in r.values()))

def campo():
    s=leer("sensor1")
    c=leer("clientes")
    for m,b in ((s,s["muestras"][-1]["bytes"]),(c,c["bytes"])):
        assert m["original"]==sha(b"tecnico-v10"*512) and m["inventario"]==sha(b'{"previo":true}\n')
        assert 0<b<=1048576 and m["parcial"]==sha(bytes(b))
        assert any(f["fd"] for f in m["muestras"])
        assert all(i["s"]<j["s"] for i,j in zip(m["muestras"],m["muestras"][1:]))
    assert s["ok"] and s["rc_tutor"]==1 and s["estado"]=="incompleta"
    assert s["procesos_y_fd_propios"]==0 and s["s_total"]<240
    rec=s["recibo"]
    assert rec["confirmado"] and rec["rc"]==-9 and rec["motivo"]=="canal_vencido"
    f=rec["fases"]
    assert [x["fase"] for x in f]==["vigilando","term","kill","recolectado"]
    assert 150<=f[1]["s"]<153 and 180<=f[2]["s"]<184
    assert all(x["fd"]==0 and not x["vivo"] and x["bytes"]==s["muestras"][-1]["bytes"] for x in s["muestras"][-10:])
    assert c["observador_rc"]!=0 and c["man"] is None and all(c["ausencia"].values())
    assert c["estable_10_s"] and c["sin_uso_visible"]
    a,b,d=c["supervisor"]
    assert b["motivo"]=="sin_permiso_captura" and d["tipo"]=="terminacion_forzada"
    assert d["perfil"]==a["perfil"]=="P1" and a["pid"]==c["pid"]==c["pids"]["P1"]
    assert 90<=b["monotonic"]-a["monotonic"]<d["monotonic"]-a["monotonic"]<116
    for rol,signal in (("dc1",15),("srvdmz",2)):
        v=leer(rol)
        t,j=v["tecnica"],v["journal"]
        p=t["pid_inicial"]
        assert t["creada"] and not t["ok"] and t["incidencia"]=="PermissionError"
        assert t["unidad"]==j["unidad"] and t["inicio"]["InvocationID"]==j["instancia"]
        assert j["pid"]==p==int(t["inicio"]["MainPID"])>1
        assert str(signal)==t["inicio"]["KillSignal"]
        lineas=[m["mensaje"] for m in j["registro"]]
        assert lineas.index(f"READY {p} "+t["inicio"]["LimitFSIZE"])<lineas.index(f"SIGNAL {signal} {p}")
        assert all(x["rc"] is None for x in j["registro"])
        assert j["grupo_ausente"] and j["pid_ausente"] and j["estado"]["LoadState"]=="not-found"
    print("Sensor1 incompleta esperada | Clientes sin fin | DC1 y srv-dmz sin RC")

def custodia():
    lotes=leer("custodia")
    with gzip.open(base/"inventario-privado.jsonl.gz","rt",encoding="utf8") as f:
        filas=[json.loads(x) for x in f]
    assert len(filas)==9219 and len(lotes)==5
    for k,x in lotes.items():
        l=[r for r in filas if r[0]==k]
        assert x["estado"]=="comprobado" and int(x["modo"],8)==0o600
        assert [r[1] for r in l]==list(range(1,x["miembros"]+1))
        assert Counter(r[3] for r in l)==x["por_clase"]
        assert sum(r[4] for r in l)==x["bytes_miembros"]
        assert all(re.fullmatch("[0-9a-f]{64}",r[5]) for r in l)
    ret=leer("retiros")
    assert len({r["ruta"] for r in ret})==len(ret)==5
    assert all(x["lease_exclusivo"] and x["ausente"] and x["accion"]=="retirado" for x in ret)
    assert sum(x["bytes"] for x in ret)==210301380 and sum(x["bloques"] for x in ret)==210317312
    print("Inventario 9219 | 5 retiradas | archivos privados y releases sin descargar")

if __name__=="__main__":
    fichas=manifiesto()
    instalado(fichas)
    fondos(fichas)
    ultimo_corte()
    campo()
    custodia()
    print(len(fichas),"SHA-256 correctos | Dictamen reproducido: BLOQUEADO")
