"""Política prospectiva B4 v10. Presupuestos de disco, en bytes, sin tocar máquinas."""
import json
import sys
from pathlib import Path

PROGRAMA = "3fc7b0331f9b0d89ce0ad2c00e305ad944739a262715d5600cda5c186016652c"
M, G = 2**20, 2**30
IMAGEN = 4294971392
TCP = 20258491257
DNS = 73498402  # por fichero, PCAP y JSONL independientes
GZIP = 22837000000
EVE = 2469000000
PISOS = {"sensor1":25623970612, "bastion-datos":15917200000, "bastion-raiz":663673242,
         "srvdmz":10**9, "dc1":10**9, "clientes":0}
FASES = ("captura","parada","traslado","analisis","compresion")
# Umbrales de revisión de capacidad. No reemplazan guardas, denominadores ni criterios C10.
TOPES = {"extremo":4097362+120606, "en_poblacion":8194724+339952,
         "mayor_conexion":120604}

def ceil(n, d):
    return (n+d-1)//d

def reserva(f,k):
    return max(PISOS[k],ceil(f,5))

def partidas():
    # Desde la primera fase indicada se conserva la partida incluso si se interrumpe.
    # El anillo queda provisionado todo el tiempo, la réplica en curso también en fallo.
    p = {k:{} for k in PISOS}
    def alta(k, fase, **rubros):
        for nombre,b in rubros.items():
            if nombre in p[k] or b<=0:
                raise ValueError(nombre)
            p[k][nombre] = {"desde":fase,"bytes":b}
    s, b = "sensor1","bastion-datos"
    alta(s, "captura", imagen=IMAGEN, pcap_gz=GZIP, eve_archivo=EVE, eve_fuente=2197000000,
         anillo=G, copia_transitoria=G, csv_v1=571813550, logs_v1=2*G, journal=4*G,
         servicios=2*G, ventana_y_bloques=2151474499)
    alta(s,"traslado",extremo=TCP,dns=2*DNS,series=3068000000,otros_registros=G)
    alta(s,"analisis",resultados_y_generador=2223000000)
    alta(b,"captura",series=3068000000, auditor=11000000, otros_y_temporales=G)
    alta(b,"traslado",dns=2*DNS)
    alta(b,"compresion",gzip_coexistente=3165788864)
    alta("bastion-raiz","captura",otros=185000000,servicios=G)
    alta("srvdmz","captura",extremo=TCP,servicios=256*M)
    alta("dc1","captura",dns=2*DNS,servicios=2*G)
    alta("clientes","captura",generador=G,servicios=G)
    # Solo escritores independientes que siguen vivos tras el programa.
    for k,items in p.items():
        for nombre,x in list(items.items()):
            if nombre in ("servicios","journal","csv_v1","logs_v1","eve_fuente"):
                alta(k,"parada",**{"continuidad_"+nombre:ceil(x["bytes"]*4,49)})
    return p

def calcular(libres):
    salida={}
    for k,rubros in partidas().items():
        f=libres[k]
        if type(f) is not int or f<0:
            raise ValueError("libre no acreditado")
        saldo=reserva(f,k)
        fases={}
        for i,n in enumerate(FASES):
            suma=sum(x["bytes"] for x in rubros.values() if x["desde"] in FASES[:i+1])
            fases[n]={"simultaneo":suma,"saldo":f-saldo-suma}
        pico=max(x["simultaneo"] for x in fases.values())
        minimo=max(pico+PISOS[k],ceil(5*pico,4))
        salida[k]=dict(libre=f,reserva=saldo,fases=fases,partidas=rubros,pico=pico,
                       libre_necesario=minimo,deficit_util=max(0,minimo-f),saldo=f-saldo-pico)
    return salida

POLITICA_C13 = dict(modo="sombra_c13_v1", periodo_s=300, max_hueco_s=360,
                    margen_v1_s=600, protocolo="2e6209835a50cbab5a0d19f98b6d69f0a337a32db6bdb3c2f26a878b6603c096")


def contrato(plan, sha):
    if plan.get("autoriza_captura") is True and not plan.get("ejecucion"):
        raise ValueError("ejecucion_ausente")
    if ("c13" in plan or plan.get("autoriza_captura") is True) and plan.get("c13") != POLITICA_C13:
        raise ValueError("politica_c13_ausente_o_distinta")
    if sha!=PROGRAMA or plan.get("programa_sha256")!=PROGRAMA or plan.get("politica_fases")!=10:
        raise ValueError("programa_o_politica_ajenos")
    cierre=plan["cierre"]
    if (cierre.get("minimo_util_bytes")!=3376974740 or cierre["imagen_bytes"]!=4*G
            or cierre["cuota_bytes"]!=4*G):
        raise ValueError("cuota_distinta")
    datos={x["id"]:x for x in plan["montajes"]}
    if set(datos)!=set(PISOS) or len(plan["montajes"])!=len(PISOS):
        raise ValueError("faltan_montajes")
    costes=calcular({k:m["libre_inicial"] for k,m in datos.items()})
    for k,m in datos.items():
        exigido=costes[k]
        host=None if k.startswith("bastion-") else ("dcadmin@10.10.10.20" if k=="dc1" else k)
        if m["host"]!=host or exigido["deficit_util"]:
            raise ValueError(k+":host_o_capacidad")
        if max(m.get("reserva_minima",0),ceil(m["libre_inicial"],5))!=exigido["reserva"]:
            raise ValueError(k+":reserva_incorrecta")
        if k=="sensor1" and cierre["reserva_bytes"]!=exigido["reserva"]:
            raise ValueError(k+":reserva_cierre")
        if "fondo_no_atribuido" in m:
            if m["reserva_minima"]!=exigido["reserva"]:
                raise ValueError(k+":reserva_sin_congelar")
            if (m.get("imagen_pagada")!=(IMAGEN if k=="sensor1" else 0)
                    or m["fondo_no_atribuido"]!=m["temporales"]):
                raise ValueError(k+":pago_o_fondo_distinto")
        # Contrato instalado después del pago de la imagen. Retener provisiones
        # de crecimiento no directamente atribuibles como fondo fijo, una sola vez.
        if m["restante"]+m["temporales"]+m["drenaje"] != exigido["pico"]-(IMAGEN if k=="sensor1" else 0):
            raise ValueError(k+":partidas_distintas")
    return costes

def revisar(copias,extremo,contencion,ident):
    try:
        if (contencion.get("ejecucion")!=ident or contencion.get("confirmado") is not True
            or contencion.get("estado")!="completa" or contencion.get("rc")!=0):
            return ["contencion_sin_confirmar"]
        n={"extremo":extremo["captura_extremo"]["paquetes"],
           "en_poblacion":copias["denominadores"]["tramas_en_poblacion"],
           "mayor_conexion":extremo["max_eventos_conexion"]}
        return ["fuera_de_alcance:"+k for k,v in n.items() if type(v) is not int or not 0<v<=TOPES[k]]
    except (KeyError,TypeError,AttributeError):
        return ["faltan_contadores_de_alcance"]

if __name__=="__main__":
    contrato(json.loads(Path(sys.argv[1]).read_bytes()),sys.argv[2])
