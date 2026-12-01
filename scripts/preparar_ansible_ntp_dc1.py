#!/usr/bin/env python3
"""Prepare, but never run, DC1's single-source signed NTP Ansible change."""

import argparse
import datetime as dt
import difflib
import hashlib
import json
import os
from pathlib import Path
import shutil


EXPECTED = {
    "instalar_ansible.sh": "f8ee832cddfc14f3763def2808bfd4bf9da4355270d8775d194eff1ccd2b5877",
    "ansible/roles/samba_ad_dc/tasks/06_tiempo.yml": "4b6d2ab2b4eac76bacd1329a4709e029157be0ef72c88e3ae9c252cfd30959ca",
    "ansible/host_vars/ad-dc.yml": "b49b607e9f4793890cad603f44493cc1b4a5f50f773080dd1eff0e3df9b269c1",
}

OLD_TASK = """- name: Configurar chrony con el socket de firma de Samba
  ansible.builtin.blockinfile:
    path: /etc/chrony/chrony.conf
    marker: \"# {mark} GESTIONADO POR ANSIBLE - samba_ad_dc\"
    block: |
      pool {{ ad_dns_forwarder }} iburst
      ntpsigndsocket /var/lib/samba/ntp_signd
      allow 10.10.0.0/16
  notify: reiniciar chronyd
"""
NEW_TASK = """- name: Retirar fuentes alternativas de la plantilla actual solo en DC1
  ansible.builtin.lineinfile:
    path: /etc/chrony/chrony.conf
    regexp: '^(pool 2\\.debian\\.pool\\.ntp\\.org iburst|sourcedir /run/chrony-dhcp|sourcedir /etc/chrony/sources\\.d|confdir /etc/chrony/conf\\.d)$'
    state: absent
    backup: true
  when: ad_ntp_source is defined
  notify: reiniciar chronyd

- name: Configurar chrony con el socket de firma de Samba
  ansible.builtin.blockinfile:
    path: /etc/chrony/chrony.conf
    marker: \"# {mark} GESTIONADO POR ANSIBLE - samba_ad_dc\"
    block: |
      {% if ad_ntp_source is defined %}
      server {{ ad_ntp_source }} iburst
      {% else %}
      pool {{ ad_dns_forwarder }} iburst
      {% endif %}
      ntpsigndsocket /var/lib/samba/ntp_signd
      allow 10.10.0.0/16
    backup: true
  notify: reiniciar chronyd
"""
OLD_HOST = "ad_dc_hostname: vm-ad-dc\n\n# Doble-conectado"
NEW_HOST = "ad_dc_hostname: vm-ad-dc\n# Solo DC1 usa la fuente NTP unica; no se cambia el DNS forwarder ni DC2.\nad_ntp_source: 10.10.10.1\n\n# Doble-conectado"


def sha(data):
    return hashlib.sha256(data).hexdigest()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", type=Path, default=Path("/home/gadmin"))
    parser.add_argument("--apply", action="store_true", help="edit Ansible source only; never execute Ansible")
    parser.add_argument("--diff", type=Path, required=True)
    args = parser.parse_args()
    changes = {}
    for rel, expected in EXPECTED.items():
        path = args.root / rel
        old_bytes = path.read_bytes()
        if sha(old_bytes) != expected:
            raise SystemExit(f"Source differs; not writing: {path} sha256={sha(old_bytes)}")
        old = old_bytes.decode("utf-8")
        if "06_tiempo.yml" in rel:
            if old.count(OLD_TASK) != 1:
                raise SystemExit(f"Expected task not unique in {path}")
            new = old.replace(OLD_TASK, NEW_TASK)
        elif rel == "instalar_ansible.sh":
            if old.count(OLD_TASK) != 1 or old.count(OLD_HOST) != 1:
                raise SystemExit(f"Expected generator snippets not unique in {path}")
            new = old.replace(OLD_TASK, NEW_TASK).replace(OLD_HOST, NEW_HOST)
        else:
            if old.count(OLD_HOST) != 1:
                raise SystemExit(f"Expected DC1 host vars not unique in {path}")
            new = old.replace(OLD_HOST, NEW_HOST)
        changes[rel] = (path, old, new)
    all_diff = "".join("".join(difflib.unified_diff(old.splitlines(True), new.splitlines(True),
                        fromfile=f"a/{rel}", tofile=f"b/{rel}"))
                       for rel, (_, old, new) in changes.items())
    args.diff.write_text(all_diff, encoding="utf-8")
    stamp = dt.datetime.now(dt.timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    manifest = {"applied_to_ansible_source": args.apply, "utc": stamp, "files": {}}
    if args.apply:
        for rel, (path, old, new) in changes.items():
            backup = path.with_name(path.name + ".antes-b4-" + stamp)
            shutil.copy2(path, backup)
            temp = path.with_name(path.name + ".b4-temporal")
            temp.write_text(new, encoding="utf-8")
            os.chmod(temp, path.stat().st_mode & 0o777)
            os.replace(temp, path)
            manifest["files"][rel] = {"before": sha(old.encode()), "after": sha(new.encode()),
                                      "backup": str(backup), "backup_sha256": sha(backup.read_bytes())}
    else:
        for rel, (_, old, new) in changes.items():
            manifest["files"][rel] = {"before": sha(old.encode()), "proposed": sha(new.encode())}
    print(json.dumps(manifest, indent=2))


if __name__ == "__main__":
    main()
