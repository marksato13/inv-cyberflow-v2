#!/usr/bin/env python3
"""Capture unedited NTP snapshots of both pfSense nodes at fixed UTC times."""

import argparse
import datetime as dt
import json
import os
from pathlib import Path
import subprocess
import time


UTC = dt.timezone.utc
NODES = {"A": "10.10.10.2", "B": "10.10.10.3"}
COMMAND = (
    "date -u +%Y-%m-%dT%H:%M:%SZ; "
    "echo __RV__; ntpq -c rv; echo __RV_RC__$?; "
    "echo __PEERS__; ntpq -pn; echo __PEERS_RC__$?; "
    "echo __PID__; pgrep -x ntpd; echo __PID_RC__$?; "
    "echo __CARP__; ifconfig | grep carp:; echo __CARP_RC__$?; "
    "echo __DEMOTION__; sysctl net.inet.carp.demotion"
)


def now():
    return dt.datetime.now(UTC)


def iso(value):
    return value.isoformat(timespec="milliseconds").replace("+00:00", "Z")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--start", required=True, help="ISO UTC time of first round")
    parser.add_argument("--rounds", type=int, default=36)
    parser.add_argument("--period", type=int, default=60)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    start = dt.datetime.fromisoformat(args.start.replace("Z", "+00:00"))
    if start.tzinfo is None or args.rounds < 1 or args.period < 1:
        parser.error("start needs a timezone; rounds and period must be positive")
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open("x", encoding="utf-8") as target:
        for index in range(args.rounds):
            planned = start + dt.timedelta(seconds=index * args.period)
            while now() < planned:
                time.sleep(min(0.5, (planned - now()).total_seconds()))
            for name, address in NODES.items():
                command = [
                    "ssh", "-o", "BatchMode=yes", "-o", "ConnectTimeout=10",
                    "gadmin@10.10.10.30", "ssh", "-o", "BatchMode=yes",
                    "-o", "ConnectTimeout=10", f"admin@{address}", f"'{COMMAND}'",
                ]
                begun = now()
                try:
                    result = subprocess.run(command, capture_output=True, text=True, timeout=35)
                    record = {"round": index, "node": name, "planned_utc": iso(planned),
                              "begun_utc": iso(begun), "ended_utc": iso(now()),
                              "command": command, "rc": result.returncode,
                              "stdout": result.stdout, "stderr": result.stderr}
                except subprocess.TimeoutExpired as error:
                    record = {"round": index, "node": name, "planned_utc": iso(planned),
                              "begun_utc": iso(begun), "ended_utc": iso(now()),
                              "command": command, "error": "timeout", "timeout_s": 35,
                              "stdout": str(error.stdout), "stderr": str(error.stderr)}
                target.write(json.dumps(record, ensure_ascii=False) + "\n")
                target.flush()
                os.fsync(target.fileno())
                print(f"{iso(now())} round={index} node={name} rc={record.get('rc', 'timeout')}", flush=True)


if __name__ == "__main__":
    main()
