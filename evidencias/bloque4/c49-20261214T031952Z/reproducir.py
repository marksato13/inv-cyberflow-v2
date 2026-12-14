"""Reproducción exclusivamente local del rechazo V10 y los conteos parciales."""
import collections as c
import csv
import datetime as dt
import gzip
import hashlib
import json
from pathlib import Path
import sys

if not __debug__:
    raise SystemExit("Usar Python sin -O")
D = Path(__file__).resolve().parent
R = D.parents[2]
sys.path[:0] = [str(R / "operacion"), str(R / "generador")]
import fases_v2 as fases
import analizar_sondeo as span
import auditoria_eventos_pf as pf
import c13_operativo as co
import programa
import vigilar_referencias as refs
import presupuesto_vivo as pv

def sha(b):
    return hashlib.sha256(b).hexdigest()

def leer(n):
    b = (D / n).read_bytes()
    return json.loads(gzip.decompress(b) if n.endswith(".gz") else b)

def epoch(s):
    return dt.datetime.fromisoformat(s.replace("Z", "+00:00")).timestamp()

def ejemplos_tecnicos(contrato):
    """Valores ficticios para comprobar el predicado. No recuperan el epoch perdido."""
    from pathlib import PurePosixPath
    from unittest.mock import patch
    mediciones = {m['id']: dict(epoch=1000.0, dispositivo=m['dispositivo'],
                    libre=m['libre_inicial']-m.get('imagen_pagada',0),
                    consumos={x['id']:0 for x in m['partidas']})
                  for m in contrato['montajes']}
    for marca, debe_fallar in [(939.999,True),(940,False),(999,False),(1000,False),(1000.001,True),(float("nan"),True)]:
        mediciones['clientes']['epoch']=marca
        # Las rutas del contrato pertenecen a Linux incluso en una revisión desde Windows.
        with patch.object(pv, "Path", PurePosixPath):
            decision=pv.evaluar(contrato,mediciones,None,1000)
        assert decision['razones']==(['clientes:medicion_vencida'] if debe_fallar else [])

def rechazo_en_memoria(e,ident):
    # Solamente se suministran los campos del recibo y los manifiestos que lee la puerta.
    from unittest.mock import patch
    import guardia_cierre as gc
    textos = {}
    base=Path('solo-memoria')
    for r in e['unidades'].values():
        unidad=base/r['unidad'].removesuffix('.service')
        textos[unidad.with_suffix('.pid-inicial')]=str(r['pid'])
        textos[unidad.with_suffix('.fin')]=''.join(f'{k}={v}\n' for k,v in r['fin'].items())
    for obj,archivo in [('contencion','contencion'),('archivador','manifiesto-archivador'),('generador','manifiesto-generador')]:
        textos[base/(archivo+'.json')]=json.dumps(e[obj])
    with patch.object(Path,'read_text',lambda ruta:textos[ruta]), patch.object(Path,'read_bytes',lambda ruta:textos[ruta].encode()):
        assert gc.referencias(base,ident)
        for hay_marca in (True,False):
            with patch.object(Path,'exists',lambda ruta:hay_marca and ruta==base/'referencia-fallida'):
                assert gc.confirmar(base,ident) is False

def calcular():
    e = leer("ejecucion.json")
    p = leer("preflight.json")
    a = leer("auditor.json")
    v = leer("versiones.json")
    z = leer("vigilancia.json.gz")
    inventario = leer("inventario.json.gz")
    l = e["lanzamiento"]
    ident = e["id"]
    assert ident == l["ejecucion"] == "V2-C49-20261214T031952Z"
    prog = R/"programas/captura-49h.json"
    assert sha(prog.read_bytes()) == l["programa_sha256"] == fases.PROGRAMA
    pr = programa.cargar(prog)
    assert pr['duracion_s'] == l['duracion_s'] == 176400
    origen = D.parent/"particionado-cierre-2026-12-11/admision-v10-cuota-20261213/contrato.json"
    assert sha(origen.read_bytes()) == "0d3fc3eb3e91f85d5e9a1a23e8084407d48fcc8e5c2d6bd26b729fd9ee036123"
    base = json.loads(origen.read_bytes())
    assert base["autoriza_captura"] is False
    base.update(candidato=v["version"], c13=fases.POLITICA_C13, ejecucion="{ID}")
    def huella(o):
        return sha((json.dumps(o, sort_keys=True)+"\n").encode())
    assert huella(base) == p["huellas"]["tecnica.json"]
    # Reconstrucción en memoria del documento histórico. No se escribe un plan ejecutable.
    historico = dict(base, autorizacion_sha256=p['huellas']['mandato.json'], autoriza_captura=True)
    assert any(rol=="bastion" and n=="guardia/contrato-unico.json" and digest==huella(historico)
               for rol,n,tam,digest in inventario)
    contrato = json.loads(json.dumps(historico).replace("{ID}", ident))
    contrato["fuente_sha256"] = huella(historico)
    fases.contrato(contrato, fases.PROGRAMA)
    h = sha(json.dumps(contrato, sort_keys=True).encode())
    assert h == e["plan_sha256"] == p["contrato"] == l["presupuesto_sha256"]
    assert contrato["max_hueco_s"] == p["max_hueco_s"] == 60
    ejemplos_tecnicos(contrato)
    assert [m["id"] for m in contrato["montajes"]] == p["orden_lecturas"]
    assert v["version"] == l["codigo_version"]
    for equipo in v["equipos"].values():
        for nombre, dig in equipo["sha256"].items():
            contenido = (v["version"]+"\n").encode() if nombre=="VERSION-C13" else (R/nombre).read_bytes()
            assert sha(contenido) == dig, nombre
    for nombre,dig in v["linux"]["sha256"].items():
        assert sha((R/nombre).read_bytes()) == dig, nombre
    serie = leer("c13.json.gz")
    for i,key in enumerate(["inicial","efectivo"]):
        controles = p[key]
        assert len(controles)==17 and controles[-1]==dict(preflight="ok",fallos=0)
        assert all(x["resultado"]=="ok" for x in controles[:-1])
        recibo, = [x["detalle"] for x in controles if x.get("comprobacion")=="c13_operativo"]
        assert co.coincide(recibo,serie[i])
        assert co.validar(serie[:i+1],ident,h,key)["estado"]=="compatible"
    assert len(serie)==len(z["supervision"])+2
    assert all(co.coincide(x["c13_operativo"],y) for x,y in zip(z["supervision"],serie[2:]))
    assert co.validar(serie,ident,h,"vigia")["estado"]=="compatible"
    assert co.validar(serie,ident,h,"final",epoch(e["archivador"]["fin"]))["estado"]!="compatible"
    assert all(x["plan"]==h for x in serie)
    assert e["exclusion"]["cubria_antes"] and e["exclusion"]["regla"]==serie[0]["v1"]["regla"]
    sondas = [x for x in p["sondas"] if x["tipo"]=="sonda"]
    assert len(sondas)==5 and all(x["clase"]=="ok" for x in sondas)
    assert all(x["ok"] or x["comprobacion"].startswith("no cruza") for x in p["sondas"] if x["tipo"]=="comprobacion")
    assert min(epoch(x["t0"]) for x in e["perfiles"].values())-max(epoch(x["fin_utc"]) for x in sondas)>=240
    incidencias = [x for x in z["presupuesto"] if not x["ok"]]
    assert len(incidencias)==1 and incidencias[0]==z["presupuesto"][-1]
    veto = incidencias[0]
    assert veto["razones"]==["clientes:medicion_vencida"]
    assert all(x["sha256"]==h and not x["detener"] for x in e["control_cierre"])
    saldos={k:m["libre"]-m["umbral"] for k,m in veto["montajes"].items()}
    assert len(saldos)==6 and min(saldos.values())>0
    parada, = [x for x in z["vigia"] if x["tipo"]=="parada"]
    assert parada["motivo"]=="presupuesto:"+veto["razones"][0]==e["drenaje"][0]["motivo"]
    assert e["drenaje"][0]["archivo_finalizado"] and e["drenaje"][0]["generacion_confirmada"]
    plan=l["planificado"]
    real=l["real"]
    muestras = [x for x in z["referencias"] if x["tipo"]=="muestra"]
    calc = refs.progreso_desde_muestras(dict(generador_desde=plan["generador_inicio_epoch"],sin_progreso_s=l["vigilancia_referencias"]["sin_progreso_s"]),muestras)
    resultado, = calc
    resultado.pop("recalculado")
    reg, = [x for x in z["referencias"] if x["tipo"]=="incidente"]
    # paso() toma t antes de las lecturas. escribir() fecha cada asiento después.
    # El reanálisis solo tiene los tiempos de escritura. Identificar exactamente
    # las muestras en la serie y contrastar su orden, sin igualar dos relojes de evento.
    assert all(reg[k]==resultado[k] for k in ("tipo","equipo","incidente","bytes"))
    j=z["referencias"].index(reg)
    seq=[x for x in z["referencias"][:j] if x.get("equipo")==reg["equipo"] and x["tipo"]=="muestra"]
    final=seq[-1]
    i=next(i for i,x in enumerate(seq) if sum(x["bytes"])==reg["bytes"])
    assert i>0 and all(sum(x["bytes"])==reg["bytes"] for x in seq[i:])
    assert seq[i-1]["utc_epoch"]<reg["sin_crecer_desde_epoch"]<=seq[i]["utc_epoch"]==resultado["sin_crecer_desde_epoch"]
    assert resultado["utc_epoch"]==final["utc_epoch"]<=reg["utc_epoch"]<z["referencias"][j+1]["utc_epoch"]
    limite=l["vigilancia_referencias"]["sin_progreso_s"]
    for origen in (reg,resultado):
        assert seq[-2]["utc_epoch"]-origen["sin_crecer_desde_epoch"]<=limite
        assert origen["utc_epoch"]-origen["sin_crecer_desde_epoch"]>limite
    assert epoch(veto["utc"])<epoch(parada["utc"])<epoch(e["archivador"]["fin"])<reg["utc_epoch"]
    guardia=leer("guardia.json")
    ultima=max(x["t"] for x in guardia["lecturas"])
    aviso=epoch(guardia["primera_alerta_vista"])
    assert guardia["antes_cierre"]["id"]==ident and not guardia["relevo_registrado"]
    assert ultima<epoch(veto["utc"])<real["generador_fin_epoch"]<epoch(parada["utc"])
    assert reg["utc_epoch"]<aviso<guardia["antes_cierre"]["t"]<min(x["liberada"] for x in e["unidades"].values())
    assert reg["equipo"]=="srvdmz" and reg["incidente"]=="sin_progreso"
    for r in e["unidades"].values():
        assert r["ok"] and r["grupo_vacio"] and r["pid_ausente"] and r["fin"]["ExecMainStatus"]=="0"
        assert r["invocacion"]==r["inicio"]["InvocationID"] and str(r["pid"])==r["fin"]["ExecMainPID"]
        assert huella({k:v for k,v in r.items() if k not in ["liberada","fin_sha256"]})==r["fin_sha256"]
    assert set(e["unidades"])=={"ext","dns"}
    assert len(a["estados"])==4 and not z["incidencias_span"]
    for k,x in a["estados"].items():
        y=pf.dictamen(x,a["orden"]["desde"],a["orden"]["hasta"])
        assert y["estado"]=="sin_eventos" and y["estado"]==a["orden"]["fuentes"][k]["estado"]
        assert x["ultimo_poll_epoch"]<a["orden"]["hasta_programado"]
    assert a["orden"]["recibo"]["rc"]==-15
    ss=[]
    for ini,fin,drops,paquetes,vol in z["span"]:
        ss.append(dict(tipo="muestra",envio=ini,recepcion=fin,drops=drops,latencia_s=fin-ini,
                       intervalo_desde_anterior_s=ini-ss[-1]["envio"] if ss else None))
    calidad=span.analizar(ss,real["primer_paquete_epoch"],real["ultimo_paquete_epoch"])
    assert calidad["numero_muestras"]==e["espejo"]["numero_muestras"]
    assert not calidad["segundos_por_clase"]["indeterminado"] and not calidad["segundos_por_clase"]["con_descartes"]
    tablas=c.defaultdict(c.Counter)
    niveles=c.Counter()
    acciones=c.Counter()
    clases=c.Counter()
    ids=set()
    with gzip.open(D/"transacciones.csv.gz","rt",encoding="utf8",newline="") as f:
        for x in csv.DictReader(f):
            k=x["perfil"]
            t=float(x["inicio_t_s"])
            assert x["transaccion_id"].startswith(ident+"-"+k+"-") and x["transaccion_id"] not in ids
            ids.add(x["transaccion_id"])
            assert 0<=t<=e["perfiles"][k]["tiempo"]
            assert programa.tramo_en(pr["bloques"],t)["id"]==x["bloque_id"]
            assert programa.tramo_en(pr["jornadas"],t)["id"]==x["jornada_id"]
            assert programa.nivel_en(pr,k,t)==x["nivel"]
            tablas[k][x["bloque_id"]]+=1
            acciones[x["accion"]]+=1
            niveles[x["nivel"]]+=1
            clases[x["clase"]]+=1
    assert len(tablas)==6 and len(ids)==14649
    for k,x in e["perfiles"].items():
        assert sum(tablas[k].values())==x["n"] and x["origen"]==pr["perfiles"][k]["origen"]
    invent={(rol,n):dig for rol,n,tam,dig in inventario}
    assert len(invent)==len(inventario) and invent["bastion","ejecucion/presupuesto-plan.json"]==h
    custodia=leer("custodia.json")
    assert set(custodia)=={"bastion","clientes","dc1","sensor1","srvdmz"}
    assert {k for k,v in custodia.items() if not v["verificado"]}=={"srvdmz"}
    for rol,acta in custodia.items():
        assert acta["id"]==ident
        if acta["verificado"]:
            assert acta["espacio_despues"]>acta["piso"] and acta["modo"]=="0o600" and acta["privado"]=="0o700"
        if rol!="bastion":
            ficheros={n:[tam,dig] for origen,n,tam,dig in inventario if origen==rol}
            assert len(ficheros)==acta["archivos"]
            assert sha(json.dumps(ficheros,sort_keys=True,separators=(',',':')).encode())==acta["contenido"]
    assert not custodia["srvdmz"]["verificado"] and custodia["srvdmz"]["estimado"] > custodia["srvdmz"]["espacio_antes"] - custodia["srvdmz"]["piso"]
    assert invent["sensor1","inventario.jsonl"]==e["archivador"]["inventario_sha256"]
    assert invent["sensor1","eve/eve-"+ident+".json"]==e["archivador"]["eve_sha256"]
    assert sum(rol=="sensor1" and n.startswith("pcap/") for rol,n in invent)==e["archivador"]["pcap_ficheros"]
    assert e["generador"]["estado"]==e["archivador"]["estado"]==e["contencion"]["estado"]=="incompleta"
    rechazo_en_memoria(e,ident)
    assert e["candado"] and e["rc"]==4 and not e["procesos_bastion"]
    assert e["parada"]=={"parado":"no","fallos":1,"no_verificados":0}
    assert len(e["comprobaciones"])==11
    assert [x["comprobacion"] for x in e["comprobaciones"] if x["resultado"]!="ok"]==["bastion_candado"]
    assert e["dictamen"]=={"global":"no_aprobada","motivos":["fin_no_acreditado"]}
    return dict(id=ident,contrato=h,supervisiones=len(z["supervision"]),presupuestos=len(z["presupuesto"]),c13=len(serie),
        veto_registrado=veto["razones"],saldos_al_veto=saldos,fin_real_menos_inicio_s=round(real["generador_fin_epoch"]-real["generador_inicio_epoch"],6),
        desde_fin_generador_hasta_ultima_referencia_s=round(max(r["liberada"] for r in e["unidades"].values())-real["generador_fin_epoch"],3),
        incidente_registrado=reg,incidente_recalculado=resultado,span_muestras=calidad["numero_muestras"],transacciones=len(ids),por_perfil_y_bloque=tablas,
        niveles=niveles,acciones=acciones,clases=clases,archivos_inventariados=len(invent),dictamen=e["dictamen"])
if __name__=="__main__":
    calculo=calcular()
    assert calculo==leer("esperado.json")
    print(json.dumps(calculo,ensure_ascii=False,indent=2,sort_keys=True))
