"""Reproducción pública de recibos y presupuesto. No se invoca SSH ni systemctl."""
import hashlib
import json
from pathlib import Path
import sys
import tempfile

if not __debug__:raise SystemExit("Se requieren aserciones")
a=Path(__file__).resolve().parent
repo=a.parents[3]
prev=a.parent/"admision-v10-20261213"
sys.path.insert(0,str(prev))
import contrato_campo as cc
import ensayar_instalado as ensayo
import prueba_retencion

def j(n):
    return json.loads((a/(n+".json")).read_bytes())
def sha(b):return hashlib.sha256(b).hexdigest()
def huella(v):return sha((json.dumps(v,sort_keys=True)+"\n").encode())
def archivo(rel):
    p=(repo/rel).resolve()
    assert repo in p.parents
    return sha(p.read_bytes())

def cliente():
    x=j("clientes")
    t=x["tecnica"]
    fin=x["fin"]
    assert x["antes"]["sha256"]==sha((prev/"campo_procesos.py").read_bytes())
    assert x["antes"]["versiones"]==j("lecturas")["clientes"]["hashes"]
    assert x["rc_observador"]==t["rc_tutor"]==0 and t["ok"] and x["segundos"]<240
    assert t["pid_tutor"]==x["pids"]["supervisor"] and 105<=t["s_fin"]<116
    assert fin["estado"]=="incompleta" and fin["motivo"]=="sin_permiso_captura"
    assert fin["codigos"]=={"P1":-9} and fin["terminacion_forzada"]==["P1"]
    assert all(fin[k]==v for k,v in t["recibo"].items())
    e=x["supervisor"]
    assert [r["tipo"] for r in e]==["perfil_lanzado","interrupcion","terminacion_forzada","perfil_terminado","fin"]
    assert e[0]["pid"]==x["pids"]["P1"] and e[3]["codigo"]==-9 and e[4]["codigos"]==fin["codigos"]
    assert e[1]["motivo"]==fin["motivo"] and 90<=e[1]["monotonic"]-e[0]["monotonic"]
    assert 15<=e[2]["monotonic"]-e[1]["monotonic"]
    assert sha(b"".join((json.dumps(row,sort_keys=True)+"\n").encode() for row in e))==x["supervisor_sha256"]
    serie=(a/"segundos.jsonl").read_bytes()
    l=serie.splitlines(keepends=True)
    assert len(l)==108 and sha(serie)==x["serie_sha256"]
    assert x["prefijo"]==107 and sha(b"".join(l[:107]))==fin["ficheros"]["segundos.jsonl"]
    m=t["muestras"]
    assert [json.loads(line) for line in l]==m[:108] and len(m)==118
    assert sum(r["fd"] is None for r in m)==t["muestras_fd_ilegibles"]==1
    assert any(r["fd"] for r in m)
    assert all(not r["vivo"] and r["fd"]==0 and r["bytes"]==430080 for r in m[-11:])
    assert t["estabilidad_s"]==10 and m[-1]["s"]-m[-11]["s"]>=10
    assert t["inventario"]==fin["ficheros"]["inventario.jsonl"]==sha(b'{"previo":true}\n')
    assert t["original"]==sha(b"tecnico-v10"*512)
    q=x["posterior"]
    assert all(q["ausencia"]) and all(x["ausencia"].values()) and not x["sin_uso_visible"]
    assert q["rc_fuser"]==1 and not any(q[k] for k in ("stdout","stderr","fd_propios","procesos","ilegibles_con_marca"))
    assert 0<q["bytes"]==430080 and sha(bytes(q["bytes"]))==q["sha256"]==t["parcial"]
    print("Clientes: incompleta esperada, hijo -9, supervisor 0, 107/108 y 10 s de estabilidad")

def unidades():
    salida=[]
    for rol,signal,pref in (("dc1",15,"dns"),("srvdmz",2,"ext")):
        x=j(rol)
        assert x["rc_observador"]==0 and x["fin"]-x["antes"]["inicio"]<x["antes"]["limite_s"]==240
        t=x["tecnica"]
        r=t["recibo"]
        pid=t["pid_inicial"]
        inicio=r["inicio"]
        assert t["directo_rc"]!=0 and t["creada"] and t["ok"] and r["ok"]
        assert r["unidad"]==t["unidad"]==inicio["Id"]=="cf-v2-"+pref+"-tecnica-20261213-b1.service"
        assert r["pid"]==pid==int(inicio["MainPID"])==int(t["inicio"]["MainPID"])>1
        assert r["invocacion"]==inicio["InvocationID"]==t["inicio"]["InvocationID"]
        assert inicio["ControlGroup"]=="/system.slice/"+t["unidad"]
        assert r["senal"]==signal==int(inicio["KillSignal"]) and r["ref_rc"]>=0
        assert t["eventos"]==[f"READY {pid} "+inicio["LimitFSIZE"],f"SIGNAL {signal} {pid}"]
        assert r["grupo_vacio"] and r["pid_ausente"] and t["grupo_vacio"] and t["pid_ausente"]
        assert r["stop_rc"]==0 and r["fin"]==t["fin"]==dict(ActiveState="inactive",Result="success",
          LoadState="loaded",MainPID="0",ExecMainPID=str(pid),ExecMainCode="1",ExecMainStatus="0")
        assert r["antes"]<=r["retenida"]<=r["comprobado"]<=r["liberada"]<=x["fin"]
        ini={k:r[k] for k in ("unidad","invocacion","inicio","pid","senal","antes","auxiliar_sha256","ref_rc","retenida")}
        assert huella(ini)==r["inicio_sha256"]==t["copia_inicio"]
        assert huella({k:v for k,v in r.items() if k not in ("fin_sha256","liberada")})==t["copia_fin"]==r["fin_sha256"]
        assert x["antes"]["auxiliar"]==r["auxiliar_sha256"]==archivo("operacion/retener_unidad_v10.py")
        assert x["antes"]["hashes"]["recibo_unidad_v10.py"]==archivo("operacion/recibo_unidad_v10.py")
        assert x["antes"]["hashes"]["unidad_b1.py"]==sha((a/"unidad_b1.py").read_bytes())
        post=j("lecturas")[rol]
        assert post["pid_ausente"] and post["grupo_ausente"] and post["estado"]["ActiveState"]=="inactive"
        salida.append({k:v for k,v in t.items() if k in ("unidad","pid_inicial","fin")})
        print(rol,pid,r["invocacion"],"RC 0, grupo vacío, recibos íntegros")
    return salida

def contrato():
    anterior=json.loads((prev/"lecturas.json").read_bytes())
    u=j("lecturas")
    inst=j("despliegue")
    assert inst["bastion"]["ok"] and inst["bastion"]["dependencias_intactas"]
    assert u["bastion"]["transferencias"]==0
    for rol,v in u.items():
        assert not v["captura"] and not v["procesos_tecnicos"]
        for n,h in v["hashes"].items():assert archivo(n)==h,n
        if rol in ("dc1","srvdmz"):
            assert v["auxiliar"]==inst[rol]["sha256"]==archivo("operacion/retener_unidad_v10.py")
            assert inst[rol]["modo"]=="0o755" and inst[rol]["raiz_modo"]=="0o700"
            assert inst[rol]["revision"]==inst["bastion"]["commit"]
    for n,y in inst["bastion"]["archivos"].items():
        assert y["destino"]["sha256"]==archivo(n)
        assert all(y["destino"][k]==y["antes"][k] for k in ("modo","uid","gid"))
    m={k:x for v in u.values() for k,x in v["montajes"].items()}
    assert len(m)==6 and all(x["dispositivo"]==anterior["montajes"][k]["dispositivo"] for k,x in m.items())
    cuota=u["sensor1"]["cuota"]
    assert not any(cuota.values())
    p,c=cc.construir(dict(candidato=inst["bastion"]["commit"],montajes=m,cuota=cuota,
        bloques_transferencias=u["bastion"]["bloques_transferencias"],eve=anterior["eve"]))
    assert cc.serial(p)==(a/"plantilla.json").read_bytes() and cc.serial(c)==(a/"presupuesto.json").read_bytes()
    assert not p["autoriza_captura"] and p["estado_cuota"]=="pendiente"
    for k,v in c.items():
        assert v["saldo"]==v["libre"]-v["reserva"]-v["pico"]>=0
        print(k,v["saldo"])
    assert c["sensor1"]["partidas"]["imagen"]["bytes"]==4294971392
    assert p["programa_sha256"]==archivo("programas/captura-49h.json")

def main():
    lineas=(a/"SHA256SUMS").read_text().splitlines()
    for linea in lineas:
        h,n=linea.split("  ",1)
        assert archivo(n)==h,n
    print(len(lineas),"SHA-256 correctos")
    cliente()
    refs=unidades()
    contrato()
    print(prueba_retencion.prueba())
    medido=j("controles")
    assert medido["rc"]==0 and medido["fin"]-medido["antes"]<240
    with tempfile.TemporaryDirectory() as tmp:
        destino=Path(tmp)
        (destino/"unidades.json").write_bytes(json.dumps(refs).encode())
        (destino/"plantilla.json").write_bytes((a/"plantilla.json").read_bytes())
        for n,h in medido["h"].items():
            assert sha(((a if n.endswith(".py") else destino)/n).read_bytes())==h
        obtenido=ensayo.probar(repo/"operacion",destino)
        assert obtenido==medido["resultado"]
        assert (destino/"presupuesto-plan.json").read_bytes()==(a/"presupuesto-plan.json").read_bytes()
    print("Contrato técnico de cinco consumidores",obtenido["sha256"])
    print("BLOQUEADO: falta la cuota física de Sensor1 y vincular su pago al contrato.")
if __name__=="__main__":main()
