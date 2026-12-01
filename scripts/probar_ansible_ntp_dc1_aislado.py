#!/usr/bin/env python3
"""Run the prepared Ansible NTP tasks twice on a local fixture, never on DC1."""

import argparse
import hashlib
import json
from pathlib import Path
import re
import shutil
import subprocess
import tempfile

import yaml


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--task-file", type=Path, required=True)
    p.add_argument("--chrony-original", type=Path, required=True)
    p.add_argument("--result", type=Path, required=True)
    args = p.parse_args()
    directory = Path(tempfile.mkdtemp(prefix="cf-ntp-dc1-fixture-"))
    fixture = directory / "chrony.conf"
    shutil.copy2(args.chrony_original, fixture)
    tasks = yaml.safe_load(args.task_file.read_text())[:2]
    for task in tasks:
        task.pop("notify", None)
        module = task.get("ansible.builtin.lineinfile", task.get("ansible.builtin.blockinfile"))
        module["path"] = str(fixture)
    playbook = directory / "test.yml"
    playbook.write_text(yaml.safe_dump([{
        "hosts": "localhost", "connection": "local", "gather_facts": False,
        "become": False, "vars": {"ad_ntp_source": "10.10.10.1",
                                 "ad_dns_forwarder": "10.10.10.1"},
        "tasks": tasks,
    }], sort_keys=False))
    runs = []
    for index in (1, 2):
        result = subprocess.run(["ansible-playbook", "-i", "localhost,", str(playbook)],
                                cwd=directory, capture_output=True, text=True, timeout=90)
        recap = re.search(r"ok=(\d+)\s+changed=(\d+)\s+unreachable=(\d+)\s+failed=(\d+)",
                          result.stdout)
        runs.append({"run": index, "rc": result.returncode,
                     "recap": recap.group(0) if recap else None,
                     "stdout": result.stdout, "stderr": result.stderr})
        if result.returncode != 0:
            break
    source_lines = [line for line in fixture.read_text().splitlines()
                    if re.match(r"^\s*(pool|server|peer|sourcedir|confdir)\s+", line)]
    assert len(runs) == 2 and all(x["rc"] == 0 for x in runs), runs
    assert re.search(r"changed=0", runs[1]["recap"]), runs[1]["recap"]
    assert source_lines == ["server 10.10.10.1 iburst"], source_lines
    assert "ntpsigndsocket /var/lib/samba/ntp_signd" in fixture.read_text()
    output = {"fixture_only": True, "fixture": str(fixture),
              "original_sha256": sha(args.chrony_original), "final_sha256": sha(fixture),
              "source_lines": source_lines, "runs": runs}
    args.result.write_text(json.dumps(output, indent=2, ensure_ascii=False) + "\n")
    print(json.dumps({"fixture_only": True, "source_lines": source_lines,
                      "runs": [{"run": x["run"], "rc": x["rc"], "recap": x["recap"]} for x in runs]}))


if __name__ == "__main__":
    main()
