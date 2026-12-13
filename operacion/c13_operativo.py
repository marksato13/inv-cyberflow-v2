"""C13 prospectivo V10. Cada corte se liga al ID, al SHA del contrato y al anterior."""
import datetime as dt
import hashlib
import json
import math
import os
from pathlib import Path
import re
import sys
import time

sys.path.insert(0, str(Path(__file__).resolve().parent))
import fases_v2 as fases
import fuente_sombra_c13 as fuente
import revision_c13 as comun

MODO = fases.POLITICA_C13["modo"]
FICHERO = "c13-serie.jsonl"


def cargar(raw):
    return json.loads(raw, object_pairs_hook=fuente.unico)


def contrato(e, ident, compromiso=None):
    raw = (e/"presupuesto-plan.json").read_bytes()
    h = hashlib.sha256(raw).hexdigest()
    if h != (e/"presupuesto-plan.sha256").read_text().strip() or (compromiso is not None and compromiso != h):
        raise ValueError("contrato_cambiado")
    p = cargar(raw)
    fases.contrato(p, fases.PROGRAMA)
    if p.get("c13") != fases.POLITICA_C13 or p.get("ejecucion") != ident:
        raise ValueError("id_o_politica")
    return p, h


def filas(archivo):
    raw = archivo.read_bytes()
    if not raw or not raw.endswith(b"\n"):
        raise ValueError("serie_truncada")
    return [cargar(l) for l in raw.splitlines()]


def cubre(regla, desde, hasta):
    try:
        if not isinstance(regla, str) or not regla.startswith("*@"):
            return False
        x, y = (dt.datetime.fromisoformat(t) for t in regla[2:].split("/"))
        return bool(x.tzinfo and y.tzinfo and x.timestamp() <= desde < hasta <= y.timestamp())
    except (TypeError, ValueError, OverflowError):
        return False


def estado(faltas, fallos, fuentes=None):
    return dict(estado="fallo" if fallos else "insuficiente" if faltas else "compatible",
                faltas=faltas, fallos=fallos, fuente=fuentes[-1] if fuentes else None)


def validar(serie, ident, sha, etapa, fin=None):
    """Mismo predicado de aislamiento. En campo importa el orden y la cobertura real."""
    if not serie or not isinstance(serie, list):
        return estado(["sin_serie"], [])
    fallos, faltas = [], []
    try:
        n = len(serie)
        final = etapa == "final"
        orden = ["inicial", "efectivo"][:n] + ["vigia"] * max(0, n-2)
        if final and n >= 4:
            orden[-1] = "final"
        if etapa not in ("inicial","efectivo","vigia","final") or etapa != orden[-1]:
            faltas.append("fase")
        if final and (not comun.numero(fin) or fin <= 0):
            faltas.append("extremo_final")
        marcas = [r["datos"]["inicio"] for r in serie]
        if not all(comun.numero(t) and t > 0 for t in marcas):
            raise ValueError
        for i, r in enumerate(serie):
            if r.get("id") != ident or r.get("anterior") != (comun.huella(serie[i-1]) if i else None):
                faltas.append("%d/enlace" % i)
            if i and (marcas[i] <= serie[i-1]["datos"]["fin"] or
                      (orden[i] != "final" and marcas[i]-marcas[i-1] > 360)):
                faltas.append("%d/tiempo" % i)
            a, b = r["intervalo"]
            if (not comun.entero(a) or not comun.entero(b) or a <= 0 or b-a < 176400
                    or a != serie[0]["intervalo"][0] or b > serie[0]["intervalo"][1]
                    or (i > 1 and b != serie[1]["intervalo"][1])):
                faltas.append("%d/intervalo" % i)
            ex = comun.dict_seguro(r.get("v1"))
            if ex.get("cubierto") is False:
                fallos.append("%d/exclusion_v1" % i)
            if ex.get("cubierto") is not True or ex.get("cambio") is not False or not cubre(ex.get("regla"), a-600, b+600):
                faltas.append("%d/recibo_v1" % i)
            if i and ex.get("regla") != serie[0]["v1"].get("regla"):
                faltas.append("%d/cambio_v1" % i)
        p = {"citas":marcas, "fin":fin if comun.numero(fin) else 0}
        d = comun.validar_serie(p, serie, etapa, final, orden, MODO, sha)
        fallos.extend(d["fallos"])
        faltas.extend(d["faltas"])
        if final and comun.numero(fin) and marcas[-1] < fin:
            faltas.append("final_anticipado")
        return estado(faltas, fallos, d["fuentes"])
    except (AttributeError, KeyError, TypeError, IndexError, ValueError, OverflowError):
        return estado(faltas+["registro_invalido"], fallos)


def tomar(e, ident, sha, etapa, ejecutar, intervalo=None, fin=None, obtener=fuente.adquirir):
    import fcntl
    p, h = contrato(e, ident, sha)
    if etapa not in ("inicial", "efectivo", "vigia", "final"):
        raise ValueError("etapa")
    ruta = e/FICHERO
    with ruta.open("xb" if etapa == "inicial" else "r+b") as f:
        fcntl.flock(f.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        serie = [] if etapa == "inicial" else filas(ruta)
        if etapa != "inicial" and not serie:
            raise ValueError("falta_base")
        if serie:
            previa = validar(serie, ident, h, serie[-1]["fase"])
            if previa["estado"] != "compatible" and etapa != "final":
                raise ValueError("veto_anterior")
        if etapa in ("vigia","final"):
            intervalo = serie[-1]["intervalo"]
        a, b = intervalo
        if type(a) is not int or type(b) is not int or not 0 < a < b:
            raise ValueError("intervalo")
        cursor = serie[-1]["datos"]["srvdmz"]["traza"]["valor"] if serie else None
        try:
            cmd = ("python3 -IB ~/cyberflow-v2/codigo/operacion/exclusion_v1.py --solo-lectura"
                   " --desde %d --hasta %d" % (a-600,b+600))
            ex = cargar(ejecutar(["ssh","sensor1",cmd]))
            if not isinstance(ex,dict) or set(ex)-{"cubierto","regla","cambio"}:
                raise ValueError
        except Exception as err:
            ex = dict(error=type(err).__name__)
        datos = obtener(cursor, ejecutar)
        r = dict(id=ident, plan=h, indice=len(serie), modo=MODO, fase=etapa, datos=datos,
                 intervalo=[a,b], v1=ex, anterior=comun.huella(serie[-1]) if serie else None)
        f.seek(0,2)
        f.write((json.dumps(r,sort_keys=True,allow_nan=False)+"\n").encode())
        f.flush()
        os.fsync(f.fileno())
        serie.append(r)
        d = validar(serie, ident, h, etapa, fin)
        return dict(modo=MODO, plan=h, indice=r["indice"], huella=comun.huella(r), **d)


def presente(e):
    if (e/FICHERO).exists():
        return True
    for nombre in ("presupuesto-plan.json","lanzamiento.json"):
        if (e/nombre).exists() and b'"c13"' in (e/nombre).read_bytes():
            return True
    return False


def auditar(e, ident, ctx=None, supervision=None):
    """Cierre desde recibos crudos, además de cotejar los acuses de cada consumidor."""
    faltas, fallos = [], []
    try:
        p, h = contrato(e, ident)
        serie = filas(e/FICHERO)
        lz = cargar((e/"lanzamiento.json").read_bytes())
        if (lz.get("ejecucion") != ident or lz.get("c13") != MODO or lz.get("presupuesto_sha256") != h
                or lz.get("codigo_version") != p.get("candidato")
                or p.get("autoriza_captura") is not True or lz.get("programa_sha256") != fases.PROGRAMA):
            faltas.append("identidad_lanzador")
        a, b = serie[1]["intervalo"]
        if a != lz["planificado"]["archivador_desde_epoch"] or b != lz["planificado"]["tope_epoch"]:
            faltas.append("intervalo_lanzador")
        real = lz["real"]
        pp, up = real["primer_paquete_epoch"], real["ultimo_paquete_epoch"]
        g0, g1 = real["generador_inicio_epoch"], real["generador_fin_epoch"]
        if not all(comun.numero(t) for t in (pp,up,g0,g1)) or not a <= pp <= g0 < g1 <= up <= b:
            faltas.append("intervalo_real")
        d = validar(serie, ident, h, "final", up)
        faltas.extend(d["faltas"])
        fallos.extend(d["fallos"])
        ex = cargar((e/"exclusion-v1.json").read_bytes())
        if (ex.get("cubierto") is not True or ex.get("cubria_antes") is not True
                or ex.get("cambio") is not False or not cubre(ex.get("regla"), math.floor(pp)-600, math.ceil(up)+600)
                or ex.get("regla") != serie[0]["v1"].get("regla")):
            faltas.append("exclusion_real_preexistente")
        for i, nom in enumerate(("preflight-lab-inicial.jsonl", "preflight-lab.jsonl")):
            pre = filas(e/nom)
            if (pre[-1] != dict(preflight="ok",fallos=0) or any(r.get("resultado") != "ok" for r in pre[:-1])
                    or sum(x.get("comprobacion") == "exclusion_v1" for x in pre) != 1):
                faltas.append(nom)
            acuses = [r["detalle"] for r in pre if r.get("comprobacion") == "c13_operativo"]
            if len(acuses) != 1 or not coincide(acuses[0], serie[i]):
                faltas.append("acuse_"+nom)
        for i, nombre in ((0,"inicio"),(-1,"fin")):
            texto = (e/("contadores-lab-"+nombre+".txt")).read_text()
            acuses = [cargar(l.split(" ",1)[1]) for l in texto.splitlines() if l.startswith("c13_operativo ")]
            if len(acuses) != 1 or not coincide(acuses[0],serie[i]):
                faltas.append("contadores_"+nombre)
        if ctx is not None:
            periodicas = serie[2:-1]
            if not isinstance(supervision,list) or len(supervision) != len(periodicas) or not periodicas:
                faltas.append("denominador_vigia")
            else:
                t = [ctx["inicio"]]
                anterior = None
                for r, fila in zip(periodicas,supervision):
                    x = r["datos"]["inicio"]
                    if not coincide(fila["c13_operativo"],r) or not 0 <= x-fila["hasta_epoch"] <= 60:
                        faltas.append("acuse_vigia")
                    if anterior is not None and not 300 <= fila["hasta_epoch"]-anterior <= 360:
                        faltas.append("cadencia_vigia")
                    anterior = fila["hasta_epoch"]
                    t.append(x)
                t.append(ctx["fin"])
                if (not all(comun.numero(x) for x in t) or any(not 0 <= y-x <= 360 for x,y in zip(t,t[1:]))
                        or serie[0]["datos"]["fin"] > t[0] or serie[-1]["datos"]["srvdmz"]["traza"]["valor"]["ultima"] < t[-1]):
                    faltas.append("cobertura_vigia")
        return estado(faltas,fallos,d.get("fuente") and [d["fuente"]])
    except (OSError, KeyError, AttributeError, ValueError, IndexError, TypeError, OverflowError):
        return estado(faltas+["evidencia_c13_ausente_o_invalida"],fallos)


def coincide(x,r):
    return (x.get("estado") == "compatible" and x.get("huella") == comun.huella(r)
            and x.get("plan") == r["plan"] and x.get("indice") == r["indice"] and x.get("modo") == MODO)


def main():
    import aislamiento_c13
    etapa, ruta, sha, *valores = sys.argv[1:]
    e = Path(ruta)
    if not re.fullmatch("[0-9a-f]{64}",sha):
        raise ValueError("sha")
    if etapa == "puerta":
        p, _ = contrato(e,e.name,sha)
        serie = filas(e/FICHERO)
        if (p.get("autoriza_captura") is not True or len(serie)!=2
                or validar(serie,e.name,sha,"efectivo")["estado"] != "compatible"
                or not 0 <= time.time()-serie[-1]["datos"]["inicio"] <= 360):
            raise ValueError("preflight_no_vigente")
        for i, nom in enumerate(("preflight-lab-inicial.jsonl","preflight-lab.jsonl")):
            pre = filas(e/nom)
            recibos = [x["detalle"] for x in pre if x.get("comprobacion") == "c13_operativo"]
            if (pre[-1] != dict(preflight="ok", fallos=0) or len(recibos)!=1
                    or not coincide(recibos[0],serie[i]) or any(x.get("resultado")!="ok" for x in pre[:-1])):
                raise ValueError("acuse_preflight")
        return 0
    if etapa == "inicio":
        contrato(e,e.name,sha)
        serie = filas(e/FICHERO)
        if len(serie)!=1:
            raise ValueError("base")
        d = dict(modo=MODO, plan=sha, indice=0, huella=comun.huella(serie[0]),
                 **validar(serie,e.name,sha,"inicial"))
    else:
        fin = None
        if etapa == "final":
            man = cargar((e/"manifiesto-archivador.json").read_bytes())
            if man["ejecucion"] != e.name:
                raise ValueError("manifiesto")
            fin = dt.datetime.fromisoformat(man["fin"].replace("Z","+00:00")).timestamp()
            if not 0 < fin <= time.time()+1:
                raise ValueError("fin")
            # Una sola lectura tras la guarda de traza, sin reintentar en caso de fallo.
            time.sleep(max(0,fin+45-time.time()))
        d = tomar(e,e.name,sha,etapa,aislamiento_c13.ssh,[int(x) for x in valores],fin)
    if etapa in ("inicial","efectivo"):
        print(json.dumps(dict(comprobacion="c13_operativo",detalle=d,
                              resultado={"compatible":"ok","fallo":"fallo","insuficiente":"no_verificado"}[d["estado"]])))
    else:
        print("c13_operativo",json.dumps(d,sort_keys=True))
    return 0 if d["estado"] == "compatible" else 11


if __name__ == "__main__":
    raise SystemExit(main())
