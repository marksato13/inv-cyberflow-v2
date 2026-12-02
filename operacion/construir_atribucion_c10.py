#!/usr/bin/env python3
"""Fija cotas antes de ejecutar y construye entrada diagnóstica desde fuentes V2.

No infiere cotas del piloto ni altera C10. Una fuente/cota insuficiente produce
un registro de indeterminación, nunca una entrada parcialmente seleccionada.
"""
import argparse
import hashlib
import json
import math
import time
from pathlib import Path


COTAS = ("u_aparente_q_ms", "u_aparente_r_ms", "u_t_s",
         "u_posicion_s", "deriva_relativa_max_ppm", "max_gap_anclas_s")


def sha(ruta):
    return hashlib.sha256(ruta.read_bytes()).hexdigest()


def leer(ruta):
    return json.loads(ruta.read_text(encoding="utf-8-sig"))


def numero(x):
    return isinstance(x, (int, float)) and not isinstance(x, bool) and math.isfinite(x)


def fijar(config, programa, protocolo, ahora=None):
    ahora = time.time() if ahora is None else ahora
    cotas = config.get("cotas") or {}
    if set(cotas) != set(COTAS):
        raise ValueError("plantilla de cotas incompleta")
    fijadas = {}
    for nombre in COTAS:
        dato = cotas[nombre]
        valor = dato.get("valor")
        fuente = dato.get("fuente")
        if valor is not None and (not numero(valor) or valor < 0 or
                                  not dato.get("fundamento") or not fuente):
            raise ValueError(nombre + ": valor sin fundamento/fuente")
        if nombre == "max_gap_anclas_s" and valor is not None and not 0 < valor <= 60:
            raise ValueError("separación máxima fuera del protocolo")
        origen = Path(fuente) if fuente else None
        if origen and not origen.is_file():
            raise ValueError(nombre + ": evidencia de cota ausente")
        fijadas[nombre] = {"valor": valor, "fundamento": dato.get("fundamento"),
                           "fuente": fuente, "fuente_sha256": sha(origen) if origen else None}
    return {"version": "atribucion-c10-fijacion-v1", "fijado_epoch": ahora,
            "programa_sha256": sha(programa), "protocolo_sha256": sha(protocolo),
            "cotas": fijadas,
            "limite": "fijación anterior; no contiene muestras ni manifiestos posteriores"}


def registrar(fijacion, ruta, ahora=None):
    ahora = time.time() if ahora is None else ahora
    if fijacion.get("version") != "atribucion-c10-fijacion-v1" or not numero(
            fijacion.get("fijado_epoch")) or ahora <= fijacion["fijado_epoch"]:
        raise ValueError("fijación ilegible o aún no anterior al registro")
    return {"version": "atribucion-c10-registro-previo-v1",
            "registrado_epoch": ahora, "fijacion_sha256": sha(ruta),
            "programa_sha256": fijacion["programa_sha256"],
            "protocolo_sha256": fijacion["protocolo_sha256"],
            "uso": "conservar en el preflight del bastión antes del inicio"}


def construir(fijacion, registro, calidad, programa, lanzamiento, anclas, continuidad,
              rutas, protocolo):
    errores = []
    t0 = (lanzamiento.get("real") or {}).get("generador_inicio_epoch")
    if fijacion.get("version") != "atribucion-c10-fijacion-v1":
        errores.append("versión de fijación desconocida")
    if not numero(t0) or not numero(fijacion.get("fijado_epoch")) or fijacion["fijado_epoch"] >= t0:
        errores.append("fijación no anterior al inicio real")
    if (registro.get("version") != "atribucion-c10-registro-previo-v1" or
            not numero(registro.get("registrado_epoch")) or not numero(t0) or
            not numero(fijacion.get("fijado_epoch")) or not
            fijacion["fijado_epoch"] < registro["registrado_epoch"] < t0 or
            registro.get("fijacion_sha256") != sha(rutas["fijacion"]) or
            registro.get("programa_sha256") != fijacion.get("programa_sha256") or
            registro.get("protocolo_sha256") != fijacion.get("protocolo_sha256")):
        errores.append("registro de fijación previo ausente, tardío o distinto")
    if (fijacion.get("programa_sha256") != sha(rutas["programa"]) or
            lanzamiento.get("programa_sha256") != fijacion.get("programa_sha256")):
        errores.append("hash del programa distinto de fijación/lanzamiento")
    if fijacion.get("protocolo_sha256") != sha(protocolo):
        errores.append("protocolo cambió después de fijarlo")
    if calidad.get("parametros", {}).get("pcap_dc1") is not True or calidad.get(
            "parametros", {}).get("registro_v1") is not False:
        errores.append("contraste DNS no acredita PCAP DC1 V2")
    filas = calidad.get("por_transaccion")
    if not isinstance(filas, list) or not filas:
        errores.append("población DNS ausente")
        filas = []
    ide = lanzamiento.get("ejecucion")
    if any(r.get("ejecucion_id") != ide for r in filas):
        errores.append("filas DNS de otra ejecución")
    if len({r.get("transaccion_id") for r in filas}) != len(filas):
        errores.append("transacciones DNS duplicadas")
    cotas = fijacion.get("cotas") or {}
    for nombre in COTAS:
        d = cotas.get(nombre) or {}
        fuente = Path(d["fuente"]) if d.get("fuente") else None
        if (not numero(d.get("valor")) or d["valor"] < 0 or
                not d.get("fundamento") or not fuente or not fuente.is_file() or
                sha(fuente) != d.get("fuente_sha256")):
            errores.append(nombre + ": cota/fuente previa no acreditada")
    if not isinstance(anclas.get("anclas"), list) or len(anclas["anclas"]) < 2:
        errores.append("anclas posteriores insuficientes")
    if continuidad.get("estado") != "verificada" or not continuidad.get("evidencia"):
        errores.append("continuidad posterior insuficiente")
    bloques = programa.get("bloques")
    niveles = programa.get("niveles")
    if not isinstance(bloques, list) or not isinstance(niveles, list) or not bloques:
        errores.append("programa sin bloques/niveles")
    if errores:
        return {"estado": "atribucion_indeterminada", "motivos": errores,
                "c10_formal": "no_evaluado_ni_modificado"}
    por_bloque = {b["id"]: {"id": b["id"], "duracion_s": b["fin_s"] - b["inicio_s"],
                            "dns": []} for b in bloques}
    for r in filas:
        instante = (r.get("instantes") or {}).get("generador_inicio")
        perfil = r.get("perfil")
        if not numero(instante) or perfil not in programa.get("perfiles", {}):
            errores.append(str(r.get("transaccion_id")) + ": inicio/perfil ilegible")
            continue
        pos_global = instante - t0
        candidatos = [b for b in bloques if b["inicio_s"] <= pos_global < b["fin_s"]]
        if len(candidatos) != 1:
            errores.append(str(r.get("transaccion_id")) + ": bloque no unívoco")
            continue
        b = candidatos[0]
        u_pos = cotas["u_posicion_s"]["valor"]
        nivel = [n for n in niveles if n["inicio_s"] <= pos_global - u_pos and
                 pos_global + u_pos < n["fin_s"]]
        nivel_perfil = nivel[0].get("perfiles", {}).get(perfil) if len(nivel) == 1 else None
        condicion = "ON" if perfil == "P6" else "no_aplica"
        destino = programa.get("destinos", {}).get("dns_servidor")
        estrato = (f"{perfil}|{nivel_perfil}|{condicion}|{destino}"
                   if nivel_perfil and destino else None)
        i = r.get("instantes") or {}
        por_bloque[b["id"]]["dns"].append({
            "id": r.get("transaccion_id"), "bloque_id": b["id"], "estrato": estrato,
            "estado": r.get("estado"), "posicion_s": pos_global - b["inicio_s"],
            "u_posicion_s": u_pos, "u_t_s": cotas["u_t_s"]["valor"],
            "dc1_q_epoch": i.get("dc1_consulta"),
            "sensor_q_epoch": i.get("sensor1_consulta_primera"),
            "dc1_r_epoch": i.get("dc1_respuesta"),
            "sensor_r_epoch": i.get("sensor1_respuesta_primera"),
            "u_aparente_q_ms": cotas["u_aparente_q_ms"]["valor"],
            "u_aparente_r_ms": cotas["u_aparente_r_ms"]["valor"]})
    if errores:
        return {"estado": "atribucion_indeterminada", "motivos": errores,
                "filas_dns": len(filas), "filas_asignadas": sum(len(b["dns"]) for b in por_bloque.values()),
                "c10_formal": "no_evaluado_ni_modificado"}
    return {"protocolo": "atribucion-c10-v1", "tipo": "prospectiva",
            "control": {"protocolo_fijado_epoch": fijacion["fijado_epoch"],
                        "ejecucion_inicio_epoch": t0,
                        "protocolo_sha256": fijacion["protocolo_sha256"],
                        "evidencias_sha256": {"dns": sha(rutas["calidad"]),
                                              "ntp": sha(rutas["anclas"]),
                                              "continuidad": sha(rutas["continuidad"]),
                                              "programa": sha(rutas["programa"])},
                        "lanzamiento_sha256": sha(rutas["lanzamiento"]),
                        "fijacion_sha256": sha(rutas["fijacion"]),
                        "registro_previo_sha256": sha(rutas["registro"]),
                        "filas_dns_fuente": len(filas)},
            "configuracion": {"deriva_relativa_max_ppm": cotas[
                "deriva_relativa_max_ppm"]["valor"], "max_gap_anclas_s": cotas[
                "max_gap_anclas_s"]["valor"],
                "fundamento_deriva": cotas["deriva_relativa_max_ppm"],
                "fundamento_aparente": {k: cotas[k] for k in
                                        ("u_aparente_q_ms", "u_aparente_r_ms")},
                "fundamento_posicion": {k: cotas[k] for k in
                                         ("u_posicion_s", "u_t_s")}},
            "continuidad": continuidad, "anclas": anclas["anclas"],
            "bloques": list(por_bloque.values())}


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(dest="accion", required=True)
    f = sub.add_parser("fijar")
    for nombre in ("plantilla", "programa", "protocolo", "salida"):
        f.add_argument(nombre, type=Path)
    r = sub.add_parser("registrar")
    for nombre in ("fijacion", "salida"):
        r.add_argument(nombre, type=Path)
    c = sub.add_parser("construir")
    for nombre in ("fijacion", "registro", "calidad", "programa", "lanzamiento", "anclas",
                   "continuidad", "protocolo", "salida"):
        c.add_argument(nombre, type=Path)
    a = p.parse_args()
    if a.salida.exists():
        p.error("salida existente: no sobrescribir evidencia")
    if a.accion == "fijar":
        resultado = fijar(leer(a.plantilla), a.programa, a.protocolo)
    elif a.accion == "registrar":
        resultado = registrar(leer(a.fijacion), a.fijacion)
    else:
        rutas = {k: getattr(a, k) for k in ("fijacion", "registro", "calidad", "programa",
                                             "lanzamiento", "anclas", "continuidad")}
        resultado = construir(leer(a.fijacion), leer(a.registro), leer(a.calidad), leer(a.programa),
                              leer(a.lanzamiento), leer(a.anclas), leer(a.continuidad),
                              rutas, a.protocolo)
    a.salida.write_text(json.dumps(resultado, ensure_ascii=False, indent=2) + "\n",
                        encoding="utf-8", newline="\n")
    if resultado.get("estado") == "atribucion_indeterminada":
        raise SystemExit(3)
