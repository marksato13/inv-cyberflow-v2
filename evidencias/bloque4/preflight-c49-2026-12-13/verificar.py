"""Reproduce el veto del corte C49. Sin red, captura, escrituras ni permisos administrativos."""
import sys
import hashlib
import json
from datetime import datetime
from pathlib import Path, PurePosixPath

if not __debug__:
    raise SystemExit("Ejecutar sin -O")
D = Path(__file__).resolve().parent
R = D.parents[2]
A = D.parent / "particionado-cierre-2026-12-11" / "admision-v10-cuota-20261213"
sys.path[:0] = [str(R / "operacion"), str(R / "generador")]
import programa
import presupuesto_vivo as pv
import criterios_prolongados as criterios
import suricata_stats

if sys.platform == "win32":
    pv.Path = PurePosixPath

def sha(f):
    return hashlib.sha256(f.read_bytes()).hexdigest()

def leer(n, carpeta=D):
    return json.loads((carpeta / (n + ".json")).read_bytes())

def verificar():
    meta, obs, pre, diag, fin = (leer(n) for n in ("alcance", "equipos", "preflight", "diagnostico", "parada"))
    plan, ref = leer("contrato", A), leer("lecturas", A)
    assert sha(A / "contrato.json") == meta["contrato_admision_sha256"]
    assert not plan["autoriza_captura"] and plan["estado_cuota"] == "comprobada"
    assert not any(meta[k] for k in ("guardia_confirmada","lanzador_invocado","trafico_experimental",
                                    "exclusion_modificada","reintentos_captura"))
    assert meta["ejecucion"] is None and meta["plan_efectivo_sha256"] is None
    ruta = R / "programas/captura-49h.json"
    assert sha(ruta) == meta["programa_sha256"] == plan["programa_sha256"]
    p = programa.cargar(ruta)
    semillas = [v for b in p["bloques"] for f in b["semillas"].values() for v in f.values()]
    assert [p["duracion_s"],len(p["jornadas"]),len(p["bloques"]),len(p["niveles"]),
            len(p["perfiles"]),len(semillas),len(set(semillas))] == [176400,7,14,40,6,252,252]
    assert set(obs) == set(ref) and len(obs) == 5
    for rol,v in obs.items():
        assert v["ntp"] == "yes" and not v["candado"] and not v["procesos"] and not v["diferencias"]
        assert v["python"] == ref[rol]["python"] and v["sha256"] == ref[rol]["sha256"]
        for ruta,h in v["sha256"].items():
            assert sha(R / ruta) == h, ruta
        if rol in ("dc1","srvdmz"):
            assert v["auxiliar"] == ref[rol]["auxiliar"] == sha(R/"operacion/retener_unidad_v10.py")
            assert not v["unidades"] and v["interfaz_up"] and v["auxiliar_seguro"]
            assert v["consulta_permisos"]["sudo_lista"] and not any(v["consulta_permisos"]["sudo_lista"].values())
        for k,m in v["montajes"].items():
            assert m["montado"] and m["dispositivo"] == ref[rol]["montajes"][k]["dispositivo"]
    assert sum(len(v["sha256"]) for v in obs.values()) == 56
    assert obs["dc1"]["registro"] == obs["dc1"]["sha256"]["servidor/registro_dns_v2.py"]
    assert obs["clientes"]["origenes"] == 6
    assert obs["bastion"]["transferencias_ok"] and obs["bastion"]["candado_rc"] == 0
    s = obs["sensor1"]
    assert len(s["cierres_libres"]) == 2
    q, pago = s["cuota"], plan["pago_verificado"]
    assert q["imagen"]["sectores"]*512 == pago["coste"] == 4294971392
    assert q["imagen"]["tamano"] == q["sectores_loop"]*512 == 2**32
    assert q["imagen"]["inodo"] == pago["inodo_imagen"] and q["dev"] == pago["dev_montaje"]
    assert q["sha_copia"] == pago["sha256_recibos"] and q["offset"] == 0
    assert q["util"] >= plan["cierre"]["minimo_util_bytes"] and q["filesystem"][0] == "ext4"
    assert {"rw","nodev","nosuid","noexec"} <= set(q["filesystem"][1].split(","))
    assert q["modo"] == "0o700" and q["imagen"]["modo"] == "0o600"
    assert all(q[n] for n in ("escribible","usuario_operador","grupo_operador","ruta_correcta","imagen_root"))
    e = s["eve"]
    assert e["ancla"] and e["inodo"] == plan["montajes"][0]["partidas"][2]["inodo_inicial"]
    assert 0 <= e["medida"]-datetime.fromisoformat(e["timestamp"]).timestamp() <= suricata_stats.ANTIGUEDAD_MAXIMA_S
    assert e["kernel_drops"] == 0
    assert pre["volumen_ok"] and all(pre["volumen"].values())
    lecturas = pre["mediciones"]
    assert len(lecturas) == 6 and sum(m["imagen_pagada"] for m in plan["montajes"]) == pago["coste"]
    # Última marca del lote, sin atribuir una hora de evaluación que no se registró por separado.
    resultado = pv.evaluar(plan, lecturas, None, max(m["epoch"] for m in lecturas.values()))
    assert resultado == pre["evaluacion"] and resultado["ok"]
    for m in plan["montajes"]:
        k = m["id"]
        x = resultado["montajes"][k]
        saldo = x["libre"] - x["umbral"]
        bruto = x["libre"] - x["reserva"] - m["restante"] - m["temporales"] - m["drenaje"]
        assert saldo >= bruto >= 0
        print(k, "saldo_vivo", saldo, "sin_creditos", bruto)
    a,b = pre["intervalo_preliminar"]
    assert b-a == 3600+150+176400+120+3600
    filas = pre["controles"]
    controles = {f["comprobacion"]:f["resultado"] for f in filas}
    assert len(filas) == len(controles) == 18
    fallos = sorted(k for k,v in controles.items() if v != "ok")
    assert fallos == ["exclusion_v1","span_destino_mtu","span_destino_velocidad","span_sesion"]
    assert pre["rc"] == 1 and pre["resumen"] == {"preflight":"fallo","fallos":len(fallos)}
    assert pre["avisos"]["identidad_cambio"] and diag["cambio"] and diag["rc"] == 255
    assert diag["oferta_distinta"] and diag["referencia_disponible"]
    assert controles["srvdmz_sets_vacios"] == "ok" and pre["avisos"]["consultas_sin_objeto"] == 2
    d = diag["aislamiento"]
    assert d["rc_lista_tablas"] == d["tablas_objetivo"] == 0
    assert [c["rc"] for c in d["lecturas"]] == [1,1] and all(c["valor"] is None for c in d["lecturas"])
    # Control unitario aislado del criterio instalado, con tiempo artificial. No es una muestra de campo.
    caso = {c["campo"]:c["valor"] for c in d["lecturas"]}
    caso.update(agente_aplicar=0,dc1_nft_lineas=0)
    def evaluar(f):
        return criterios.aislamiento({"inicio":0,"fin":1},[{"hasta_epoch":1,"aislamiento_v1":f}])
    _, falta = evaluar(caso)
    assert len(falta) == 2 and all(any(c["campo"] in txt for txt in falta) for c in d["lecturas"])
    assert not evaluar(dict.fromkeys(caso,0))[1]
    assert fin["instalado"] and fin["sha256"] == sha(R/"operacion/comprobar_parado.sh")
    assert not fin["candado"] and not diag["ejecuciones_c49"] and fin["rc"] == 1
    assert fin["resumen"] == dict(parado="indeterminado",fallos=0,no_verificados=1)
    assert [c["comprobacion"] for c in fin["controles"] if c["resultado"]!="ok"] == ["clientes_esxi"]
    x = fin["directa"]
    assert x["identidad"] and x["rc_pgrep"] == 1 and not x["error"] and x["carpeta"]
    assert not x["pids"] and not x["candado"] and not x["n_c49"]
    assert fin["fin"] < x["inicio"] and x["programa_sha256"] == plan["programa_sha256"]
    print("Preflight RC 1 | 4/18 fallos del script |", ", ".join(fallos))
    print("C13 |", " | ".join(falta))
    print("Parada formal indeterminada | Clientes directo sin procesos V2")
    print("BLOQUEADO ANTES DEL LANZADOR | 0 capturas iniciadas")

if __name__ == "__main__":
    verificar()
