#!/usr/bin/env python3
"""Registro auditable de filas y transacciones del extracto del piloto conservado."""
import argparse
import collections
import csv
import hashlib
import json
from datetime import datetime, timedelta, timezone
from pathlib import Path


def sha(ruta):
    return hashlib.sha256(ruta.read_bytes()).hexdigest()


def resumen(paquete):
    ejecucion = "V2-PILOTO-20261129T204311Z"
    raiz = paquete / "pruebas" / ejecucion
    meta = raiz / "extraccion" / "ventanas_meta.csv"
    prog = raiz / "generador" / ejecucion / "programa.json"
    inventario = raiz / "extraccion" / "inventario_ips.json"
    programa = json.loads(prog.read_text(encoding="utf-8"))
    bloques = {b["id"]: b for b in programa["bloques"]}
    # El t0 efectivo se toma del registro del lanzamiento, nunca de la estimación del programa.
    lanzamiento = raiz / "registros" / "lanzamiento.json"
    lanzamiento_datos = json.loads(lanzamiento.read_text(encoding="utf-8"))
    t0_epoch = lanzamiento_datos["real"]["generador_inicio_epoch"]
    t0 = datetime.fromtimestamp(t0_epoch, timezone.utc)
    filas = collections.defaultdict(lambda: collections.Counter())
    intervalos = {}
    with meta.open(encoding="utf-8", newline="") as f:
        for v in csv.DictReader(f):
            perfil = v["perfil"]
            if perfil not in programa["perfiles"]:
                continue
            exclusion = v["motivos_exclusion"] or "ninguna"
            k = (v["entidad_ip"], perfil, v["bloque_id"], v["particion"],
                 v["nivel"], exclusion)
            c = filas[k]
            c["filas"] += 1
            c["filas_excluidas" if v["excluir_entrenamiento"].lower() == "true" else "filas_utiles"] += 1
            c["paquetes"] += int(v["n_paquetes_ventana"])
            c["eventos_l7"] += int(v["n_eventos_l7_ventana"])
            c["ventanas_con_tx"] += int(int(v["tx_en_ventana"]) > 0)
            c["tx_en_ventana"] += int(v["tx_en_ventana"])
            a, b = intervalos.get(k, (v["ventana_inicio_utc"], v["ventana_cierre_utc"]))
            intervalos[k] = (min(a, v["ventana_inicio_utc"]), max(b, v["ventana_cierre_utc"]))
    transacciones = collections.defaultdict(lambda: collections.Counter())
    fuentes = {"ventanas_meta.csv": sha(meta), "programa.json": sha(prog),
               "lanzamiento.json": sha(lanzamiento), "inventario_ips.json": sha(inventario)}
    for perfil in programa["perfiles"]:
        ruta = raiz / "generador" / ejecucion / ("transacciones-%s.jsonl" % perfil)
        fuentes[ruta.name] = sha(ruta)
        with ruta.open(encoding="utf-8") as f:
            for linea in f:
                x = json.loads(linea)
                bloque = bloques.get(x.get("bloque_id"))
                if not bloque:
                    continue
                k = (x["origen_ip"], perfil, bloque["id"], x["particion"], x["nivel"])
                c = transacciones[k]
                c["iniciadas"] += 1
                c["correctas"] += int(x.get("coincide") is True)
                c["dns"] += int(x.get("protocolo") == "dns")
                c["en_guarda_e1"] += int(float(x["inicio_t_s"]) < bloque["inicio_s"] + 230)
    filas_salida = []
    for k, c in sorted(filas.items()):
        b = bloques.get(k[2])
        primero, ultimo = intervalos[k]
        filas_salida.append(dict(zip(("entidad_ip", "perfil", "bloque", "particion", "nivel", "exclusion"), k),
                                 intervalo_bloque_utc=([(t0 + timedelta(seconds=b[z])).isoformat()
                                                        for z in ("inicio_s", "fin_s")] if b else None),
                                 primera_fila_utc=primero, ultima_fila_utc=ultimo, **c))
    tx_salida = [dict(zip(("entidad_ip", "perfil", "bloque", "particion", "nivel"), k), **c)
                 for k, c in sorted(transacciones.items())]
    inv = json.loads(inventario.read_text(encoding="utf-8"))
    poblacion = [dict(ip=x["ip"], regla=x["regla"], paquetes=x["paquetes"],
                      bytes_ip=x["bytes_ip"], primero_utc=x["primero_utc"],
                      ultimo_utc=x["ultimo_utc"]) for x in inv]
    return {"ejecucion": ejecucion, "tipo": "validacion_tecnica_piloto",
            "t0_utc": t0.isoformat(), "fuentes_sha256": fuentes,
            "bloques": [{"id": b["id"], "particion": b["particion"],
                         "inicio_s": b["inicio_s"], "fin_s": b["fin_s"]}
                        for b in programa["bloques"]],
            "filas_por_entidad_perfil_bloque_particion_nivel_exclusion": filas_salida,
            "transacciones_por_entidad_perfil_bloque_particion_nivel": tx_salida,
            "inventario_entidades": poblacion,
            "totales": {"filas": sum(x["filas"] for x in filas_salida),
                        "filas_utiles": sum(x.get("filas_utiles", 0) for x in filas_salida),
                        "transacciones": sum(x["iniciadas"] for x in tx_salida),
                        "tx_correctas": sum(x["correctas"] for x in tx_salida)}}


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("paquete", type=Path)
    p.add_argument("salida", type=Path)
    a = p.parse_args()
    a.salida.write_text(json.dumps(resumen(a.paquete), ensure_ascii=False, indent=2) + "\n",
                        encoding="utf-8")
