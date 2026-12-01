#!/usr/bin/env python3
"""Offline validation of the prepared DC1 role against its saved configuration."""

import argparse
import hashlib
import json
from pathlib import Path
import re

import jinja2
import yaml


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", type=Path, default=Path("/home/gadmin"))
    parser.add_argument("--chrony-original", type=Path, required=True)
    args = parser.parse_args()
    task_file = args.root / "ansible/roles/samba_ad_dc/tasks/06_tiempo.yml"
    host_file = args.root / "ansible/host_vars/ad-dc.yml"
    dc2_file = args.root / "ansible/host_vars/ad-dc2.yml"
    tasks = yaml.safe_load(task_file.read_text())
    host = yaml.safe_load(host_file.read_text())
    dc2 = yaml.safe_load(dc2_file.read_text())
    assert host["ad_ntp_source"] == "10.10.10.1"
    assert "ad_ntp_source" not in dc2
    remove = tasks[0]["ansible.builtin.lineinfile"]
    assert tasks[0]["when"] == "ad_ntp_source is defined"
    assert remove["state"] == "absent" and remove["backup"] is True
    pattern = re.compile(remove["regexp"])
    original = args.chrony_original.read_text()
    kept = [line for line in original.splitlines() if not pattern.search(line)]
    rendered = jinja2.Environment(undefined=jinja2.StrictUndefined).from_string(
        tasks[1]["ansible.builtin.blockinfile"]["block"]
    ).render(ad_ntp_source=host["ad_ntp_source"], ad_dns_forwarder="10.10.10.1")
    assert tasks[1]["ansible.builtin.blockinfile"]["marker"] == (
        "# {mark} GESTIONADO POR ANSIBLE - samba_ad_dc")
    assert tasks[1]["ansible.builtin.blockinfile"]["backup"] is True
    begin = kept.index("# BEGIN GESTIONADO POR ANSIBLE - samba_ad_dc")
    end = kept.index("# END GESTIONADO POR ANSIBLE - samba_ad_dc")
    final = kept[:begin + 1] + rendered.splitlines() + kept[end:]
    sources = [line for line in final if re.match(r"^\s*(pool|server|peer|sourcedir|confdir)\s+", line)]
    assert sources == ["server 10.10.10.1 iburst"], sources
    for essential in ["ntpsigndsocket /var/lib/samba/ntp_signd",
                      "allow 10.10.0.0/16", "rtcsync", "makestep 1 3",
                      "keyfile /etc/chrony/chrony.keys"]:
        assert essential in final, essential
    assert "pool 10.10.10.1 iburst" not in final
    # A subsequent run must find nothing to remove.
    assert not any(pattern.search(line) for line in final)
    dc2_rendered = jinja2.Environment(undefined=jinja2.StrictUndefined).from_string(
        tasks[1]["ansible.builtin.blockinfile"]["block"]
    ).render(ad_dns_forwarder="10.10.10.1")
    assert "pool 10.10.10.1 iburst" in dc2_rendered
    print(json.dumps({
        "validated": True, "dc1_effective_source_directives": sources,
        "dc1_original_sha256": hashlib.sha256(args.chrony_original.read_bytes()).hexdigest(),
        "signed_ntp_and_ad_parameters_preserved": True,
        "dc2_branch_unchanged": True,
        "second_run_source_removals": 0,
    }, indent=2))


if __name__ == "__main__":
    main()
