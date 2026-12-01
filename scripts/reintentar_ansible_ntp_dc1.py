#!/usr/bin/env python3
"""Preserve the failed marker attempt, restore exact originals and reprepare source."""

import hashlib
from pathlib import Path
import shutil
import subprocess


BASE = Path("/home/gadmin")
STAMP = "20261201T191914Z"
EXPECTED = {
    "instalar_ansible.sh": ("f016b95b299646537fc0a6a0410de062cbcab2ddae86f7287678cc0617cdb492",
                            "f8ee832cddfc14f3763def2808bfd4bf9da4355270d8775d194eff1ccd2b5877"),
    "ansible/roles/samba_ad_dc/tasks/06_tiempo.yml":
        ("a709dd16cc6216df84c7e846ce4396eb2b894b6b87544fbc8bd5ac0ec23f85ce",
         "4b6d2ab2b4eac76bacd1329a4709e029157be0ef72c88e3ae9c252cfd30959ca"),
    "ansible/host_vars/ad-dc.yml":
        ("4b3d1dbb56d19731da73297f2f7fd4cccf32b7e47a84f017c0c53a170ad7f477",
         "b49b607e9f4793890cad603f44493cc1b4a5f50f773080dd1eff0e3df9b269c1"),
}


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    rows = []
    for rel, (wrong, original) in EXPECTED.items():
        current = BASE / rel
        backup = current.with_name(current.name + f".antes-b4-{STAMP}")
        if sha(current) != wrong or sha(backup) != original:
            raise SystemExit(f"Unexpected concurrent change: {current}")
        rows.append((current, backup))
    for current, backup in rows:
        failed = current.with_name(current.name + ".intento-marcador-b4-20261201")
        if failed.exists():
            raise SystemExit(f"Failed-attempt backup already exists: {failed}")
        shutil.copy2(current, failed)
        shutil.copy2(backup, current)
        print(f"preserved={failed} sha256={sha(failed)} restored={current} sha256={sha(current)}")
    subprocess.run(["python3", "/home/gadmin/preparar_ansible_ntp_dc1_b4.py",
                    "--apply", "--diff", "/home/gadmin/ntp-dc1-b4.patch"],
                   check=True)


if __name__ == "__main__":
    main()
