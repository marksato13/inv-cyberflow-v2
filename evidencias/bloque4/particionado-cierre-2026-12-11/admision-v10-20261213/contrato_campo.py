"""Compila medidas administrativas en un contrato de admisión V10. Sin lanzar procesos de laboratorio."""
from pathlib import Path
import sys
import json
import hashlib
import copy

base=Path(__file__).resolve().parents[4]
sys.path.insert(0,str(base/"operacion"))
import fases_v2 as f
import presupuesto_vivo as pv
import plan_cierre as pc
import vigilar_cierre_v10 as reloj

# Las rutas instaladas son Linux. Para recalcular en Windows evaluar su semántica POSIX.
if sys.platform=="win32":
    from pathlib import PurePosixPath
    pv.Path=pc.Path=PurePosixPath

# Umbrales de aviso, menores que la holgura durante un hueco de 60 s.
TASA={"sensor1":8*f.M,"bastion-raiz":f.M,"bastion-datos":4*f.M,
      "dc1":2*f.M,"clientes":f.M,"srvdmz":2*f.M}
RUTA="/var/lib/cyberflow-b4-cuota-v10"
def construir(datos):
    pago=datos["cuota"]
    libres={k:m["libre"] for k,m in datos["montajes"].items()}
    if pago["verificada"]:
        libres["sensor1"]=pago["libre_previo"]
    calculo=f.calcular(libres)
    cierre=dict(raiz=RUTA+"/auxiliares",imagen=RUTA+"/cierre.img",montaje_reserva="/",
        imagen_bytes=4*f.G,cuota_bytes=4*f.G,cuota_agregada_fs=True,concurrencia=1,
        reserva_bytes=calculo["sensor1"]["reserva"],minimo_util_bytes=3376974740,
        ram_kib=4000000,plazo_s=1800)
    plan=dict(version=1,politica_fases=10,candidato=datos["candidato"],programa_sha256=f.PROGRAMA,
        max_hueco_s=60,drenaje_max_s=1800,generacion_confirmacion_s=150,cierre=cierre,
        montajes=[],estado_cuota="comprobada" if pago["verificada"] else "pendiente",
        autoriza_captura=False)
    for k,m in calculo.items():
        observacion=datos["montajes"][k]
        fila=dict(id=k,host=None if k.startswith("bastion") else ("dcadmin@10.10.10.20" if k=="dc1" else k),
           ruta="/srv/cf-datos" if k=="bastion-datos" else "/",dispositivo=observacion["dispositivo"],
           libre_inicial=m["libre"],reserva_minima=m["reserva"],max_consumo_bytes_s=TASA[k],partidas=[])
        def alta(nombre,ruta,coste,**op):
            fila["partidas"].append(dict(id=nombre,ruta=ruta,provision=coste,inicial=0,**op))
        partidas={n:x["bytes"] for n,x in m["partidas"].items()}
        if k=="sensor1":
            raiz="/home/m4rk/cyberflow-v2/"
            alta("archivo",raiz+"capturas/{ID}",f.EVE+f.GZIP+f.G,tipo="servicio_rotativo")
            alta("cierre",raiz+"pruebas/{ID}",sum(partidas[x] for x in ("extremo","dns","series","otros_registros","resultados_y_generador")))
            alta("eve","/var/log/suricata/v2/eve.json",partidas["eve_fuente"]+partidas["continuidad_eve_fuente"],requerida=True,**datos["eve"]["ancla"])
            fila["partidas"][-1]["inicial"]=datos["eve"]["bloques"]
        elif k=="clientes":
            alta("generador","/home/adminclientes/cyberflow-v2/ejecuciones/{ID}",partidas["generador"])
        elif k=="dc1":
            for ext in ("pcap","jsonl"):
                alta(ext,"/var/log/cyberflow-v2/dns-{ID}."+ext,f.ceil(f.DNS,4096)*4096)
        elif k=="srvdmz":
            alta("extremo","/home/adminsrvdmz/cyberflow-v2/extremo/{ID}.pcap",f.ceil(f.TCP,4096)*4096)
        elif k=="bastion-datos":
            alta("ejecucion","/srv/cf-datos/ejecuciones/{ID}",partidas["series"]+partidas["dns"]+partidas["gzip_coexistente"],tipo="servicio_rotativo")
        else:
            alta("transferencias","/home/gadmin/cyberflow-v2/transferencias.jsonl",partidas["otros"],requerida=True)
            fila["partidas"][-1]["inicial"]=datos["bloques_transferencias"]
        # Plantilla de consumo posterior al pago. No se activa si la imagen está ausente.
        fila["imagen_pagada"]=f.IMAGEN if k=="sensor1" else 0
        fila["restante"]=sum(p["provision"] for p in fila["partidas"])
        fila["drenaje"]=sum(v for n,v in partidas.items() if n.startswith("continuidad_") and n!="continuidad_eve_fuente")
        fila["temporales"]=fila["fondo_no_atribuido"]=m["pico"]-fila["imagen_pagada"]-fila["restante"]-fila["drenaje"]
        plan["montajes"].append(fila)
    pv.validar(plan)
    pc.contrato(plan)
    return plan,calculo

def casos(plan):
    ahora=12
    muestras={m["id"]:dict(dispositivo=m["dispositivo"],libre=m["libre_inicial"]-m["imagen_pagada"],
              epoch=ahora,consumos={x["id"]:0 for x in m["partidas"]}) for m in plan["montajes"]}
    def evaluar(a):
        return pv.evaluar(plan,a,None,ahora)
    assert evaluar(muestras)["ok"]
    resultados={}
    for m in plan["montajes"]:
        k=m["id"]
        salidas={}
        for prueba in ("ausente","dispositivo","crecimiento","hueco"):
            a=copy.deepcopy(muestras)
            if prueba=="ausente":del a[k]
            if prueba=="dispositivo":a[k]["dispositivo"]+=1
            if prueba=="crecimiento":a[k]["libre"]-=m["fondo_no_atribuido"]+1
            if prueba=="hueco":a[k]["epoch"]-=61
            x=evaluar(a)
            assert not x["ok"]
            salidas[prueba]=x["razones"]
        resultados[k]=salidas
    for t in (12599,12600,14400):
        x=reloj.decision(t,muestras,plan["montajes"])
        assert x["alerta"]==(t>=12600) and x["detener"]==(t>=14400)
        resultados[str(t)]=x
    return resultados

def serial(obj):
    return (json.dumps(obj,sort_keys=True,indent=2)+"\n").encode()

if __name__=="__main__":
    d=Path(__file__).resolve().parent
    datos=json.loads((d/"lecturas.json").read_bytes())
    plan,c=construir(datos)
    for n,v in (("contrato",plan),("presupuesto",c),("casos",casos(plan))):
        b=serial(v)
        p=d/(n+".json")
        if sys.argv[1:]==["--crear"]:
            with p.open("xb") as salida:salida.write(b)
        else:assert b==p.read_bytes(),n
        print(n,hashlib.sha256(b).hexdigest())
