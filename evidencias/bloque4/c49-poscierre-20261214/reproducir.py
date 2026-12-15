"""Revisión pública. No abre conexiones ni invoca el cierre."""
import collections
import datetime
import gzip
import hashlib
import json
from pathlib import Path, PurePosixPath
import sys
from unittest.mock import patch

if not __debug__:
    raise SystemExit("Usar Python sin -O")
D=Path(__file__).resolve().parent
R=D.parents[2]
A=D.parent/"c49-20261214T031952Z"
sys.path.insert(0,str(R/"operacion"))
import presupuesto_vivo as pv
import suricata_stats as ss
import fases_v2

def leer(p):
    b=p.read_bytes()
    return json.loads(gzip.decompress(b) if p.suffix==".gz" else b)

def fecha(t):
    return datetime.datetime.fromisoformat(t.replace("Z","+00:00")).timestamp()

def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()

def revisar_clases():
    from extraer_sensor import cabecera
    llc=bytes.fromhex("81000001001aaaaa0300000c")
    assert cabecera(bytes.fromhex("01000ccccccd")+bytes(6)+llc+b"\x01\x0b")=="pvst"
    assert cabecera(bytes.fromhex("01000ccccccc")+bytes(6)+llc+b"\x20\x00")=="cdp"
    assert cabecera(bytes(12)+llc+b"\x01\x0b")=="otro_snap"
    assert cabecera(bytes(12)+b"\x08\x00")=="otras"

def reloj(z,tiempo):
    previo,veto=z["presupuesto"][-2:]
    assert previo["ok"] and veto["razones"]==["clientes:medicion_vencida"]
    assert "epoch" not in veto["montajes"]["clientes"]
    t0=fecha(previo["utc"])
    t1=fecha(veto["utc"])
    t2=fecha(z["vigia"][-2]["utc"])
    assert z["vigia"][-2]["tipo"]=="permiso_renovado" and t0<t2<t1
    mtime=tiempo["marcas"]["PERMISO_CAPTURA"]["mtime_ns"]/1e9
    registros=tiempo["clientes"]["sesiones"]["registros"]
    assert all(a[1]<b[1] for a,b in zip(registros,registros[1:]))
    # Sesiones próximas. No se conoce el comando de cada sesión.
    aperturas=[t/1e6 for t,m,k in registros if k=="apertura"]
    cierres=[t/1e6 for t,m,k in registros if k=="cierre"]
    assert aperturas[2]<mtime<cierres[2]<aperturas[3]<t1<cierres[3]
    p=leer(D.parent/"particionado-cierre-2026-12-11/admision-v10-cuota-20261213/contrato.json")
    p.update(c13=fases_v2.POLITICA_C13)
    assert p["max_hueco_s"]==60
    def medicion(t):
        return {m["id"]:dict(epoch=t if m["id"]=="clientes" else 1000,dispositivo=m["dispositivo"],
                 libre=m["libre_inicial"]-m.get("imagen_pagada",0),consumos={x["id"]:0 for x in m["partidas"]}) for m in p["montajes"]}
    ejemplos={}
    for nombre,u,v in [("adelantada",986,1000.001),("antigua",935,939),("no_finita",986,float("nan"))]:
        ant=medicion(u)
        for a in ant.values():
            if a["epoch"]==1000:a["epoch"]=986
        with patch.object(pv,"Path",PurePosixPath):
            assert pv.evaluar(p,ant,None,986)["ok"]
            ejemplos[nombre]=pv.evaluar(p,medicion(v),ant,1000)["razones"]
        assert (ejemplos[nombre]==veto["razones"])==(nombre!="no_finita")
    return dict(entre_registros_s=round(t1-t0,6),mtime_menos_registro_ms=round((mtime-t2)*1000,3),
                veto_menos_mtime_s=round(t1-mtime,6),ejemplos_sinteticos=ejemplos)

def calcular():
    e=leer(A/"ejecucion.json")
    t=leer(D/"tiempo.json")
    c=leer(D/"custodia.json")
    z=leer(A/"vigilancia.json.gz")
    s=leer(D/"sensor.json.gz")
    i={(rol,n):(tam,h) for rol,n,tam,h in leer(A/"inventario.json.gz")}
    assert e["id"]==t["id"]==s["id"]==c["id"]=="V2-C49-20261214T031952Z"
    assert c["plan"]==e["plan_sha256"] and e["rc"]==4 and e["dictamen"]["global"]=="no_aprobada"
    assert (c["pcap_bytes"],c["pcap_sha256"])==i["srvdmz",c["id"]+".pcap"]
    assert c["rc"]==0 and c["origen_post"] and c["metadatos"] and c["miembros"]==1
    assert c["antes"]["fin"]<c["liberacion"]<c["inicio"]<c["fin"]<c["despues"]["inicio"]<c["relectura"]
    assert c["antes"]["controles"]=={x["comprobacion"]:x["resultado"] for x in e["comprobaciones"]}
    assert c["despues"]["controles"]==dict.fromkeys(c["antes"]["controles"],"ok") and len(c["despues"]["controles"])==11
    assert c["despues"]["rc"]==0 and c["libre_despues"]>c["piso"]
    assert c["modo"]=="0600" and c["directorio"]=="0700"
    assert all(sha(R/n)==h for n,h in c["codigo"].items())
    assert all(i["clientes",n][1]==x["sha256"] for n,x in t["marcas"].items())
    assert all(i["sensor1",n][1]==h for n,h in s["huellas"].items())
    assert {"pcap/"+k for k in s["archivos"]}=={n for rol,n in i if rol=="sensor1" and n.startswith("pcap/")}
    revisar_clases()
    ini,fin=s["contadores"]
    a,b=fecha(ini["utc"]),fecha(fin["utc"])
    datos=e["archivador"]
    assert ini["utc"]==datos["inicio"] and fin["utc"]==datos["fin"]
    deltas={k:fin[k]-ini[k] for k in ini if k.startswith(("nic_","softnet_"))}
    for k in ("nic_rx_packets","nic_rx_dropped"):
        assert deltas[k]==datos["delta_"+k]
    tablas=[collections.Counter() for _ in range(3)]
    extremos=[]
    for x,y,*partes in s["archivos"].values():
        assert len(partes)==3
        if x is not None:extremos+=[x,y]
        for tabla,parte in zip(tablas,partes):
            assert set(parte)<={"cdp","pvst","otro_snap","otras"}
            assert all(type(v)==int and v>=0 for v in parte.values())
            tabla.update(parte)
    assert (min(extremos),max(extremos))==(datos["primer_paquete_epoch"],datos["ultimo_paquete_epoch"])
    eventos=[dict(timestamp=ts,stats=dict(uptime=up,capture=dict(kernel_packets=n,kernel_drops=d,errors=err)))
             for ts,up,n,d,err in s["stats"]]
    total=ss.evaluar(eventos,min(extremos),max(extremos))
    ventana=leer(D/"estadisticas.json.gz")
    assert (ventana["desde"],ventana["hasta"])==(min(extremos)-30,max(extremos)+30)
    unicos={x[0]:x for x in ventana["stats"]}
    assert len(unicos)==len(ventana["stats"])==3570
    assert all(unicos[x[0]]==x for x in s["stats"])
    assert all(ventana["desde"]<=ss.epoch(x[0])<=ventana["hasta"] for x in ventana["stats"])
    completos=[dict(timestamp=ts,stats=dict(uptime=up,capture=dict(kernel_packets=n,kernel_drops=d,errors=err)))
               for ts,up,n,d,err in ventana["stats"]]
    con_bordes=ss.evaluar(completos,min(extremos),max(extremos))
    assert con_bordes["estado"]=="presente" and con_bordes["delta_kernel_drops"]==0
    g=ss.evaluar(eventos,e["lanzamiento"]["real"]["generador_inicio_epoch"],e["lanzamiento"]["real"]["generador_fin_epoch"])
    assert len(eventos)==3559 and all(x[3]==0 for x in s["stats"])
    cuenta=tablas[1]
    snap=sum(cuenta[k] for k in ("cdp","pvst","otro_snap"))
    l=leer(D/"linux.json")
    assert l["rc"]==0 and len(set(l["pruebas"]))==46
    if len(sys.argv)>1:
        codigo=Path(sys.argv[1])
        assert all(sha(codigo/n)==h for n,h in l["huellas"].items())
    return dict(id=c["id"],dictamen=e["dictamen"],tiempo=reloj(z,t),saldo_custodia=c["libre_despues"]-c["piso"],
                delta=deltas,segmentos=len(s["archivos"]),tramas=sum(sum(x.values()) for x in tablas),
                antes=tablas[0],en_ventana=cuenta,despues=tablas[2],snap_en_ventana=snap,
                diferencia_drops=deltas["nic_rx_dropped"]-snap,diferencia_paquetes=deltas["nic_rx_packets"]-sum(cuenta.values()),
                adelanto_pcap_s=round(a-min(extremos),6),cola_fuera_pcap_s=round(b-max(extremos),6),
                suricata_recorte=total,suricata_generacion=g,suricata_con_extremos=con_bordes)

if __name__=="__main__":
    r=calcular()
    assert r==leer(D/"esperado.json")
    print(json.dumps(r,sort_keys=True,ensure_ascii=False,indent=2))
