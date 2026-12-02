#!/usr/bin/env python3
"""Instalación acotada de la regla prospectiva, con verificación y respaldo.

Se ejecuta en el bastión con un stage ya cotejado. No toca equipos remotos.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import time


ANTERIORES = {
    "ejecutar_tres_tandas_ntp.py": "082791beda2bb776868ad0fe60fb86ee3026a9d1a497ecd65b1040f389a909ba",
    "ejecutar_supervision_c10.py": "71d1b332464c550144643e64870a6b1a5aa0b6c8bacdf30e85ac9c30eba972ea",
    "control_temporal_c10.py": "406bb41379b4091202417ded05fe27dc9a9dfae4e98e2bd901faeab94cc3100c",
}
NUEVOS = (
    "regla_temporal_prospectiva.py", "construir_atribucion_c10.py",
    "crear_manifiesto_anclas_c10.py", "preparar_continuidad_atribucion_c10.py",
    "preparar_anclas_atribucion_c10.py",
)


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def parada(script):
    r = subprocess.run(["bash", str(script)], capture_output=True, text=True,
                       timeout=45, stdin=subprocess.DEVNULL)
    try:
        ultimo = json.loads(r.stdout.splitlines()[-1])
    except (IndexError, ValueError) as exc:
        raise RuntimeError("comprobador de parada ilegible") from exc
    if r.returncode or ultimo.get("parado") != "si":
        raise RuntimeError("parada no acreditada: " + str(ultimo))
    return {"rc": r.returncode, "salida": r.stdout, "stderr": r.stderr}


def desplegar(stage, destino, backup):
    if backup.exists():
        raise RuntimeError("respaldo ya existe")
    esperado = json.loads((stage / "manifest-codigo.json").read_text())
    nombres = list(ANTERIORES) + list(NUEVOS)
    if set(esperado) != set(nombres):
        raise RuntimeError("manifiesto incompleto")
    for n in nombres:
        if sha(stage / n) != esperado[n]:
            raise RuntimeError("stage con hash distinto: " + n)
        actual = destino / n
        if n in ANTERIORES and (not actual.is_file() or sha(actual) != ANTERIORES[n]):
            raise RuntimeError("código previo inesperado: " + n)
        if n in NUEVOS and actual.exists():
            raise RuntimeError("módulo nuevo ya presente: " + n)
    previo = parada(destino / "comprobar_parado.sh")
    backup.mkdir(parents=True)
    (backup / "anteriores").mkdir()
    for n in ANTERIORES:
        shutil.copy2(destino / n, backup / "anteriores" / n)
    registro = {"inicio_epoch": time.time(), "stage": str(stage),
                "destino": str(destino), "respaldo": str(backup),
                "antes": ANTERIORES, "esperado": esperado,
                "parada_antes": previo, "instalados": []}
    (backup / "registro.json").write_text(json.dumps(registro, indent=2) + "\n")
    try:
        for n in nombres:
            temporal = destino / ("." + n + ".prospectiva.tmp")
            shutil.copy2(stage / n, temporal)
            if sha(temporal) != esperado[n]:
                raise RuntimeError("copia temporal distinta: " + n)
            os.replace(temporal, destino / n)
            registro["instalados"].append(n)
        subprocess.run(["python3", "-m", "py_compile", *[str(destino / n) for n in nombres]],
                       check=True, timeout=20)
        registro["parada_despues"] = parada(destino / "comprobar_parado.sh")
        registro["despues"] = {n: sha(destino / n) for n in nombres}
        if registro["despues"] != esperado:
            raise RuntimeError("hash instalado distinto")
        registro["estado"] = "instalado_verificado"
    except Exception as exc:
        registro["estado"] = "revertido_tras_fallo"
        registro["motivo"] = str(exc)
        for n in registro["instalados"]:
            if n in ANTERIORES:
                shutil.copy2(backup / "anteriores" / n, destino / n)
            else:
                (destino / n).unlink(missing_ok=True)
        registro["reversion_hashes"] = {n: sha(destino / n) for n in ANTERIORES}
        registro["parada_tras_reversion"] = parada(destino / "comprobar_parado.sh")
        raise
    finally:
        registro["fin_epoch"] = time.time()
        (backup / "registro.json").write_text(json.dumps(registro, indent=2) + "\n")
    return registro


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("stage", type=Path)
    p.add_argument("destino", type=Path)
    p.add_argument("backup", type=Path)
    a = p.parse_args()
    print(json.dumps(desplegar(a.stage, a.destino, a.backup), ensure_ascii=False))
