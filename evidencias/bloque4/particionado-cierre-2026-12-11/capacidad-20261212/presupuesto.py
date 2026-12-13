"""B4 v9. Sólo calcula y coteja evidencia. Nunca lanza la captura ni modifica equipos."""
import argparse
import hashlib
import json
from pathlib import Path
import sys

D = Path(__file__).resolve().parent
U = D.parent / "resolucion-20261212"
B4 = D.parent.parent
ROOT = B4.parent.parent
M, G = 2**20, 2**30

def leer(p):
    return json.loads(p.read_bytes())

def techo(n, divisor):
    return (n + divisor - 1) // divisor

def objetivo(b, piso):
    return max(b + piso, techo(5*b, 4))

def verificar_mezcla():
    d = D/"mezcla-linux"
    filas = leer(d/"recursos.json")
    assert len(filas) == 4
    for i, mod in enumerate(("copias_espejo", "comparar_extremo")):
        a, b = filas[2*i:2*i+2]
        assert a["sha256"] == b["sha256"]
        for r, modo in zip((a,b), ("memoria","disco")):
            assert (r["modulo"],r["modo"],r["rc"]) == (mod,modo,0)
            nombre = mod + "-" + modo
            raw = (d/(nombre+".json")).read_bytes()
            original = raw.replace(b"{BASE}", b"/srv/cf-datos/b4-mezcla-20261212-mark-01")
            assert hashlib.sha256(original).hexdigest() == r["sha256"]
            muestras = leer(d/(nombre+"-muestras.json"))
            for k,v in r["maximos"].items():
                assert max(m.get(k,0) for m in muestras) == v
            assert r["s"] < 1800 and r["maximos"]["VmPeak"] < 4000000
    c = leer(d/"copias_espejo-disco.json")
    x = leer(d/"comparar_extremo-disco.json")
    n = leer(d/"entradas.json")["conteos"]
    p = leer(U/"planificacion-49h-sin-red.json")["perfiles"]
    assert n["consultas"] == n["respuestas"] == sum(y["dns"] for y in p.values())
    assert n["sensor"] == c["denominadores"]["tramas_leidas"] == 359952
    assert c["denominadores"]["tramas_en_poblacion"] == n["sensor"] - 2*n["fondo"]
    assert c["denominadores"]["eventos_por_clase"] == {"completo":169976}
    assert x["discrepancias"] == 0 and x["retransmisiones"]["coinciden"]
    for lado in ("sensor","extremo"):
        assert x["denominadores"]["eventos_"+lado] == n["extremo"] - 2
        assert x["retransmisiones"][lado] == 600
    return dict(denominadores_copias=c["denominadores"],denominadores_extremo=x["denominadores"],
                equivalentes=True, retransmisiones_por_lado=600)

def calcular():
    campo = leer(D/"campo.json")
    v8 = leer(U/"presupuesto-v8-con-cuota-propuesta.json")
    v5 = leer(B4/"cierre-prolongado-2026-12-11/presupuesto-49h-v5.json")
    sens = leer(B4/"piloto-integrado-2026-11-29/sensibilidad-presupuesto-revisada.json")
    cuota = leer(U/"cuota-propuesta-medida.json")
    f = cuota["fs"]
    anterior = leer(U/"libres-para-presupuesto.json")
    pares = [sum(leer(U/"resultados"/nombre)["ficheros"].values()) for nombre in (
        "entradas-regeneradas-clon.json", "entradas-regeneradas-orden-original.json")]
    cambio = anterior["bastion-datos"]-v8["montajes"]["bastion-datos"]["libre"]
    desglose = dict(pares_gzip_logicos=pares,imagen_asignada=f["imagen_fisicos"],
        diferencia_libre_bastion_datos=cambio,
        residual_indicativo=cambio-sum(pares)-f["imagen_fisicos"],
        libre_sensor_desde_v6=campo["df"]["sensor1"][3]-
            leer(D.parent/"presupuesto-v6.json")["pico_provisional"]["sensor1"]["libre_observado_bytes"])
    full = leer(U/"resultados/volumen49h-r2/resumen-recursos.json")
    sqlite = max(t["sqlite_final_exacto"]+t["max_journal_logico"] for t in full)
    assert sqlite == cuota["base_medida_para_dimensionar"] and all(t["rc"]==0 for t in full)
    assert f["fs_libre_usable"] >= techo(5*sqlite,4)
    p = v8["partidas_sensor_v5"]
    h = v8["partidas_bastion_v5"]
    for eq, partes in (("sensor1",p),("bastion",h)):
        assert partes == v5["equipos"][eq]["escenarios"]["pico_sostenido"]["partes_bytes"]
    assert p["temporales_cierre_cota"] == 56087000000
    pisos = {k:v["reserva"] for k,v in v8["montajes"].items()}
    ref = {}
    for k in ("srvdmz","dc1"):
        q = sens[k]["maximo_global_sostenido"]
        pisos[k] = q["reserva_b"]
        ref[k] = q["requerido_b"] - pisos[k]
    pisos["clientes"] = 0
    # Registros incluyen ambas referencias. Sustituir un agregado sólo por un techo mayor.
    registro = {"referencia_tcp":ref["srvdmz"], "referencia_dns":ref["dc1"],
                "series_en_claro":h["vigilantes_sin_comprimir"],"otros_registros":G}
    sensor = dict(p)
    sensor["pruebas_registros"] = max(p["pruebas_registros"],sum(registro.values()))
    sensor["journal_provision_heredada"] = max(p["journal_provision_heredada"],4*G)
    sensor["registros_v1_provision_heredada"] = max(p["registros_v1_provision_heredada"],2*G)
    sensor.update(otros_servicios=2*G,cola_original_y_copia_en_curso=2*G)
    ventana = sum(sensor.values()) - ref["srvdmz"] - ref["dc1"] - p["temporales_cierre_cota"] - 2*G
    sensor["margen_ventana_y_bloques"] = techo(ventana,20)
    sensor["imagen_fisica"] = f["imagen_fisicos"]
    partes = {
        "sensor1":sensor,
        "bastion-datos":{**{k:v for k,v in h.items() if k!="otros"},
                         "copia_dns":ref["dc1"],"resto_ejecucion_y_temporales":G},
        "bastion-raiz":{"otros":h["otros"],"servicios":G},
        "srvdmz":{"referencia_tcp":ref["srvdmz"],"servicios_y_logs":256*M},
        "dc1":{"referencia_dns":ref["dc1"],"servicios_y_logs":2*G},
        "clientes":{"resultados":G,"servicios_y_logs":G}}
    tiempos = dict(deteccion=60, retirada=20, confirmacion=max(120,150+16*20),
                   ordenar_archivo=20, seguimiento=1800, ultima_vuelta=10+5*20)
    tasas = dict(zip(("sensor1","bastion-datos","bastion-raiz","srvdmz","dc1","clientes"),
                     (32*M,M,128*1024,128*1024,128*1024,256*1024)))
    cuentas = {}
    for k,r in partes.items():
        libre = campo["df"][k][3]
        reserva = max(pisos[k],techo(libre,5))
        cola = {t:s*tasas[k] for t,s in tiempos.items()}
        b = sum(r.values())+sum(cola.values())
        meta = objetivo(b,pisos[k])
        assert meta-max(pisos[k],techo(meta,5)) >= b
        assert meta-1-max(pisos[k],techo(meta-1,5)) < b
        cuentas[k] = dict(partidas=r,tasa_supuesta_B_s=tasas[k],parada_por_fase=cola,
            parada=sum(cola.values()),consumo=b,piso_reserva=pisos[k],reserva_actual=reserva,
            libre=libre,libre_minimo=meta,incremento_util=max(0,meta-libre),
            saldo_actual=libre-b-reserva,
            delta_desde_v8=libre-v8["montajes"][k]["libre"] if k in v8["montajes"] else None)
    c = cuentas["sensor1"]
    geom = campo["sensor1"]
    # Se deja 1 GiB de la ampliación para partición, alineación y extents no usados.
    # Se admite sólo el 90 % del incremento del LV como libre para el usuario.
    minimo = geom["disk"] + G + techo(c["incremento_util"]*10,9)
    nominal = techo(minimo,32*G)*32*G
    nuevo_lv = nominal-geom["disk"]-G
    post = c["libre"] + nuevo_lv*9//10
    reserva = max(c["piso_reserva"], techo(post,5))
    assert nominal == 384*G and post >= c["libre_minimo"]
    return dict(version=9,dictamen="bloqueado",autoriza_captura=False,segundos_supuesto=tiempos,
        total_s=sum(tiempos.values()), registros_sensor_desglose=registro,montajes=cuentas,
        conciliacion=desglose,
        ampliacion=dict(disco_inicial=geom["disk"],minimo_modelado_nominal=minimo,disco_final=nominal,
            incremento_nominal=nominal-geom["disk"],lv_adicional=nuevo_lv,lv_final=geom["lv"]+nuevo_lv,
            particion_y_pv_holgura=G,coste_fs_estimado=nuevo_lv-nuevo_lv*9//10,
            libre_proyectado_preimagen=post,reserva_proyectada=reserva,
            libre_proyectado_postimagen=post-f["imagen_fisicos"],
            saldo_proyectado=post-reserva-c["consumo"]),
        sqlite=dict(base=sqlite,provision=techo(5*sqlite,4),util_instrumental=f["fs_libre_usable"]),
        mezcla=verificar_mezcla())

def contrato_offline(informe):
    # Doble de montajes sin rutas operativas. Nunca emitir una plantilla apta para el lanzador.
    sys.path.insert(0,str(ROOT/"operacion"))
    import plan_cierre as pc
    import presupuesto_vivo as pv
    a = informe["ampliacion"]
    s = informe["montajes"]["sensor1"]
    plan = {"version":1,"drenaje_max_s":1800,"generacion_confirmacion_s":150,"max_hueco_s":60,
        "montajes":[],"cierre":{"raiz":"/SIMULADO/cuota","imagen":"/SIMULADO/c.img",
        "montaje_reserva":"/","concurrencia":1,"cuota_agregada_fs":True,"plazo_s":1800,
        "ram_kib":4000000,"cuota_bytes":4*G,"imagen_bytes":4*G,
        "reserva_bytes":a["reserva_proyectada"]}}
    for key in ("raiz","imagen","montaje_reserva"):
        plan["cierre"][key] = str(Path(D.anchor) / plan["cierre"][key].lstrip("/"))
    actual = {}
    for i,k in enumerate(("sensor1","bastion-datos","bastion-raiz")):
        x=informe["montajes"][k]
        partidas=dict(x["partidas"])
        coste=partidas.pop("imagen_fisica",0)
        tmp=partidas.pop("temporales_cierre_cota",0)
        inicial=a["libre_proyectado_preimagen"] if i==0 else x["libre"]
        plan["montajes"].append(dict(id=k,host="sensor1" if i==0 else None,dispositivo=100+i,
            ruta="/SIMULADO", libre_inicial=inicial, reserva_minima=x["piso_reserva"],
            restante=sum(partidas.values()),temporales=tmp,drenaje=x["parada"],
            max_consumo_bytes_s=x["tasa_supuesta_B_s"],
            partidas=[dict(id=j,ruta=str(Path(D.anchor)/"SIMULADO"/j),inicial=0,provision=v) for j,v in partidas.items()]))
        actual[k]=dict(libre=inicial-coste,dispositivo=100+i,epoch=10,consumos=dict.fromkeys(partidas,0))
    assert pc.contrato(plan)["reserva_bytes"]==a["reserva_proyectada"]
    def acepta():
        return pv.evaluar(plan,actual,None,10)["ok"]
    assert acepta()
    p=actual["sensor1"]
    p["libre"]=s["libre"]-s["partidas"]["imagen_fisica"]
    assert not acepta()
    p["libre"]=a["libre_proyectado_postimagen"]-a["saldo_proyectado"]
    assert acepta()
    p["libre"]-=1
    assert not acepta()
    p["libre"]+=1
    p["libre"]-=4096
    p["consumos"]["capturas_pcap_gz"]+=4096
    assert acepta()
    print("Doble offline conforme. Sin montaje ni ejecución operativa.")

if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Se requiere Python sin -O")
    parser = argparse.ArgumentParser()
    parser.add_argument("--verificar",action="store_true")
    args=parser.parse_args()
    r=calcular()
    if args.verificar:
        assert r==leer(D/"presupuesto.json")
        contrato_offline(r)
        for carpeta in (D,U):
            for linea in (carpeta/"SHA256SUMS").read_text().splitlines():
                h,n=linea.split("  ",1)
                assert hashlib.sha256((carpeta/n).read_bytes()).hexdigest()==h,n
        print("SHA-256, presupuesto y equivalencia verificados. Dictamen bloqueado.")
    else:
        print(json.dumps(r,indent=2,sort_keys=True))
