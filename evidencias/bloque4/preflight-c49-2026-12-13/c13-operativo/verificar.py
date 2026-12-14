"""Reproducción local de la admisión C13 sin ejecutar sondas, SSH ni el lanzador."""
import hashlib
import json
from pathlib import Path
import sys

D = Path(__file__).resolve().parent
R = D.parents[3]
sys.path.insert(0, str(R/"operacion"))
import c13_operativo as op
import fases_v2
from fuente_sombra_c13 import resumir

ANTERIOR = "462b0716107c8a3f90617ee981041bc724595029"
ACTUAL = "43ace5939442797e3ee2b66cac7cc9c80ff59553"


def exigir(condicion, texto):
    if not condicion:
        raise SystemExit("Discrepancia en "+texto)


def leer(nombre):
    return op.cargar((D/(nombre+".json")).read_bytes())


def sha(b):
    return hashlib.sha256(b).hexdigest()


def materializar(compromiso, ident):
    ruta = R/"evidencias/bloque4/particionado-cierre-2026-12-11/admision-v10-cuota-20261213/contrato.json"
    exigir(sha(ruta.read_bytes())=="0d3fc3eb3e91f85d5e9a1a23e8084407d48fcc8e5c2d6bd26b729fd9ee036123", "plantilla")
    p = dict(op.cargar(ruta.read_bytes()), candidato=compromiso, ejecucion="{ID}", c13=fases_v2.POLITICA_C13)
    raw = (json.dumps(p,sort_keys=True,indent=2,ensure_ascii=False)+"\n").encode()
    q = json.loads(raw.decode().replace("{ID}", ident))
    q["fuente_sha256"] = sha(raw)
    fases_v2.contrato(q,sha((R/"programas/captura-49h.json").read_bytes()))
    exigir(q["autoriza_captura"] is False, "veto técnico")
    return sha(json.dumps(q,sort_keys=True).encode())


def main():
    hashes={}
    for l in (D/"SHA256SUMS").read_text().splitlines():
        h,n=l.split("  ",1)
        p=(R/n).resolve()
        exigir(R in p.parents and n not in hashes and sha(p.read_bytes())==h,n)
        hashes[n]=h
    linux=leer("linux")
    exigir(linux["rc"]==0 and "Ran 111 tests" in linux["pruebas"] and linux["pruebas"].strip().endswith("OK"),"Linux")
    exigir(all(hashes[n]==v for n,v in linux["huellas"].items()),"fuentes Linux")
    registros=leer("instalacion")
    ultimo={}
    for par in registros["etapas"]:
        a,b=par["preparacion"],par["instalacion"]
        rol=b["rol"]
        exigir(a["candidatos"]==b["instalados"] and a["ok"] and b["ok"] and b["rc_instalado"]==0,rol)
        for n,m in a["antes"].items():
            if m:
                exigir(m==a["respaldos"][n] and dict(m,sha256=a["candidatos"][n]["sha256"])==a["candidatos"][n],n)
            if rol in ultimo:
                exigir(m["sha256"]==ultimo[rol][n],"respaldo intermedio")
        exigir(all(v["sha256"]==b["todos"][n] for n,v in b["instalados"].items()),"inventario")
        ultimo[rol]=b["todos"]
    for r in registros["pruebas"]:
        inv=ultimo[r["rol"]]
        exigir(r["version"]==ACTUAL and inv["VERSION-C13"]==sha((ACTUAL+"\n").encode()),"versión instalada")
        exigir(r["huellas"]==len(inv) and all(inv[n]==hashes[n] for n in inv.keys() & hashes.keys()),"código")
        exigir(r["tecnica"]==dict(leidas=2,invalidas=0,futura=1),"comparación concurrente")
    a=leer("fallo")
    b=leer("control")
    v=leer("previas")
    exigir(v["parada"]==dict(parado="si",fallos=0,no_verificados=0) and len(v["controles"])==11,"parada")
    exigir(v["aviso"] and v["consola"] and v["volumen"] and not v["candado"],"precondiciones")
    exigir(all(rc==0 for vals in v["permisos"].values() for rc in vals.values()),"permisos")
    for x in (a,b,v):
        m=x["evaluacion"]["montajes"]
        exigir(x["evaluacion"]["ok"] and set(m)==set(fases_v2.PISOS) and
               all(t["libre"]>=t["umbral"] and t["fondo"]>=t["no_atribuido"] for t in m.values()),"presupuesto")
    exigir(a["sha"]==materializar(ANTERIOR,a["id"]) and b["sha"]==materializar(ACTUAL,b["id"]),"contratos")
    exigir(a["rc"]==1 and a["filas"][-1]==dict(preflight="fallo",fallos=1),"veto inicial")
    d=op.validar(a["serie"],a["id"],a["sha"],"inicial")
    exigir(d["estado"]=="insuficiente" and d["faltas"]==["0/traza/formato"],"formato")
    q=a["causa"]
    tr=a["serie"][0]["datos"]["srvdmz"]["traza"]
    exigir(all(q[k]==tr["valor"][k] for k in ("sha256","bytes","lineas")) and
           tr["valor"]["invalidas"]==1 and q["cuentas"]=={"posterior_al_inicio":1},"prefijo privado")
    y=q["extremo"][0]
    exigir(y["indice"]==q["lineas"] and y["anterior"]<tr["inicio"]<y["t"]<=tr["fin"],"bracket")
    def linea(t):
        return (json.dumps(dict(t=t,evento="tecnico"))+"\n").encode()
    raw=[linea(y["anterior"]),linea(y["t"])]
    viejo=resumir(raw,None,1,tr["inicio"])
    actual=resumir(raw,None,1,lambda:tr["fin"])
    exigir(viejo["invalidas"]==1 and actual["invalidas"]==0 and actual["sha256"]==viejo["sha256"],"regresión")
    exigir(a["desde"]==b["desde"] and a["hasta"]==b["hasta"] and a["hasta"]-a["desde"]==183870,"intervalo")
    regla=a["v1"]["regla"]
    exigir(all(a["respaldo_verificado"].values()) and a["segunda_lectura"]==dict(cubierto=True,cambio=False,regla=regla)
           and op.cubre(regla,a["desde"]-600,a["hasta"]+600),"V1")
    exigir(len(b["serie"])==len(b["controles"])==2 and not b["candado"] and not b["sondas"]
           and not b["ejecucion_experimental"] and not b["intervalo_dinamico"],"alcance")
    for i,z in enumerate(b["controles"]):
        fase=("inicial","efectivo")[i]
        r=b["serie"][i]
        decision=op.validar(b["serie"][:i+1],b["id"],b["sha"],fase)
        filas=z["filas"]
        exigir(z["rc"]==0 and z["fase"]==fase and filas[-1]=={"preflight":"ok","fallos":0},"control")
        controles={f["comprobacion"]:f for f in filas[:-1]}
        exigir(len(controles)==16==len(filas)-1 and all(f["resultado"]=="ok" for f in filas[:-1]),"16 controles")
        exigir(decision["estado"]=="compatible" and op.coincide(controles["c13_operativo"]["detalle"],r),"acuse")
        exigir(controles["exclusion_v1"]["detalle"].strip()==r["v1"]["regla"]==regla,"misma exclusión")
    print(len(hashes),"SHA-256 | Linux 111 | preflight histórico RC 1 | línea concurrente conservada")
    print("V1 cubierto | laboratorio 16/16 + 16/16 | C13 compatible | sin sondas ni permiso de generación")
    print("Pendiente el intervalo real del archivador y de las sondas de Clientes")


if __name__=="__main__":
    main()
