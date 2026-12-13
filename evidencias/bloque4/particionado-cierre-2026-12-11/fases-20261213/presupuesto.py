"""Reproduce el corte v10. Sólo lectura, sin órdenes de laboratorio."""
import hashlib
import json
import sys
from pathlib import Path
from datetime import datetime

D=Path(__file__).resolve().parent
R=D.parents[3]
sys.path.insert(0,str(R/"operacion"))
import fases_v2 as f

def leer(p):
    return json.loads(p.read_bytes())

def resultado():
    base=leer(D.parent/"capacidad-20261212/presupuesto.json")
    antes=leer(D/"campo.json")
    campo=leer(D/"campo-final.json")
    altas=sum(campo["du_bastion_datos_bytes"].values())
    assert altas==antes["df"]["bastion-datos"][3]-campo["df"]["bastion-datos"][3]
    integracion=leer(D/"integracion-linux.json")
    assert len(integracion["fronteras"])==8 and integracion["extraccion"]["parcial_intacto"]
    assert integracion["rotacion"]["exceso_cola_rechazado"] and integracion["alcance"]["salida_historica_identica"]
    assert integracion["dictamen_negativo"]=="no_aprobada" and integracion["solo_unidad_propia"]
    rc=leer(D/"recibos-linux.json")
    assert rc["confirmacion_con_dos_recibos"] and rc["testigo_intacto"] and rc["parada_previa_al_piso"]
    assert (rc["rc_observador"],rc["rc_al_perder_tutor"])==(-15,-9)
    assert all(rc[k]=="no_aprobada" for k in ("otro_pid","rc_fallido","sin_rc","senal","unidad_descargada"))
    lector=leer(D/"lectores-linux.json")
    parada=leer(D/"parada-linux.json")
    assert not lector["bloqueos"] and len(lector["lectores"])==6
    for k,v in lector["lectores"].items():
        assert v["registros_o_ficheros"]==(4 if k=="indice_verificacion" else 32768)
        assert not any(v[h] for h in ("write_bytes","wchar","syscw"))
    for k in ("persistente","lento","sin_canal","sin_activacion"):
        x=parada[k]
        assert x["confirmado"] and x["rc"]==-9 and x["estado"]=="incompleta"
        assert x["inventario_conservado"] and x["estable_tras_wait"] and x["bytes_parcial"]>0
    assert parada["testigo_intacto"] and parada["limite"]["exceso_rechazado"]
    assert parada["clientes"]["codigos"]=={"P1":-9} and parada["normal"]["rc"]==0
    plan=R/"programas/captura-49h.json"
    assert hashlib.sha256(plan.read_bytes()).hexdigest()==f.PROGRAMA
    assert leer(plan)["duracion_s"]==176400
    montajes=f.calcular({k:r[3] for k,r in campo["df"].items()})
    for k,m in montajes.items():
        minimo=m["libre_necesario"]
        assert minimo-f.reserva(minimo,k)>=m["pico"]>minimo-1-f.reserva(minimo-1,k)
        m["variacion_libre_v9"]=m["libre"]-base["montajes"][k]["libre"]
        previo,final=antes["df"][k],campo["df"][k]
        t=lambda x:datetime.strptime(x[0],"%H:%M:%S")
        dt=int((t(final)-t(previo)).total_seconds())
        assert dt>0 and previo[1]==final[1]
        neto=previo[3]-final[3]
        tecnico=altas if k=="bastion-datos" else 0
        m["intervalo_contrastado"]=dict(segundos=dt,consumo_neto=neto,tecnico_ya_pagado=tecnico,
            proyeccion_lineal_neto_4h_sin_tecnico=f.ceil(max(0,neto-tecnico)*14400,dt))
        m["continuidad_4h"]=sum(x["bytes"] for n,x in m["partidas"].items() if n.startswith("continuidad_"))
        m["desglose_continuidad"]={n[12:]:dict(base_49h=m["partidas"][n[12:]]["bytes"],
            cuatro_horas=x["bytes"]) for n,x in m["partidas"].items() if n.startswith("continuidad_")}
        m["sensibilidad_8h_saldo"]=m["saldo"]-m["continuidad_4h"]
        if k in ("srvdmz","bastion-raiz"):
            nominal=2*f.G
            adicional=nominal*9//10
            nuevo=m["libre"]+adicional
            m["alternativa_no_requerida"]=dict(adicional_nominal=nominal,util_supuestamente_adicional=adicional,
                reserva=f.reserva(nuevo,k),saldo=nuevo-f.reserva(nuevo,k)-m["pico"])
    s=montajes["sensor1"]
    old=base["montajes"]["sensor1"]
    sin=old["consumo"]-old["partidas"]["temporales_cierre_cota"]-old["parada"]
    assert sin==71955409164
    assert s["pico"]==sin+f.DNS+s["continuidad_4h"]
    piloto=leer(D.parent.parent/"piloto-integrado-2026-11-29/sensibilidad-presupuesto-revisada.json")
    historial=leer(D.parent.parent/"cierre-prolongado-2026-12-11/presupuesto-49h-v5.json")
    mezcla=leer(D.parent/"capacidad-20261212/mezcla-linux/entradas.json")["conteos"]
    virtual=leer(D.parent/"resolucion-20261212/planificacion-49h-sin-red.json")["perfiles"]
    assert sum(x["dns"] for x in virtual.values())==mezcla["consultas"]==mezcla["respuestas"]==24685
    assert f.TOPES["extremo"]==4097362+mezcla["extremo"]
    assert f.TOPES["en_poblacion"]==8194724+mezcla["sensor"]-2*mezcla["fondo"]
    assert 19077227*60*49==56087047380
    return dict(version=10,dictamen="bloqueado",autoriza_captura=False,programa=f.PROGRAMA,
        montajes=montajes,orden_fases=f.FASES,senales_de_revision=f.TOPES,
        tecnicos_pagados_bastion=altas,
        referencias_tasa=dict(maximos_piloto=piloto["maximos_observados"],
            reposo_h=historial["crecimiento_en_reposo_bytes_h"],bruto_por_minuto=19077227,
            eve_por_minuto=360527,bruto_proyectado=19077227*60*49),
        contencion=dict(activacion_s=3600,permiso_clientes_s=90,primer_permiso_s=120,
            term_clientes_s=15,pulso_archivo_s=150,term_archivo_s=30,recoleccion_s=5,
            referencia_vida_s=176400+3600,referencia_parada_s=15,
            retraso_extra_por_espera_controlador_bytes=0,
            modo="Topes inclusivos. Continuidad ordinaria durante 4 h. Sin garantía física anticipada."),
        sensor_puente=dict(v9=old["consumo"],retirar_gzip_integral=old["partidas"]["temporales_cierre_cota"],
            retirar_esperas=old["parada"],remanente=sin,segundo_fichero_dns=f.DNS,
            continuidad=s["continuidad_4h"],v10=s["pico"]),
        entrada_sintetica=dict(bruto=sum(x["bruto"] for x in lector["ficheros"]),
            gzip=sum(x["gz"] for x in lector["ficheros"])),
        cuota=dict(host=f.IMAGEN,logico=4*f.G,minimo_interno=3376974740,
                   coste_incremental_si_ya_pagada=0),
        advertencia="Saldos sujetos a topes, libre inicial y contención verificados. No autoriza operaciones.")

if __name__=="__main__":
    if not __debug__:
        raise SystemExit("Python sin -O requerido")
    raw=(json.dumps(resultado(),sort_keys=True,indent=2)+"\n").encode()
    if sys.argv[1:]==["--verificar"]:
        assert raw==(D/"presupuesto.json").read_bytes()
        for line in (D/"SHA256SUMS").read_text().splitlines():
            h,n=line.split("  ",1)
            assert hashlib.sha256((R/n).read_bytes()).hexdigest()==h,n
        print("OK: fases, saldos, fronteras, mediciones y hashes. BLOQUEADO.")
    else:
        sys.stdout.buffer.write(raw)
