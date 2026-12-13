"""Deriva un corte de admisión desde recibos de pago. No crea imágenes ni autoriza capturas."""
from pathlib import Path
import hashlib,json,re,sys

if not __debug__:raise SystemExit("Se requieren aserciones")
a=Path(__file__).resolve().parent
prev=a.parent/"admision-v10-20261213"
b1=a.parent/"admision-v10-recibos-20261213"
repo=a.parents[3]
sys.path.insert(0,str(prev))
import contrato_campo as cc

def sha(b):return hashlib.sha256(b).hexdigest()
def leer(n,p=a):return json.loads((p/(n+".json")).read_bytes())
def pago(doc,q,raiz):
    t=doc["copia"]["recibos"]
    bloque=(a.parent/"fases-20261213/ADMISION.md").read_bytes().split(b"### Cuota en Sensor1",1)[1].split(b"\x60\x60\x60bash\n",1)[1].split(b"\x60\x60\x60",1)[0]
    assert sha(bloque)==doc["copia"]["bloque_sha256"]=="ab2c667d0f96ea4120b13720235fa446513aaf6bab7e8e2218277dd30ac9bfd0"
    assert doc["sha_auxiliar"]=="d729be09e3eb073d52cb5ce560e238d7c43675155824ecf677e55cb44e9382a0"
    assert doc["sha_copia"]==q["sha_copia"]==sha(json.dumps(doc["copia"],sort_keys=True).encode())
    assert doc["directorio"] and doc["montada"] and doc["recibos"] and not doc["activo"]
    nombres=("pago.txt","disponible.txt","montaje.txt","loop.txt")
    assert set(t)==set(nombres)|{"SHA256SUMS"}==set(q["leidos"])
    assert t["SHA256SUMS"]=="".join(sha(t[n].encode())+"  "+n+"\n" for n in nombres)
    for n,s in q["leidos"].items():
        assert s["regular"] and not s["enlace"] and s["uid"]==0 and s["modo"]=="0o600"
        assert len(t[n].encode())==s["tamano"]
    F,R,coste=map(int,re.fullmatch(r"F=(\d+) R=(\d+) coste=(\d+)\n",t["pago.txt"]).groups())
    assert R==cc.f.reserva(F,"sensor1") and F>=R+72956152315
    tabla=t["disponible.txt"].splitlines()
    assert len(tabla)==3
    root,fs=[v.split() for v in tabla[1:]]
    assert root[-1]=="/" and int(root[1])==raiz["total"]
    assert int(root[3])>=R+68661180923 and raiz["libre"]>=R+68661180923
    ruta=cc.RUTA
    img=q["imagen"]
    assert img["regular"] and img["enlaces"]==1 and img["uid"]==0 and img["modo"]=="0o600"
    assert not any(q[k]["enlace"] for k in ("raiz","imagen","montaje"))
    assert img["dev"]==q["raiz"]["dev"]==raiz["dispositivo"]!=q["montaje"]["dev"]
    assert q["raiz"]["uid"]==0 and q["raiz"]["modo"]=="0o755"
    assert q["offset"]==0 and q["sectores_loop"]*512==img["tamano"]==4*cc.f.G
    assert img["sectores"]*512==coste==cc.f.IMAGEN
    assert img["tamano"]<=coste<=4294971392
    loop="/dev/"+q["dispositivo"]
    assert q["fuente"]==doc["fuente"]==ruta+"/cierre.img"
    assert t["loop.txt"]==f"{loop}: [{img['dev']}]:{img['inodo']} ({q['fuente']})\n"
    columnas,valores=t["montaje.txt"].splitlines()
    campos=dict(zip(columnas.split(),valores.split(),strict=True))
    assert [campos[k] for k in ("SOURCE","TARGET","FSTYPE","OPTIONS")]==q["filesystem"]==doc["montaje"].split()
    assert q["filesystem"][:3]==[loop,ruta+"/auxiliares","ext4"]
    assert {"rw","nosuid","nodev","noexec"}<=set(q["filesystem"][3].split(","))
    assert fs[0]==loop and fs[-1]==ruta+"/auxiliares"
    assert int(fs[1])==q["total"]<=img["tamano"] and min(int(fs[3]),q["util"])>=3376974740
    m=q["montaje"]
    assert q["escribible"] and m["directorio"] and m["modo"]=="0o700"
    assert m["uid"]==q["operador"]!=0 and m["gid"]==q["gid"]
    return dict(verificada=True,libre_previo=F,reserva=R,coste=coste,
        util=q["util"],libre_tras_pago=int(root[3]),libre_corte=raiz["libre"],
        variacion_adicional=F-coste-raiz["libre"],sha256_recibos=doc["sha_copia"],
        dispositivo=img["dev"],inodo_imagen=img["inodo"],loop=loop,dev_montaje=m["dev"])

def construir():
    u=leer("lecturas")
    viejo=leer("lecturas",b1)
    assert set(u)==set(viejo) and u["bastion"]["candado_rc"]==0
    for rol,v in u.items():
        assert not v["captura"] and not v["procesos"] and v["rol"]==rol
        assert v["sha256"]==viejo[rol]["hashes"] and v["python"]==viejo[rol]["python"]
        for n,h in v["sha256"].items():assert sha((repo/n).read_bytes())==h,n
        if rol in ("dc1","srvdmz"):
            assert v["auxiliar"]==viejo[rol]["auxiliar"]==sha((repo/"operacion/retener_unidad_v10.py").read_bytes())
        for k,x in v["montajes"].items():
            assert x["dispositivo"]==viejo[rol]["montajes"][k]["dispositivo"]
    assert set(u["sensor1"]["cierres_libres"])=={"cierre-analisis.lock","cierre-temporales.lock"}
    m={k:x for v in u.values() for k,x in v["montajes"].items()}
    assert set(m)==set(cc.f.PISOS)
    t=[x["epoca"] for x in m.values()]
    assert max(t)-min(t)<60
    doc=leer("recibos")
    c=pago(doc,u["sensor1"]["cuota"],m["sensor1"])
    p,bruto=cc.construir(dict(candidato=leer("despliegue",b1)["bastion"]["commit"],
        cuota=c,montajes=m,eve=leer("lecturas",prev)["eve"],bloques_transferencias=u["bastion"]["bloques_transferencias"]))
    p["pago_verificado"]=c
    p["corte_lecturas_sha256"]=sha((a/"lecturas.json").read_bytes())
    assert not p["autoriza_captura"] and p["estado_cuota"]=="comprobada"
    assert p["cierre"]["reserva_bytes"]==c["reserva"]
    assert p["programa_sha256"]==sha((repo/"programas/captura-49h.json").read_bytes())
    assert cc.f.contrato(p,cc.f.PROGRAMA)==bruto
    neto={}
    for fila in p["montajes"]:
        k=fila["id"]
        medida=m[k]
        v=bruto[k]
        pagado=c["coste"] if k=="sensor1" else 0
        assert fila["imagen_pagada"]==pagado
        falta=v["pico"]-pagado
        assert falta==fila["restante"]+fila["temporales"]+fila["drenaje"]
        saldo=medida["libre"]-v["reserva"]-falta
        ajeno=max(0,v["libre"]-pagado-medida["libre"])
        assert saldo>=0 and ajeno<=fila["fondo_no_atribuido"]
        neto[k]=dict(libre_base=v["libre"],libre_actual=medida["libre"],pagado=pagado,
            techo_con_imagen=v["pico"],pendiente=falta,reserva=v["reserva"],saldo=saldo,
            descenso_adicional=ajeno,fondo=fila["fondo_no_atribuido"],
            fases_restantes={n:dict(simultaneo=x["simultaneo"]-pagado,
             saldo=medida["libre"]-v["reserva"]-x["simultaneo"]+pagado) for n,x in v["fases"].items()})
    return {"contrato":p,"presupuesto":neto,"partidas":bruto}

if __name__=="__main__":
    for k,v in construir().items():
        data=cc.serial(v)
        destino=a/(k+".json")
        if sys.argv[1:]==["--crear"]:
            with destino.open("xb") as f:f.write(data)
        else:assert destino.read_bytes()==data
        print(k,sha(data))
