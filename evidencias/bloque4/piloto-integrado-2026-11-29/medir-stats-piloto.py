#!/usr/bin/env python3
"""Relectura técnica de stats del piloto, después del cierre y fuera de sus originales."""
import datetime as dt
import json
import sys
import time
from pathlib import Path

base = Path.home() / "cyberflow-v2"
id_ = "V2-PILOTO-20261129T204311Z"
sys.path.insert(0, str(base / "codigo/operacion"))
import suricata_stats as stats

man = json.loads((base / "capturas" / id_ / "manifiesto.json").read_text())
desde, hasta = stats.epoch(man["inicio"]), stats.epoch(man["fin"])
eve = Path("/var/log/suricata/v2/eve.json")
salida = Path("/tmp/cf-piloto-stats-relectura.jsonl")
if salida.exists():
    raise SystemExit("la salida técnica ya existe")
perfiles = []
inicio = dt.datetime.now(dt.timezone.utc).isoformat()
t0 = time.perf_counter()
rc, resumen = stats.ventana_cierre([eve], desde, hasta, 30.0, salida,
                                   reintentos=4, espera=6, perfiles=perfiles)
original = "532edf62fd6f73c3f37915489a1387bb9699ff1f43d85608950a1a445b53be85"
informe = {"tipo": "relectura_tecnica_posterior_al_cierre", "id": id_,
           "inicio_utc": inicio, "fin_utc": dt.datetime.now(dt.timezone.utc).isoformat(),
           "duracion_s": round(time.perf_counter() - t0, 3), "rc": rc,
           "fuente_eve_bytes": eve.stat().st_size, "fuente_eve_inodo": eve.stat().st_ino,
           "perfiles": perfiles, "hash_original": original,
           "hash_relectura": resumen.get("sha256"),
           "hash_igual": resumen.get("sha256") == original,
           "intentos": resumen.get("intentos"), "evaluacion": resumen.get("evaluacion")}
Path("/tmp/cf-piloto-stats-relectura.json").write_text(
    json.dumps(informe, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
print(json.dumps({k: informe[k] for k in ("rc", "duracion_s", "hash_igual", "perfiles", "intentos")},
                 ensure_ascii=False))
raise SystemExit(rc if rc else (0 if informe["hash_igual"] else 2))
