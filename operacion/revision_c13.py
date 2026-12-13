"""Decisión C13 sobre recibos de revisión. Sin permisos de lanzamiento ni de captura."""
import hashlib
import json
import math
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from fuente_sombra_c13 import unico

PROTOCOLO = "2e6209835a50cbab5a0d19f98b6d69f0a337a32db6bdb3c2f26a878b6603c096"
MODO = "c13_sombra_revision_1"
FASES = ("preflight", "vigia", "vigia", "final")
CITAS = (-25, 2, 304, 355)


def plan(t):
    if type(t) is not int or t < 1000:
        raise ValueError("T")
    return dict(modo=MODO, id="C13-REV-%d" % t, inicio=t, fin=t+310, protocolo=PROTOCOLO,
                citas=[t+x for x in CITAS])


def huella(obj):
    return hashlib.sha256(json.dumps(obj, sort_keys=True, separators=(",", ":"),
                                     allow_nan=False).encode()).hexdigest()


def recibo(p, i, datos):
    return dict(plan=huella(p), modo=MODO, indice=i, fase=FASES[i], datos=datos)


def numero(n):
    return type(n) in (int, float) and math.isfinite(n)


def entero(n):
    return type(n) is int and n >= 0


def sha(s):
    return isinstance(s, str) and bool(re.fullmatch("[0-9a-f]{64}", s))


def dict_seguro(v):
    return v if isinstance(v, dict) else {}


def evaluar(p, serie, etapa, completo=False):
    """La revisión conserva sus cuatro citas fijas, sin aceptar series operativas."""
    try:
        if huella(p) != huella(plan(p["inicio"])):
            raise ValueError
    except (TypeError, ValueError, KeyError, OverflowError):
        return dict(estado="insuficiente", fallos=[], faltas=["plan"], fuentes=[], habilita_captura=False)
    return validar_serie(p, serie, etapa, completo, FASES, MODO, huella(p))


def validar_serie(p, serie, etapa, completo, fases, modo, compromiso):
    """Predicado común. En operación las fechas son lecturas reales con cobertura auditada aparte."""
    faltas, fallos, fuentes = [], [], []
    def exigir(ok, causa):
        if not ok:
            faltas.append(causa)

    def positivo(ok, causa):
        if ok:
            fallos.append(causa)

    def resultado():
        return dict(estado="fallo" if fallos else "insuficiente" if faltas else "compatible",
                    fallos=fallos, faltas=faltas, fuentes=fuentes, habilita_captura=False)

    if not isinstance(serie, list) or not serie:
        faltas.append("serie")
        return resultado()
    exigir(len(serie) <= len(fases) and fases[min(len(serie), len(fases))-1] == etapa, "fase")
    if completo:
        exigir(len(serie) == len(fases), "denominador")
    base = ultimo = None
    for i, fila in enumerate(serie):
        k = "%d/" % i
        r = dict_seguro(fila)
        d = dict_seguro(r.get("datos"))
        if i >= len(fases):
            faltas.append(k+"extra")
            continue
        cita = p["citas"][i]
        exigir(r.get("plan") == compromiso and r.get("modo") == modo and r.get("fase") == fases[i]
               and entero(r.get("indice")) and r["indice"] == i, k+"identidad")
        a, b = d.get("inicio"), d.get("fin")
        tiempos = numero(a) and numero(b) and cita <= a <= cita+2 and a <= b <= cita+20
        exigir(tiempos, k+"plazo")

        def leer(obj, campo):
            rec = dict_seguro(obj.get(campo))
            u, v = rec.get("inicio"), rec.get("fin")
            if (not entero(rec.get("rc")) or rec["rc"] != 0 or "error" in rec
                    or rec.get("valor") is None):
                faltas.append(k+campo)
                return None
            exigir(tiempos and numero(u) and numero(v) and a-1 <= u <= v <= b+1,
                   k+campo+"/tiempo")
            return rec["valor"]

        def contador(obj, campo):
            n = leer(obj, campo)
            exigir(entero(n), k+campo+"/contador")
            positivo(entero(n) and n > 0, k+campo)

        s = dict_seguro(d.get("srvdmz"))
        contador(dict_seguro(d.get("dc1")), "dc1_nft_lineas")
        inventarios = [dict_seguro(leer(s, campo)) for campo in ("tables", "ruleset")]
        x, y = inventarios
        fuente = x.get("fuente")
        exigir(fuente in ("directa", "ausencia") and fuente == y.get("fuente")
               and sha(x.get("meta")) and x["meta"] == y.get("meta"), k+"inventarios")
        for inv in inventarios:
            n = inv.get("objetos")
            exigir(entero(n) and ((fuente == "ausencia" and n == 0)
                                  or (fuente == "directa" and n > 0)), k+"objetos")
        fuentes.append(fuente)
        exigir(fuente == fuentes[0], k+"cambio_fuente")
        if fuente == "ausencia":
            exigir("directos" not in s, k+"contradiccion")
        if fuente == "directa" or "directos" in s:
            for campo in ("srvdmz_limitados", "srvdmz_bloqueados", "agente_aplicar"):
                contador(dict_seguro(s.get("directos")), campo)

        for momento in ("antes", "despues"):
            e = dict_seguro(leer(s, momento))
            if base is None:
                base = e
            exigir(e == base and sha(e.get("instancia")) and sha(e.get("espacio"))
                   and entero(e.get("arranque")) and 0 < e["arranque"] <= p["citas"][0],
                   k+"instancia")
            for campo in ("activo", "mismo_espacio", "anterior_inactivo", "timer_inactivo"):
                exigir(e.get(campo) is True, k+campo)
            for campo in ("aplica_unidad", "aplica_proceso"):
                exigir(type(e.get(campo)) is bool, k+campo)
                positivo(e.get(campo) is True, k+campo)

        t = dict_seguro(leer(s, "traza"))
        positivo(entero(t.get("aplicaciones")) and t["aplicaciones"] > 0, k+"aplicacion")
        exigir(t.get("estable") is True and sha(t.get("archivo")) and sha(t.get("sha256")),
               k+"traza/identidad")
        if not all(entero(t.get(campo)) for campo in
                   ("lineas", "bytes", "invalidas", "historicas", "aplicaciones", "nuevas")):
            faltas.append(k+"traza/conteos")
            ultimo = None
            continue
        exigir(0 < t["lineas"] <= t["bytes"] <= 64*1024**2 and t["invalidas"] == 0
               and t["historicas"] + t["aplicaciones"] <= t["lineas"], k+"traza/formato")
        exigir(numero(t.get("salto")) and 0 <= t["salto"] <= 360, k+"traza/salto")
        z = t.get("ultima")
        exigir(numero(z) and tiempos and a-360 <= z <= b+1, k+"traza/vigencia")
        fin_traza = dict_seguro(s.get("traza")).get("fin")
        exigir(numero(z) and numero(fin_traza) and z <= fin_traza, k+"traza/futura")
        if i == 0:
            exigir(t.get("prefijo") == hashlib.sha256(b"").hexdigest() and t["nuevas"] == 0,
                   k+"traza/base")
        else:
            exigir(ultimo is not None and t.get("prefijo") == ultimo.get("sha256")
                   and sha(t.get("sha256")) and sha(t.get("archivo"))
                   and t["sha256"] != ultimo.get("sha256") and t["archivo"] == ultimo.get("archivo")
                   and t["bytes"] > ultimo["bytes"] and t["historicas"] == ultimo["historicas"]
                   and t["lineas"]-ultimo["lineas"] == t["nuevas"] > 0 and numero(z)
                   and numero(ultimo.get("ultima")) and z > ultimo["ultima"], k+"traza/continuidad")
        if fases[i] == "final":
            exigir(numero(z) and z >= p["fin"], k+"traza/extremo")
        ultimo = t
    return resultado()


def emitir(etapa):
    try:
        entrada = json.load(sys.stdin, object_pairs_hook=unico)
        r = evaluar(entrada["plan"], entrada["serie"], etapa, completo=etapa == "final")
    except (KeyError, ValueError, TypeError, OverflowError):
        r = evaluar(None, None, etapa)
    print(json.dumps(r, sort_keys=True))
    return {"compatible": 0, "fallo": 1, "insuficiente": 2}[r["estado"]]


if __name__ == "__main__":
    if sys.argv[1:] not in (["preflight"], ["final"]):
        sys.exit(2)
    sys.exit(emitir(sys.argv[1]))
