"""Diferencias de v10 en Linux, sin sudo, red ni sensores. No reproduce el programa."""
import contextlib
import io
import json
import os
import sys
from types import SimpleNamespace
from pathlib import Path
from unittest.mock import patch

d=Path(__file__).resolve().parent
r=d.parents[3]
sys.path[:0]=[str(r/k) for k in ("operacion","tests","captura","extraccion")]
import archivar_v2 as ar
import comparar_extremo as ce
import extraer_v2 as ex
import fases_v2 as f
import plan_cierre as pc
import presupuesto_vivo as pv
import vigilar_referencias as vr
import estado_global as eg
from test_comparar_extremo import base,pcap,sensor_de,CLIENTE

def rechazar(func):
    try:
        func()
    except ValueError as e:
        return str(e)
    raise AssertionError("se aceptó una entrada incorrecta")

def frontera():
    libres={k:x[3] for k,x in json.loads((d/"campo.json").read_bytes())["df"].items()}
    s=f.calcular(libres)
    plan=dict(version=1,politica_fases=10,programa_sha256=f.PROGRAMA,
        max_hueco_s=60,drenaje_max_s=1800,generacion_confirmacion_s=150,montajes=[],
        cierre=dict(raiz="/SIMULACION/cuota",montaje_reserva="/",imagen="/SIMULACION/archivo",
                    minimo_util_bytes=3376974740,cuota_agregada_fs=True,concurrencia=1,
                    cuota_bytes=4*f.G,imagen_bytes=4*f.G,ram_kib=4000000,plazo_s=1800,
                    reserva_bytes=s["sensor1"]["reserva"]))
    actual={}
    for i,(k,m) in enumerate(s.items()):
        h=None if k.startswith("bastion") else ("dcadmin@10.10.10.20" if k=="dc1" else k)
        resto=m["pico"]-(f.IMAGEN if k=="sensor1" else 0)
        plan["montajes"].append(dict(host=h,id=k,dispositivo=i+1,ruta="/SIMULACION",
            partidas=[dict(id="salida",provision=resto,inicial=0,ruta="/SIMULACION/salida")],
            libre_inicial=m["libre"],reserva_minima=m["reserva"],restante=resto,
            temporales=0,drenaje=0,max_consumo_bytes_s=100))
        actual[k]=dict(libre=m["reserva"]+resto,dispositivo=i+1,epoch=0,consumos={"salida":0})
    pc.contrato(plan)
    def evaluar():
        return pv.evaluar(plan,actual,None,0)
    assert evaluar()["ok"]
    fallos=[]
    for k in s:
        actual[k]["libre"]-=1
        fallo=evaluar()
        assert not fallo["ok"] and fallo["razones"]==[k+":espacio_insuficiente"]
        fallos.extend(fallo["razones"])
        actual[k]["libre"]+=1
    plan["cierre"]["reserva_bytes"]-=1
    fallos.append(rechazar(evaluar))
    plan["cierre"]["reserva_bytes"]+=1
    plan["montajes"].pop()
    fallos.append(rechazar(evaluar))
    return fallos

def integrar(out):
    out.mkdir()
    os.chdir(out)
    info={"fronteras":frontera()}
    # Una rotación completa entre dos nombres. La fuente nunca se retira.
    ring=out/"origen"
    ring.mkdir()
    campos=base()
    raw=pcap(sensor_de(campos))
    src=ring/"live-19700101000010.pcap"
    src.write_bytes(raw)
    (ring/"live-19700101000015.pcap").write_bytes(pcap([]))
    a=SimpleNamespace(raiz=out,ejecucion="acotada",limites_v10=True,anillo=ring,hasta_epoch=11)
    arc=ar.Archivador(a)
    arc.desde=9
    with patch.object(ar,"LIMITE_COLA",len(raw)-1):
        try:
            arc.pasada_pcap()
        except OSError as e:
            assert str(e)=="cola_anillo_excedida"
        else:
            raise AssertionError("cola no acotada")
    arc.pasada_pcap()
    assert src.read_bytes()==raw and arc.bytes_pcap==len(raw)
    inventario=json.loads((arc.dir/"inventario.jsonl").read_bytes())
    assert inventario["sha256"]==ar.sha256(src)
    arc.eve_out.close()
    arc.ev.close()
    arc.inv.close()
    info["rotacion"]=dict(sha256=inventario["sha256"],exceso_cola_rechazado=True,
                          bytes=arc.bytes_pcap,gz=arc.bytes_gz)
    # Salidas idénticas cambiando únicamente el destino temporal. Parcial ajeno intacto.
    q=out/"cuota-tecnica"
    q.mkdir()
    previo=q/"anterior.parcial"
    previo.write_bytes(b"anterior")
    ex.procesar(arc.dir,out/"normal",{CLIENTE},[])
    with patch.dict(os.environ,CF_AUXILIAR_V10=str(q)):
        ex.procesar(arc.dir,out/"acotado",{CLIENTE},[])
    assert (out/"normal/filas.csv").read_bytes()==(out/"acotado/filas.csv").read_bytes()
    assert list(q.iterdir())==[previo] and previo.read_bytes()==b"anterior"
    info["extraccion"]=dict(sha256=ar.sha256(out/"acotado/filas.csv"),parcial_intacto=True)
    (out/"extremo.pcap").write_bytes(pcap(campos))
    opts=["--extremo","extremo.pcap","--sensor",str(arc.dir/"pcap"),"--margen-s","0"]
    with contextlib.redirect_stdout(io.StringIO()):
        assert ce.main(opts+["--salida","base.json"])==0
        assert ce.main(opts+["--alcance-v10","--temporales",str(q),"--salida","actual.json"])==0
    nuevo=json.loads(Path("actual.json").read_bytes())
    historico=json.loads(Path("base.json").read_bytes())
    assert nuevo.pop("max_eventos_conexion")==len(campos) and nuevo==historico
    assert previo.read_bytes()==b"anterior"
    info["alcance"]=dict(eventos=len(campos),salida_historica_identica=True)
    # Desbordar únicamente el contador de capacidad no borra los denominadores.
    ext={"captura_extremo":{"paquetes":f.TOPES["extremo"]},"max_eventos_conexion":f.TOPES["mayor_conexion"]}
    cop={"denominadores":{"tramas_en_poblacion":f.TOPES["en_poblacion"]}}
    recibo=dict(ejecucion="id",confirmado=True,rc=0,estado="completa")
    assert not f.revisar(cop,ext,recibo,"id")
    ext["max_eventos_conexion"]+=1
    assert f.revisar(cop,ext,recibo,"id")==["fuera_de_alcance:mayor_conexion"]
    assert f.revisar(cop,ext,{},"id")==["contencion_sin_confirmar"]
    e=out/"ejecucion"
    e.mkdir()
    (e/"lanzamiento.json").write_text(json.dumps(dict(contencion_v10=True,programa_sha256=f.PROGRAMA)))
    (arc.dir/"contencion.json").write_text(json.dumps(recibo))
    (out/"calidad-extremo.json").write_text(json.dumps(ext))
    (out/"calidad-copias-espejo.json").write_text(json.dumps(cop))
    (e/"referencia-fallida").touch()
    fallo=eg.evaluar("id",out,e,arc.dir)
    assert fallo["global"]=="no_aprobada" and "fuera_de_alcance:mayor_conexion" in fallo["motivos"]
    assert "contencion:referencia_no_confirmada" in fallo["motivos"]
    info["dictamen_negativo"]=fallo["global"]
    # No se contacta con ninguna referencia.
    a=SimpleNamespace(contencion_v10=True,salida=out/"ref.jsonl",ejecucion="V2-PRUEBA",
        generador_desde=1,generador_hasta=2,minimo_gb_srvdmz=1,minimo_gb_dc1=1)
    ordenes=[]
    def doble(h,c):
        ordenes.append(c)
        if "systemctl stop" in c:
            return 0,""
        return (0,"vivo 30 1") if h=="srvdmz" else (0,"active 50 50 35000000000")
    vr.Vigilante(a,ejecutor=doble,reloj=lambda:1).paso()
    assert (out/"referencia-fallida").exists()
    assert [c for c in ordenes if "stop" in c]==["sudo -n systemctl stop cf-v2-ext-v2-prueba"]
    info["solo_unidad_propia"]=True
    info["python"]=sys.version.split()[0]
    print(json.dumps(info,indent=2,sort_keys=True))

if __name__=="__main__":
    integrar(Path(sys.argv[1]).resolve())
