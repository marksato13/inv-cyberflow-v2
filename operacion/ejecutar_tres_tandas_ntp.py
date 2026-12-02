#!/usr/bin/env python3
"""Tres tandas NTP vigiladas, sin tráfico V2; aborta al primer fallo."""
import argparse
import subprocess
import sys
import time
from pathlib import Path

import ejecutar_supervision_c10 as sup


def ejecutar(base, t0):
    if base.exists() or t0 % 60 or t0 < time.time() + 180:
        raise ValueError("ID existente o T0 sin al menos 180 s de margen")
    base.mkdir(parents=True)
    procesos = {}
    try:
        sup.capturar_instantaneas(base, "inicio")
        sup.verificar_scripts(base)
        hasta = t0 + 160  # al menos T0+152; margen para la última auditoría
        sup.guardar(base / "control.json", {"id": base.name, "t0": t0,
                    "hasta_vigilantes": hasta, "referencia": "10.10.10.1",
                    "tandas": [t0, t0 + 60, t0 + 120],
                    "muestras_por_host": 8, "intervalo_s": 4,
                    "objetivo_incertidumbre_ms": 0.25})
        for nombre, host, remoto in (("sensor", sup.SENSOR, sup.REMOTE_SENSOR),
                                      ("dc1", sup.DC1, sup.REMOTE_DC1)):
            with (base / f"vigilante-{nombre}.jsonl").open("x") as salida, \
                 (base / f"vigilante-{nombre}.stderr.txt").open("x") as error:
                procesos[nombre] = subprocess.Popen(
                    sup.ssh(host, "python3", f"{remoto}/vigilar_reloj_c10.py",
                            "-", "--hasta-epoch", str(hasta)),
                    stdin=subprocess.DEVNULL, stdout=salida, stderr=error)
        sup.evento(base, "inicio", t0=t0, hasta=hasta)
        for t in (t0, t0 + 60, t0 + 120):
            sup.tanda(base, t, procesos, "10.10.10.1")
            sup.capturar_instantaneas(base, f"tanda-{t}")
        for nombre, proc in procesos.items():
            if proc.wait(timeout=20):
                raise RuntimeError(f"vigilante_{nombre}_rc={proc.returncode}")
        sup.verificar_serie(base, t0, t0 + 120, "serie-tres-tandas.json")
        sup.guardar(base / "fin.json", {"estado": "condicionada_no_certifica",
                    "fin_bastion_epoch": time.time()})
        sup.evento(base, "fin", estado="condicionada_no_certifica")
        return 0
    except Exception as exc:
        sup.guardar(base / "fallo.json", {"motivo": str(exc)[:500],
                    "epoch_bastion": time.time()})
        sup.evento(base, "fallo", detalle=str(exc)[:500])
        try:
            sup.capturar_instantaneas(base, "aborto")
        except Exception as instantanea_error:
            sup.evento(base, "instantanea_aborto_fallida",
                       detalle=str(instantanea_error)[:500])
        return 3
    finally:
        for proc in procesos.values():
            if proc.poll() is None:
                proc.terminate()
                try:
                    proc.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    proc.kill()


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("directorio", type=Path)
    p.add_argument("--t0", type=int, required=True)
    a = p.parse_args()
    sys.exit(ejecutar(a.directorio, a.t0))
