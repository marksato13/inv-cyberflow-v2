#!/usr/bin/env python3
"""Sensor1: garantiza que V1 no aprende de una ejecución V2.

Añade "*@<desde>/<hasta>" a [reentrenamiento].excluir_ventanas de cyberflow.local.toml si
ninguna regla "*@" ya cubre el intervalo. Copia de respaldo con fecha antes de escribir; no
toca ninguna otra línea. Sale 0 si queda cubierto, 1 si no pudo.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import stat
import tempfile
import hashlib
import math
import re
import shutil
import sys
import tomllib
from pathlib import Path

TOML = Path("/home/m4rk/cyberflow/configs/cyberflow.local.toml")


def iso(e: float) -> str:
    return dt.datetime.fromtimestamp(e, dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%S+00:00")


def cubierto(reglas, desde, hasta) -> str | None:
    # El tope inicial es mayor que el efectivo. Una regla anterior puede
    # cubrir solo el segundo. Mantener el extremo superior más lejano.
    candidatas = []
    for r in reglas:
        if r.startswith("*@"):
            a, b = r[2:].split("/")
            ini, fin = dt.datetime.fromisoformat(a), dt.datetime.fromisoformat(b)
            if ini.tzinfo and fin.tzinfo and ini.timestamp() <= desde < hasta <= fin.timestamp():
                candidatas.append((fin.timestamp(), -ini.timestamp(), r))
    return max(candidatas)[2] if candidatas else None


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--desde", type=float, required=True, help="epoch")
    ap.add_argument("--hasta", type=float, required=True, help="epoch")
    ap.add_argument("--toml", type=Path, default=TOML)
    ap.add_argument("--solo-lectura", action="store_true")
    a = ap.parse_args()
    if not 0 < a.desde < a.hasta or not math.isfinite(a.hasta) or a.toml.is_symlink():
        return 1
    original = a.toml.read_bytes()
    texto = original.decode("utf-8")
    reglas = tomllib.loads(texto).get("reentrenamiento", {}).get("excluir_ventanas", [])
    r = cubierto(reglas, a.desde, a.hasta)
    if r:
        print(json.dumps({"cubierto": True, "regla": r, "cambio": False}))
        return 0
    if a.solo_lectura:
        print(json.dumps({"cubierto": False, "cambio": False}))
        return 1
    nueva = "*@%s/%s" % (iso(math.floor(a.desde)), iso(math.ceil(a.hasta)))
    lineas = texto.splitlines(keepends=True)
    idx = [i for i, l in enumerate(lineas) if re.match(r"\s*excluir_ventanas\s*=\s*\[", l)]
    if len(idx) != 1 or "]" not in lineas[idx[0]]:
        print(json.dumps({"cubierto": False, "error": "excluir_ventanas no está en una sola línea"}))
        return 1
    i = idx[0]
    l = lineas[i]
    cierre = l.index("]", l.index("["))
    sep = "" if not reglas or l[:cierre].rstrip().endswith(",") else ", "
    lineas[i] = l[:cierre] + sep + '"%s"' % nueva + l[cierre:]
    respaldo = a.toml.with_name(a.toml.name + ".antes-v2-" + dt.datetime.now(dt.timezone.utc).strftime("%Y%m%dT%H%M%SZ"))
    nuevo = "".join(lineas)
    if cubierto(tomllib.loads(nuevo)["reentrenamiento"]["excluir_ventanas"], a.desde, a.hasta) != nueva:
        print(json.dumps({"cubierto": False, "error": "la verificación tras editar falló; no se escribe"}))
        return 1
    esperado = tomllib.loads(texto)
    esperado["reentrenamiento"]["excluir_ventanas"].append(nueva)
    if tomllib.loads(nuevo) != esperado:
        return 1
    st = a.toml.stat()
    if st.st_nlink != 1 or st.st_uid != os.getuid():
        return 1
    with respaldo.open("xb") as f:
        os.fchmod(f.fileno(), 0o600)
        f.write(original)
        f.flush()
        os.fsync(f.fileno())
    shutil.copystat(a.toml, respaldo)
    if respaldo.read_bytes() != original:
        return 1
    with tempfile.NamedTemporaryFile(dir=a.toml.parent, prefix=".v1-c13-", delete=False) as f:
        f.write(nuevo.encode())
        os.fchown(f.fileno(), st.st_uid, st.st_gid)
        os.fchmod(f.fileno(), stat.S_IMODE(st.st_mode))
        f.flush()
        os.fsync(f.fileno())
    if a.toml.is_symlink() or a.toml.stat().st_ino != st.st_ino or a.toml.read_bytes() != original:
        return 1
    os.replace(f.name, a.toml)
    if a.toml.read_bytes() != nuevo.encode():
        return 1
    print(json.dumps({"cubierto": True, "regla": nueva, "cambio": True, "respaldo": str(respaldo),
                      "antes": hashlib.sha256(original).hexdigest(),
                      "despues": hashlib.sha256(nuevo.encode()).hexdigest()}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
