#!/usr/bin/env python3
"""Recupera en solo lectura bytes de logs pfSense entre dos marcadores guardados."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import subprocess


HOST = {"a": "admin@10.10.10.2", "b": "admin@10.10.10.3"}


def leer(host, comando):
    r = subprocess.run(["ssh", "-n", "-o", "BatchMode=yes", "-o",
                        "ConnectTimeout=5", host, comando], capture_output=True,
                       stdin=subprocess.DEVNULL, timeout=35)
    if r.returncode:
        raise RuntimeError(f"{host}: rc={r.returncode}: {r.stderr[:150]!r}")
    return r.stdout


def numero(host, campo, ruta):
    return int(leer(host, f"stat -f %{campo} {ruta}").strip())


def tramo(host, ruta, inicio, fin):
    inode_actual = numero(host, "i", ruta)
    tam_actual = numero(host, "z", ruta)
    if inode_actual == inicio["inode"] == fin["inode"]:
        if not inicio["size"] <= fin["size"] <= tam_actual:
            raise RuntimeError("log truncado o marcador fuera del fichero")
        cuenta = fin["size"] - inicio["size"]
        if cuenta == 0:
            return b"", "sin_rotacion"
        datos = leer(host, f"tail -c +{inicio['size'] + 1} {ruta} | head -c {cuenta}")
        if len(datos) != cuenta:
            raise RuntimeError("tramo incompleto")
        return datos, "sin_rotacion"
    if inode_actual != fin["inode"] or tam_actual < fin["size"]:
        raise RuntimeError("log final ya no está disponible")
    antiguo = ruta + ".0"
    if numero(host, "i", antiguo) != inicio["inode"] or numero(host, "z", antiguo) < inicio["size"]:
        raise RuntimeError("rotación no trazable")
    viejo = leer(host, f"tail -c +{inicio['size'] + 1} {antiguo}")
    nuevo = leer(host, f"head -c {fin['size']} {ruta}")
    if len(nuevo) != fin["size"]:
        raise RuntimeError("tramo nuevo incompleto")
    return viejo + nuevo, "una_rotacion"


def recuperar(base, sufijo):
    antes = json.loads((base / "eventos-inicio-marcadores.json").read_text())
    despues = json.loads((base / "eventos-aborto-marcadores.json").read_text())
    destino = base / ("eventos-aborto-delta-originales-" + sufijo)
    destino.mkdir(exist_ok=False)
    resumen = {"intervalo": "marcadores de inicio a aborto; lectura posterior sin alterar equipos",
               "equipos": {}}
    for equipo, host in HOST.items():
        resumen["equipos"][equipo] = {}
        for tipo in ("system", "ntpd"):
            ruta = f"/var/log/{tipo}.log"
            datos, rotacion = tramo(host, ruta, antes[equipo][tipo], despues[equipo][tipo])
            (destino / f"{equipo}-{tipo}.log").write_bytes(datos)
            lineas = datos.decode("utf-8", errors="replace").splitlines()
            eventos = [x for x in lineas if re.search(r"carp|ntpd|clock.*step", x, re.I)]
            resumen["equipos"][equipo][tipo] = {
                "inicio": antes[equipo][tipo], "fin": despues[equipo][tipo],
                "rotacion": rotacion, "bytes": len(datos), "lineas": len(lineas),
                "sha256": hashlib.sha256(datos).hexdigest(),
                "eventos_coincidentes": len(eventos)}
    (base / ("eventos-aborto-recuperados-resumen-" + sufijo + ".json")).write_text(
        json.dumps(resumen, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return resumen


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("directorio_original", type=Path)
    p.add_argument("--sufijo", default="v2")
    a = p.parse_args()
    print(json.dumps(recuperar(a.directorio_original, a.sufijo), ensure_ascii=False))
