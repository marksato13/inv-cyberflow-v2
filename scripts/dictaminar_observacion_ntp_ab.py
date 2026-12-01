#!/usr/bin/env python3
"""Combine NTP rounds with log continuity and recorded adjustment/restart events."""

import argparse
import hashlib
import json
from pathlib import Path


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    p = argparse.ArgumentParser()
    p.add_argument("evaluacion", type=Path)
    p.add_argument("eventos", type=Path)
    p.add_argument("salida", type=Path)
    p.add_argument("--log-dir", type=Path, required=True)
    args = p.parse_args()
    evaluation = json.loads(args.evaluacion.read_text(encoding="utf-8"))
    events = json.loads(args.eventos.read_text(encoding="utf-8"))
    result = {"por_nodo": {}, "logs": [], "criterio": "preregistrado 2026-12-01 19:11/19:17 UTC"}
    for node in ("A", "B"):
        log_ok = True
        for channel in ("ntpd", "system"):
            before = args.log_dir / f"{node}-{channel}-inicio.log"
            after = args.log_dir / f"{node}-{channel}-fin.log"
            rotated = args.log_dir / f"{node}-{channel}-rotado.log"
            try:
                initial, final = before.read_bytes(), after.read_bytes()
                if final.startswith(initial):
                    continuous, mode = True, "mismo_archivo"
                elif rotated.exists() and rotated.read_bytes().startswith(initial):
                    continuous, mode = True, "rotacion_archivada"
                else:
                    continuous, mode = False, "sin_cadena_completa"
                result["logs"].append({
                    "node": node, "channel": channel,
                    "inicio_sha256": sha(before), "fin_sha256": sha(after),
                    "inicio_bytes": len(initial), "fin_bytes": len(final),
                    "prefijo_conservado": continuous, "modo": mode,
                    "rotado_sha256": sha(rotated) if mode == "rotacion_archivada" else None,
                    "rotado_bytes": rotated.stat().st_size if mode == "rotacion_archivada" else None,
                })
                log_ok &= continuous
            except OSError as error:
                result["logs"].append({"node": node, "channel": channel, "error": str(error)})
                log_ok = False
        adjustments = [event for event in events["posibles_ajustes_o_reinicios"]
                       if event["node"] == node]
        base = evaluation[node]["status_without_log_check"]
        if base == "fallo" or adjustments:
            status = "fallo"
        elif base == "indeterminado" or not log_ok:
            status = "indeterminado"
        else:
            status = "cumple_puerta_upstream"
        result["por_nodo"][node] = {
            "estado": status, "evaluacion_rondas": base, "logs_continuos": log_ok,
            "eventos_ajuste_o_reinicio": adjustments,
        }
    states = [result["por_nodo"][n]["estado"] for n in ("A", "B")]
    result["global"] = ("fallo" if "fallo" in states else
                        "indeterminado" if "indeterminado" in states else
                        "cumple_puerta_upstream")
    result["limite"] = ("La puerta solo evalúa disciplina frente a upstream; no prueba "
                       "precisión relativa Sensor1-DC1, 0,25 ms diagnóstico ni C10.")
    args.salida.write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps({"global": result["global"],
                      "A": result["por_nodo"]["A"]["estado"],
                      "B": result["por_nodo"]["B"]["estado"]}))


if __name__ == "__main__":
    main()
