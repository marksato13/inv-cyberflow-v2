#!/usr/bin/env python3
"""Evaluate the preregistered pfSense A/B NTP series; retain every observation."""

import argparse
import datetime as dt
import json
from pathlib import Path
import re


UTC = dt.timezone.utc
NTP_UNIX_DELTA = 2_208_988_800
KEYS = ("stratum", "rootdelay", "rootdisp", "refid", "reftime", "clock",
        "peer", "tc", "offset", "frequency", "sys_jitter", "clk_jitter", "clk_wander")


def timestamp(value):
    return dt.datetime.fromisoformat(value.replace("Z", "+00:00"))


def ntp_epoch(text):
    match = re.match(r"([0-9a-fA-F]{8})\.([0-9a-fA-F]{8})", text or "")
    if not match:
        return None
    return int(match[1], 16) - NTP_UNIX_DELTA + int(match[2], 16) / 2**32


def section(output, name):
    match = re.search(rf"(?ms)^__{name}__\n(.*?)^__{name}_RC__(\d+)\s*$", output)
    return (match[1], int(match[2])) if match else ("", None)


def peers_from(text):
    result = []
    for line in text.splitlines():
        parts = line.split()
        if len(parts) != 10 or parts[0] == "remote":
            continue
        remote = parts[0]
        tally = remote[0] if remote[0] in "*+x-#o" else " "
        if tally != " ":
            remote = remote[1:]
        try:
            result.append({"tally": tally, "remote": remote, "refid": parts[1],
                           "stratum": int(parts[2]), "type": parts[3],
                           "when_s": None if parts[4] == "-" else int(parts[4]),
                           "poll_s": int(parts[5]), "reach_octal": parts[6],
                           "delay_ms": float(parts[7]), "offset_ms": float(parts[8]),
                           "jitter_ms": float(parts[9])})
        except ValueError:
            continue
    return result


def parse(record):
    output = record.get("stdout") or ""
    rv, rv_rc = section(output, "RV")
    peer_text, peers_rc = section(output, "PEERS")
    pid_text, pid_rc = section(output, "PID")
    carp_text, carp_rc = section(output, "CARP")
    demotion_match = re.search(r"__DEMOTION__\nnet\.inet\.carp\.demotion:\s*(\d+)", output)
    status = re.search(r"status=[0-9a-fA-F]+\s+([^,]+),\s*([^,]+),\s*\d+ event,\s*([^,]+)", rv)
    fields = {}
    for key in KEYS:
        match = re.search(rf"\b{key}=([^\s,]+)", rv)
        fields[key] = match[1] if match else None
    for key in ("stratum", "rootdelay", "rootdisp", "offset", "sys_jitter"):
        try:
            fields[key] = float(fields[key])
        except (TypeError, ValueError):
            fields[key] = None
    clock = ntp_epoch(fields["clock"])
    reference = ntp_epoch(fields["reftime"])
    fields["reference_age_s"] = round(clock - reference, 3) if clock is not None and reference is not None else None
    fields["root_distance_ms"] = (round(fields["rootdelay"] / 2 + fields["rootdisp"], 3)
                                  if fields["rootdelay"] is not None and fields["rootdisp"] is not None else None)
    fields["leap_status"] = status[1] if status else None
    fields["sync_status"] = status[2] if status else None
    fields["event"] = status[3] if status else None
    peers = peers_from(peer_text)
    selected = [p for p in peers if p["tally"] == "*"]
    return {
        "round": record["round"], "node": record["node"],
        "planned_utc": record["planned_utc"], "begun_utc": record["begun_utc"],
        "ended_utc": record["ended_utc"], "ssh_rc": record.get("rc"),
        "rv_rc": rv_rc, "peers_rc": peers_rc, "pid_rc": pid_rc, "carp_rc": carp_rc,
        "remote_utc": output.splitlines()[0] if output else None,
        "fields": fields, "peers": peers,
        "selected_peer": selected[0] if len(selected) == 1 else None,
        "selected_count": len(selected),
        "pid": pid_text.strip() if pid_rc == 0 else None,
        "carp_master": len(re.findall(r"carp: MASTER", carp_text)),
        "carp_backup": len(re.findall(r"carp: BACKUP", carp_text)),
        "carp_demotion": int(demotion_match[1]) if demotion_match else None,
        "rv_raw": rv, "peers_raw": peer_text, "carp_raw": carp_text,
        "error": record.get("error"), "stderr": record.get("stderr"),
    }


def evaluate(series):
    summary = {}
    for node in ("A", "B"):
        rows = [r for r in series if r["node"] == node]
        failures, insufficient = [], []
        seen_rounds = {r["round"] for r in rows}
        if len(rows) != 36 or seen_rounds != set(range(36)):
            insufficient.append(f"cobertura={len(rows)}/36, rondas={sorted(seen_rounds)}")
        offsets, reftimes, pids = [], set(), set()
        for r in rows:
            label = f"ronda {r['round']}"
            lateness = (timestamp(r["begun_utc"]) - timestamp(r["planned_utc"])).total_seconds()
            if abs(lateness) > 15:
                insufficient.append(f"{label}: demora {lateness:.3f} s >15")
            if r["ssh_rc"] != 0 or r["rv_rc"] != 0 or r["peers_rc"] != 0:
                insufficient.append(f"{label}: ssh/rv/peers rc={r['ssh_rc']}/{r['rv_rc']}/{r['peers_rc']}")
                continue
            f = r["fields"]
            if f["leap_status"] != "leap_none" or f["sync_status"] != "sync_ntp":
                failures.append(f"{label}: leap/sync={f['leap_status']}/{f['sync_status']}")
            if f["stratum"] is None:
                insufficient.append(f"{label}: estrato ausente")
            elif not 2 <= f["stratum"] <= 4:
                failures.append(f"{label}: estrato={f['stratum']}")
            peer = r["selected_peer"]
            if r["selected_count"] != 1 or peer is None:
                failures.append(f"{label}: peer seleccionado={r['selected_count']}")
            else:
                try:
                    reach = int(peer["reach_octal"], 8)
                    if reach == 0:
                        failures.append(f"{label}: reach=0")
                except ValueError:
                    insufficient.append(f"{label}: reach ilegible")
                if peer["when_s"] is None or peer["when_s"] > peer["poll_s"] + 120:
                    failures.append(f"{label}: when={peer['when_s']}, poll={peer['poll_s']}")
            age = f["reference_age_s"]
            if age is None:
                insufficient.append(f"{label}: reftime/clock ilegible")
            elif age < 0 or age > 1800:
                failures.append(f"{label}: edad referencia={age} s")
            if f["reftime"]:
                reftimes.add(f["reftime"])
            distance = f["root_distance_ms"]
            if distance is None:
                insufficient.append(f"{label}: distancia raíz ilegible")
            elif distance > 100:
                failures.append(f"{label}: distancia raíz={distance} ms")
            offset = f["offset"]
            if offset is None:
                insufficient.append(f"{label}: offset ilegible")
            else:
                offsets.append((r["round"], offset))
                if abs(offset) > 30:
                    failures.append(f"{label}: |offset|={abs(offset)} ms")
            if r["pid"] is None:
                insufficient.append(f"{label}: PID ausente")
            else:
                pids.add(r["pid"])
            if r["carp_rc"] != 0 or r["carp_demotion"] is None:
                insufficient.append(f"{label}: CARP ilegible")
            elif ((node == "A" and (r["carp_master"], r["carp_backup"]) != (15, 0))
                  or (node == "B" and (r["carp_master"], r["carp_backup"]) != (0, 15))
                  or r["carp_demotion"] != 0):
                failures.append(f"{label}: CARP {r['carp_master']}M/{r['carp_backup']}B demotion={r['carp_demotion']}")
        if len(pids) > 1:
            failures.append(f"reinicio ntpd: PID={sorted(pids)}")
        if len(reftimes) < 2:
            if len(rows) == 36:
                failures.append(f"solo {len(reftimes)} reftime distintos en ventana")
            else:
                insufficient.append(f"solo {len(reftimes)} reftime distintos observados hasta ahora")
        final_offsets = [value for index, value in offsets if index >= 16]
        spread = max(final_offsets) - min(final_offsets) if len(final_offsets) >= 2 else None
        if len(final_offsets) != 20:
            insufficient.append(f"offsets finales={len(final_offsets)}/20")
        elif spread > 5:
            failures.append(f"amplitud últimas 20 rondas={spread:.3f} ms")
        summary[node] = {
            "rounds": len(rows), "failures": failures, "insufficient": insufficient,
            "status_without_log_check": "fallo" if failures else "indeterminado" if insufficient else "cumple_condicionado_a_logs",
            "offset_range_ms": [min(v for _, v in offsets), max(v for _, v in offsets)] if offsets else None,
            "last20_offset_spread_ms": round(spread, 6) if spread is not None else None,
            "distinct_reftimes": len(reftimes), "pids": sorted(pids),
            "max_root_distance_ms": max((r["fields"]["root_distance_ms"] for r in rows
                                         if r["fields"]["root_distance_ms"] is not None), default=None),
            "max_reference_age_s": max((r["fields"]["reference_age_s"] for r in rows
                                        if r["fields"]["reference_age_s"] is not None), default=None),
        }
    return summary


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("raw_jsonl", type=Path)
    parser.add_argument("sanitized_jsonl", type=Path)
    parser.add_argument("summary_json", type=Path)
    args = parser.parse_args()
    raw = [json.loads(line) for line in args.raw_jsonl.read_text(encoding="utf-8").splitlines() if line]
    # Accept the public, sanitized series as input for independent recalculation.
    series = [record if "fields" in record and "rv_raw" in record else parse(record)
              for record in raw]
    args.sanitized_jsonl.parent.mkdir(parents=True, exist_ok=True)
    with args.sanitized_jsonl.open("w", encoding="utf-8") as target:
        for record in series:
            target.write(json.dumps(record, ensure_ascii=False) + "\n")
    summary = evaluate(series)
    args.summary_json.write_text(json.dumps(summary, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps(summary, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
