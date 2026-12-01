#!/usr/bin/env python3
"""Extract relevant pfSense log entries in a preregistered UTC interval."""

import argparse
import datetime as dt
import json
from pathlib import Path
import re
from zoneinfo import ZoneInfo


LINE = re.compile(r"^Dec\s+1\s+(\d{2}):(\d{2}):(\d{2})\s+(\S+)\s+(.*)$")
LOCAL = ZoneInfo("America/Lima")
UTC = dt.timezone.utc


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--desde", default="2026-12-01T19:20:00Z")
    p.add_argument("--hasta", default="2026-12-01T19:55:59Z")
    p.add_argument("--salida", type=Path, required=True)
    p.add_argument("logs", nargs="+", type=Path, help="A-ntpd.log, A-system.log, B-ntpd.log, B-system.log")
    args = p.parse_args()
    desde = dt.datetime.fromisoformat(args.desde.replace("Z", "+00:00"))
    hasta = dt.datetime.fromisoformat(args.hasta.replace("Z", "+00:00"))
    eventos, estados = [], []
    for path in args.logs:
        node = path.name[0].upper()
        channel = "ntpd" if "ntpd" in path.name else "system"
        seen = set()
        for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
            match = LINE.match(line)
            if not match:
                continue
            hour, minute, second = map(int, match.group(1, 2, 3))
            when = dt.datetime(2026, 12, 1, hour, minute, second, tzinfo=LOCAL).astimezone(UTC)
            if not desde <= when <= hasta:
                continue
            message = match[5]
            if not re.search(r"ntpd|carp|clock|time reset|step|slew|sync", message, re.I):
                continue
            key = (node, channel, when.isoformat(), message)
            if key in seen:
                continue
            seen.add(key)
            event = {"node": node, "channel": channel,
                     "utc": when.isoformat().replace("+00:00", "Z"),
                     "source": match[4], "message": message}
            eventos.append(event)
            if re.search(r"step|time reset|adjust|restart|starting|exiting|stopping", message, re.I):
                estados.append(event)
    resultado = {"intervalo_utc": [args.desde, args.hasta],
                 "eventos": sorted(eventos, key=lambda e: (e["utc"], e["node"], e["channel"])),
                 "posibles_ajustes_o_reinicios": estados,
                 "limite": "Solo eventos registrados en los logs disponibles; corroborar con PID y ntpq de cada ronda."}
    args.salida.write_text(json.dumps(resultado, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps({"eventos": len(eventos), "posibles_ajustes_o_reinicios": len(estados)}))


if __name__ == "__main__":
    main()
