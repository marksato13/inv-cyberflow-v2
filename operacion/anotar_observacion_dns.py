"""Vincula marcas DNS a aristas observadas sin corregir tiempos ni evaluar C10."""
import argparse
from bisect import bisect_left
import hashlib
import json
import math
from pathlib import Path
from observacion_intervalos import Auditor, MODO


def sha(ruta):
    h=hashlib.sha256()
    with Path(ruta).open('rb') as f:
        for bloque in iter(lambda:f.read(1024*1024),b''):h.update(bloque)
    return h.hexdigest()


def indice(ruta, desde, hasta):
    auditor = Auditor()
    aristas = []
    with Path(ruta).open(encoding="utf-8") as f:
        for linea in f:
            d = json.loads(linea)
            auditor.consumir(d)
            c = (d.get("observacion") or {}).get("comparacion_entrante")
            if c and c["wall_extremos_ns"][0] <= c["wall_extremos_ns"][1]:
                aristas.append(c)
    # Solo consultas sobre evidencia íntegra/reproducida; un fallo no desaparece.
    resumen = auditor.resumen(desde, hasta, exigir_cierre=True)
    ordenadas = all(a["wall_extremos_ns"][1] <= b["wall_extremos_ns"][1]
                    for a,b in zip(aristas,aristas[1:]))
    return resumen, aristas if ordenadas else []


def anotar(calidad, programa, inicio, indices):
    resultados = []
    limites = {h:[c["wall_extremos_ns"][1] for c in xs[1]] for h,xs in indices.items()}
    for fila in calidad["por_transaccion"]:
        instantes = fila.get("instantes") or {}
        t = instantes.get("generador_inicio")
        bloques = [b["id"] for b in programa.get("bloques", []) if
                   isinstance(t,(int,float)) and not isinstance(t,bool) and
                   b["inicio_s"] <= t-inicio < b["fin_s"]]
        marcas = {}
        for host, claves in (("sensor",("sensor1_consulta_primera","sensor1_respuesta_primera")),
                            ("dc1",("dc1_consulta","dc1_respuesta"))):
            resumen, aristas = indices[host]
            extremos = limites[host]
            for clave in claves:
                valor = instantes.get(clave)
                cs = []
                if isinstance(valor,(int,float)) and not isinstance(valor,bool) and math.isfinite(valor):
                    ns = round(valor*1e9)
                    j = bisect_left(extremos, ns)
                    while j < len(aristas) and aristas[j]["wall_extremos_ns"][0] <= ns:
                        if ns <= aristas[j]["wall_extremos_ns"][1]: cs.append(aristas[j])
                        j += 1
                marcas[clave] = {"marca_original": valor, "aristas": cs,
                    "estado": "asociacion_observada" if cs and resumen["ok"] else "indeterminada"}
        resultados.append({"ejecucion_id":fila.get("ejecucion_id"),
            "transaccion_id":fila.get("transaccion_id"), "entidad":fila.get("entidad"),
            "perfil":fila.get("perfil"), "bloque_observado":bloques[0] if len(bloques)==1 else None,
            "marcas":marcas})
    return {"protocolo":MODO,"por_transaccion":resultados,"filas_fuente":len(calidad["por_transaccion"]),
            "vigilantes":{k:v[0] for k,v in indices.items()},
            "c10_formal":"no_evaluado_ni_modificado",
            "limite":"asociacion por marcas originales de cada host; no cota causal ni correccion de reloj"}


if __name__ == "__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for n in ("control","calidad","programa","lanzamiento","sensor","dc1","salida"):
        p.add_argument(n,type=Path)
    a=p.parse_args()
    if a.salida.exists():p.error("no sobrescribir evidencia")
    leer=lambda r:json.loads(r.read_text(encoding="utf-8-sig"))
    cfg=leer(a.control)
    if cfg.get("regla") != MODO:p.error("modo prospectivo separado requerido")
    indices={k:indice(getattr(a,k),cfg["desde_epoch"],cfg["hasta_epoch"]+32) for k in ("sensor","dc1")}
    r=anotar(leer(a.calidad),leer(a.programa),leer(a.lanzamiento)["real"]["generador_inicio_epoch"],indices)
    r["fuentes"]={n:{"ruta":str(getattr(a,n)),"sha256":sha(getattr(a,n))}
                  for n in ("control","calidad","programa","lanzamiento","sensor","dc1")}
    a.salida.write_text(json.dumps(r,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
