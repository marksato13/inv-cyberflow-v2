#!/usr/bin/env python3
"""Reevalúa JSON NTP conservados sin sobrescribir los intentos anteriores."""
import argparse
import importlib.util
import json
from pathlib import Path


def modulo(nombre):
    ruta = Path(__file__).with_name(nombre + ".py")
    spec = importlib.util.spec_from_file_location(nombre, ruta)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def leer(ruta):
    return json.loads(ruta.read_text(encoding="utf-8-sig"))


def resumen(resultado):
    comparacion = resultado.get("comparacion", resultado)
    return {"par": comparacion.get("par_elegido"),
            "red_ms": comparacion.get("incertidumbre_red_minima_ms"),
            "deriva_ms": comparacion.get("incertidumbre_separacion_temporal_ms"),
            "total_ms": comparacion.get("incertidumbre_total_ms"),
            "estado": comparacion["estado"]}


def reevaluar(entrada, salida):
    evaluador = modulo("evaluar_ntp_comun")
    auditor = modulo("auditar_ntp_kernel")
    casos = {
        9: ("kernel-sensor-10.10.10.1-intento9.json",
            "kernel-dc1-10.10.10.1-intento9.json", "kernel-10.10.10.1-evaluacion-intento9.json"),
        10: ("kernel-sensor-10.10.60.1-intento10.json",
             "kernel-dc1-10.10.60.1-intento10.json", "kernel-10.10.60.1-evaluacion-intento10.json"),
        12: ("kernel-sensor-alineado-intento12.json",
             "kernel-dc1-alineado-intento12.json", "kernel-alineado-evaluacion-intento12.json"),
    }
    for n in range(13, 18):
        casos[n] = (f"kernel-sensor-alineado-intento{n}.json",
                    f"kernel-dc1-alineado-intento{n}.json",
                    f"kernel-auditoria-revision-intento{n}.json")
    salida.mkdir(exist_ok=False)
    filas = []
    for n, (sn, dn, anterior) in casos.items():
        s, d = leer(entrada / sn), leer(entrada / dn)
        if n >= 13:
            nuevo = auditor.auditar(s, d)
        elif n == 12:
            nuevo = evaluador.evaluar(s, d, .02, 1000, False)
        else:
            nuevo = evaluador.evaluar(s, d)
        nombre = f"seleccion-completa-intento{n}.json"
        (salida / nombre).write_text(json.dumps(nuevo, ensure_ascii=False, indent=2)
                                     + "\n", encoding="utf-8", newline="\n")
        viejo = leer(entrada / anterior)
        viejo_r, nuevo_r = resumen(viejo), resumen(nuevo)
        filas.append({"intento": n, "originales": [sn, dn, anterior],
                      "reevaluacion": nombre, "anterior": viejo_r,
                      "nuevo": nuevo_r,
                      "cambio_par": viejo_r["par"] != nuevo_r["par"],
                      "nota": "sin evidencia local de continuidad" if n == 12 else None})
    resultado = {"procedencia": "JSON originales 9, 10 y 12-17 de preparación NTP",
                 "sin_repetir_sondas": True, "intentos_no_evaluables":
                 "1-8 y 11: depuración, respuestas o marcas insuficientes",
                 "tandas": filas}
    (salida / "resumen-seleccion-completa.json").write_text(
        json.dumps(resultado, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8", newline="\n")
    return resultado


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("entrada", type=Path)
    p.add_argument("salida", type=Path)
    a = p.parse_args()
    print(json.dumps(reevaluar(a.entrada, a.salida), ensure_ascii=False))
