#!/usr/bin/env python3
"""Mide el único cierre V4-a tras el fallo previo de /usr/bin/time en bastión."""
import datetime
import json
import resource
import subprocess
import sys
import time
from pathlib import Path


def utc():
    return datetime.datetime.now(datetime.timezone.utc).isoformat()


ID = sys.argv[1]
base = Path.home() / "cyberflow-v2"
e = base / "ejecuciones" / ID
script = base / "codigo" / "operacion" / "cerrar_v2.sh"
assert (e / "cierre-v4a-stdout.txt").exists(), "conservar primer intento"
assert not (e / "cierre.jsonl").exists(), "el cierre original no debe haberse iniciado"
inicio, t0 = utc(), time.monotonic()
with (e / "cierre-v4a-recuperado-stdout.txt").open("wb") as salida, \
        (e / "espacio-cierre-v4a-recuperado.txt").open("w") as espacio:
    proceso = subprocess.Popen(["bash", str(script), ID], stdout=salida, stderr=subprocess.STDOUT)
    while proceso.poll() is None:
        try:
            r = subprocess.run(["ssh", "-n", "-o", "BatchMode=yes", "sensor1",
                                "df -B1 --output=avail /home/m4rk/cyberflow-v2 | tail -1"],
                               capture_output=True, text=True, timeout=8)
            valor = r.stdout.strip() if r.returncode == 0 else "error:rc=" + str(r.returncode)
        except subprocess.TimeoutExpired:
            valor = "error:timeout"
        espacio.write(f"{time.time():.3f} {valor}\n")
        espacio.flush()
        time.sleep(3)
    rc = proceso.wait()
datos = {"intento_previo_rc": 127, "causa_intento_previo": "/usr/bin/time ausente en bastion",
         "inicio_utc": inicio, "fin_utc": utc(), "duracion_s": round(time.monotonic() - t0, 3),
         "rss_max_hijo_bastion_kib": resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss,
         "codigo_salida_cierre": rc}
(e / "cierre-v4a-recuperado-medicion.json").write_text(json.dumps(datos, indent=2) + "\n")
print(json.dumps(datos))
raise SystemExit(rc)
