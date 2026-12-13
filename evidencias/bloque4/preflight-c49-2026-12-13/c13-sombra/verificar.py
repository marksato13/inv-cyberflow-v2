"""Reproducción pública C13. No invoca SSH ni comandos de laboratorio."""
import hashlib
from contextlib import redirect_stdout
import io
import copy
import json
from pathlib import Path
import re
import sys

D = Path(__file__).resolve().parent
R = D.parents[3]
sys.path.insert(0, str(R/"operacion"))
import revision_c13 as banco
import aislamiento_c13 as estricto
import revisar_criterios as cierre
from fuente_sombra_c13 import unico


def comprobar(ok, nombre):
    if not ok:
        raise SystemExit("Discrepancia en " + nombre)


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def leer(nombre):
    return json.loads((D/nombre).read_bytes(), object_pairs_hook=unico)


def original(d):
    return (json.dumps(d, sort_keys=True, allow_nan=False)+"\n").encode()


def comprobar_estricto():
    for nombre in ("c13-candidato.json", "c13-instalado.json"):
        h = leer("../resolucion/"+nombre)
        rc = {k:r for x in h["filas"] for k,r in x["detalle"].items()}
        v = {k:r["valor"] for k,r in rc.items()}
        comprobar(v == dict(srvdmz_limitados=None, srvdmz_bloqueados=None,
                            agente_aplicar=0, dc1_nft_lineas=0), nombre)
        salida = io.StringIO()
        with redirect_stdout(salida):
            codigo = estricto.emitir("preflight", (v, rc))
        comprobar(codigo == h["rc"] == 11 and
                  [json.loads(x) for x in salida.getvalue().splitlines()] == h["filas"], nombre)
    print("C13 estricto histórico RC 11 en ambos cortes")


def contrapruebas(p, serie, filas):
    """Solo sobre copias en memoria de los recibos. No se confunden con hechos de campo."""
    for i in range(4):
        s = copy.deepcopy(serie)
        del s[i]["datos"]["srvdmz"]["ruleset"]
        d = banco.evaluar(p, s[:i+1], banco.FASES[i])
        comprobar(d["estado"] == "insuficiente", "inventario ausente")
        s[i]["datos"]["dc1"]["dc1_nft_lineas"]["valor"] = 1
        d = cierre.c13_revision(p, s, filas)
        comprobar(d["ok"] is False and d["fallos"] and d["faltas"], "precedencia")
    for i in range(2):
        d = cierre.c13_revision(p, serie, filas[:i]+filas[i+1:])
        comprobar(d["fuente"]["estado"] == "insuficiente", "hueco de supervisión")
    print("10 contrapruebas en memoria correctas")


def verificar():
    lineas = (D/"SHA256SUMS").read_text(encoding="utf8").splitlines()
    manifest = {}
    for l in lineas:
        h, n = l.split("  ", 1)
        p = (R/n).resolve()
        comprobar(n not in manifest and R in p.parents and sha(p.read_bytes()) == h, n)
        manifest[n] = h
    comprobar(sha((D/"PROTOCOLO.md").read_bytes()) == banco.PROTOCOLO, "protocolo")
    comprobar_estricto()
    linux = leer("linux.json")
    comprobar(all(manifest.get(n) == v for n,v in linux["huellas"].items()), "código Linux")
    comprobar(linux["rc"] == 0 and linux["pruebas"].strip().endswith("OK")
              and len(re.findall(r" \.\.\. ok$", linux["pruebas"], re.M)) == 66, "66 pruebas Linux")
    comprobar(sum(line.startswith("test_") and "test_revision_c13." in line
                  for line in linux["pruebas"].splitlines()) == 18, "pruebas de revisión")
    campo = leer("campo.json")
    r = campo["resumen"]
    p, serie, controles, filas = r["plan"], r["serie"], r["controles"], r["supervision"]
    comprobar(sha(original(r)) == campo["archivo"] == campo["huellas"]["resultado.json"], "original técnico")
    comprobar(campo["sin_captura"] and campo["codigo_intacto"] and not campo["stderr"], "banco")
    comprobar(p == banco.plan(p["inicio"]) and r["sha256"] == banco.huella(p)
              and r["fijado"] < p["citas"][0] and linux["fin"] < r["fijado"], "calendario")
    cabecera = {k:r[k] for k in ("plan", "sha256", "fijado")}
    comprobar(sha(original(cabecera)) == campo["huellas"]["plan.json"], "cabecera")
    comprobar(0 < len(serie) == len(controles) <= 4, "denominador")
    for i, (rec, control) in enumerate(zip(serie, controles)):
        fase = banco.FASES[i]
        decision = banco.evaluar(p, serie[:i+1], fase, completo=fase == "final")
        comprobar(control["indice"] == i and control["decision"] == decision, "decisión %d" % i)
        comprobar(rec["datos"]["fin"] <= control["fin"] <= p["citas"][i]+20, "plazo %d" % i)
        for nombre, obj in (("recibo", rec), ("control", control)):
            fichero = "%s-%d.json" % (nombre, i)
            comprobar(sha(original(obj)) == campo["huellas"][fichero], fichero)
        ok = decision["estado"] == "compatible"
        if fase == "vigia":
            comprobar(control["seguir"] is ok and control["detenido"] is not ok, "vigía")
        else:
            esperado = {"compatible":0,"fallo":1,"insuficiente":2}[decision["estado"]]
            comprobar(control["rc"] == esperado, "RC "+fase)
        comprobar(ok or i+1 == len(serie), "parada al primer veto")
        print(i, fase, decision["estado"], "fuente", decision["fuentes"][-1])
    if filas:
        comprobar(sha(b"".join(original(f) for f in filas)) == campo["huellas"]["supervision.jsonl"],
                  "registro del vigía")
    dictamen = cierre.c13_revision(p, serie, filas)
    comprobar(dictamen == r["cierre"] and dictamen["ok"] is not True
              and "exclusion_v1" in dictamen["faltas"], "cierre independiente")
    conforme = len(serie) == 4 and dictamen["fuente"]["estado"] == "compatible" and r["incidencia"] is None
    comprobar(conforme is r["compatible"] and campo["rc"] == (0 if conforme else 2), "resultado")
    if conforme:
        contrapruebas(p, serie, filas)
    print("Huellas verificadas", len(manifest))
    print("Fuente compatible", conforme, "C13 completo", dictamen["ok"], "habilita captura", False)
    print("Faltas", dictamen["faltas"], "fallos", dictamen["fallos"])


if __name__ == "__main__":
    verificar()
