#!/usr/bin/env python3
"""Ejecuta solo las tres tandas técnicas posteriores a la fuente común; no genera V2."""
import argparse
import json
import subprocess
import sys
import time
from pathlib import Path

sys.path.insert(0, "/home/gadmin/cyberflow-v2/codigo/operacion")
import ejecutar_supervision_c10 as sup  # noqa: E402


def guardar_consulta(base, nombre, host, orden):
    r = subprocess.run(sup.ssh(host, orden), stdin=subprocess.DEVNULL,
                       capture_output=True, text=True, timeout=25)
    sup.guardar(base / f"{nombre}.json", {"epoch_bastion": time.time(),
                "host": host, "orden": orden, "rc": r.returncode,
                "stdout": r.stdout, "stderr": r.stderr})
    if r.returncode:
        raise RuntimeError(f"consulta_{nombre}_rc={r.returncode}")


def ejecutar(base, t0):
    if base.exists() or t0 % 60 or t0 < time.time() + 180:
        raise ValueError("ID ya existente o T0 no es minuto UTC al menos 180 s futuro")
    base.mkdir(parents=True)
    procesos = {}
    try:
        sup.verificar_scripts(base)
        # Ocho segundos extra de vigilancia evitan confundir su fin normal con
        # un proceso muerto durante la auditoría de la última tanda.
        hasta = t0 + 160
        sup.guardar(base / "control.json", {"id": base.name,
                    "inicio_bastion_epoch": time.time(), "t0": t0,
                    "hasta_vigilantes": hasta, "referencia": "10.10.10.1",
                    "tandas": [t0, t0 + 60, t0 + 120],
                    "muestras_por_host": 8, "intervalo_s": 4,
                    "objetivo_incertidumbre_ms": 0.25})
        for nombre, host, remoto in (("sensor", sup.SENSOR, sup.REMOTE_SENSOR),
                                      ("dc1", sup.DC1, sup.REMOTE_DC1)):
            salida = (base / f"vigilante-{nombre}.jsonl").open("x")
            error = (base / f"vigilante-{nombre}.stderr.txt").open("x")
            try:
                procesos[nombre] = subprocess.Popen(
                    sup.ssh(host, "python3", f"{remoto}/vigilar_reloj_c10.py",
                            "-", "--hasta-epoch", str(hasta)),
                    stdin=subprocess.DEVNULL, stdout=salida, stderr=error)
            finally:
                salida.close()
                error.close()
        sup.evento(base, "inicio", t0=t0, hasta=hasta)
        for t in (t0, t0 + 60, t0 + 120):
            sup.tanda(base, t, procesos, "10.10.10.1")
            guardar_consulta(base, f"post-{t}-dc1", sup.DC1,
                             "chronyc -n sources && chronyc -n tracking")
            guardar_consulta(base, f"post-{t}-a", "admin@10.10.10.2",
                             "ntpq -c rv && ntpq -pn")
        for nombre, proc in procesos.items():
            rc = proc.wait(timeout=20)
            if rc:
                raise RuntimeError(f"vigilante_{nombre}_rc={rc}")
        sup.verificar_serie(base, t0, t0 + 120, "serie-tres-tandas.json")
        sup.guardar(base / "fin.json", {"estado": "condicionada_no_certifica",
                    "fin_bastion_epoch": time.time()})
        sup.evento(base, "fin", estado="condicionada_no_certifica")
        return 0
    except Exception as exc:
        sup.guardar(base / "fallo.json", {"motivo": str(exc)[:500],
                    "epoch_bastion": time.time()})
        sup.evento(base, "fallo", detalle=str(exc)[:500])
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
