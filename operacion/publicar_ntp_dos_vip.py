#!/usr/bin/env python3
"""Publica evidencia técnica recalculable sin logs crudos ni salidas de red privadas."""
import argparse
import hashlib
import json
import shutil
from pathlib import Path

from comprimir_cierre import abrir


def guardar(ruta, dato):
    ruta.write_text(json.dumps(dato, ensure_ascii=False, indent=2) + "\n",
                    encoding="utf-8")


def publicar(origen, destino):
    if destino.exists():
        raise ValueError("destino ya existe")
    destino.mkdir(parents=True)
    nombres = ("control.json", "parada-preflight.jsonl", "hashes-remotos.json",
               "identidad-preflight-evaluada.json", "registro.jsonl", "fallo.json",
               "vigilante-sensor.jsonl", "vigilante-dc1.jsonl",
               "eventos-inicio-marcadores.json", "eventos-aborto-marcadores.json",
               "eventos-fin-marcadores.json", "eventos-evaluados-postaborto.json")
    for nombre in nombres:
        ruta = origen / nombre
        if ruta.exists():
            shutil.copyfile(ruta, destino / nombre)
        elif ruta.with_name(nombre + ".gz").exists():   # comprimido al cierre
            shutil.copyfile(ruta.with_name(nombre + ".gz"), destino / (nombre + ".gz"))
    for ruta in sorted(origen.glob("tanda-*.json")):
        shutil.copyfile(ruta, destino / ruta.name)
    monitor = []
    with abrir(origen / "vigilante-vips.jsonl") as f:
        texto_vips = f.read()
    for linea in texto_vips.splitlines():
        if not linea.strip():
            continue
        x = json.loads(linea)
        monitor.append({"wall_ns": x["wall_ns"], "equipo": x["equipo"],
                        "alerta": x.get("alerta"),
                        **{n: {k: v for k, v in x[n].items()
                               if k in ("envio_epoch", "recepcion_epoch", "rc",
                                        "estado", "error")}
                           for n in ("a", "b")}})
    (destino / "vigilante-vips.jsonl").write_text(
        "".join(json.dumps(x, ensure_ascii=False) + "\n" for x in monitor),
        encoding="utf-8")
    instantaneas = {}
    for ruta in sorted(origen.glob("instantanea-*.json")):
        x = json.loads(ruta.read_text(encoding="utf-8"))
        resumen = {"epoch_bastion": x["epoch_bastion"], "consultas": []}
        for c in x["consultas"]:
            lineas = c.get("stdout", "").splitlines()
            prefijos = (("Server:",) if c["equipo"] == "sensor" else
                        ("^* ", "Reference ID", "Ref time", "Last offset") if
                        c["equipo"] == "dc1" else
                        ("associd=", "precision=", "reftime=", "*"))
            resumen["consultas"].append({"equipo": c["equipo"], "rc": c["rc"],
                                        "lineas": [s for s in lineas if
                                                   s.lstrip().startswith(prefijos)]})
        instantaneas[ruta.name] = resumen
    guardar(destino / "instantaneas-resumen.json", instantaneas)
    hashes = {p.name: hashlib.sha256(p.read_bytes()).hexdigest()
              for p in origen.iterdir() if p.is_file()}
    guardar(destino / "hashes-originales-privados.json",
            {"origen": "bastion; originales no publicados",
             "sha256_por_archivo": hashes})
    return {"archivos_publicos": len(list(destino.iterdir())),
            "muestras_identidad": len(monitor), "originales": len(hashes)}


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("origen", type=Path)
    p.add_argument("destino", type=Path)
    a = p.parse_args()
    print(json.dumps(publicar(a.origen, a.destino), ensure_ascii=False))
