#!/usr/bin/env bash
# Ejecutar solo después de ampliar Hard disk 1 de SRV-DMZ-CYBERFLOW a 36 GiB en ESXi.
set -euo pipefail

REF=/home/adminsrvdmz/cyberflow-v2/extremo/V2-PILOTO-20261129T204311Z.pcap
HASH=8fa9308d27e84f7926f7c90fc97aed8bdd3f16c6bf6d4c473bf5839c87d937f2
DESTINO_B=38654705664
PRESUPUESTO_PATRON_B=14111073387
PRESUPUESTO_GLOBAL_B=21258491257

[[ $EUID == 0 ]] || { echo 'requiere sudo' >&2; exit 2; }
[[ $(blockdev --getsize64 /dev/sda) == "$DESTINO_B" ]] || {
  echo "disco aún no es exactamente 36 GiB: $(blockdev --getsize64 /dev/sda) B" >&2; exit 2;
}
[[ $(findmnt -n -o SOURCE /) == /dev/mapper/ubuntu--vg-ubuntu--lv ]] || exit 2
[[ $(findmnt -n -o FSTYPE /) == ext4 ]] || exit 2
[[ -f $REF ]] || exit 2
echo "$HASH  $REF" | sha256sum -c -
! pgrep -af '[t]cpdump .*V2-' || { echo 'captura V2 activa' >&2; exit 2; }
for c in growpart sgdisk sfdisk pvresize lvextend resize2fs vgcfgbackup; do
  command -v "$c" >/dev/null || { echo "falta $c" >&2; exit 2; }
done

RESPALDO=/home/adminsrvdmz/cyberflow-v2/resguardos/ampliacion-srvdmz-$(date -u +%Y%m%dT%H%M%SZ)
mkdir -p "$RESPALDO"
date -u +%FT%TZ | tee "$RESPALDO/inicio_utc.txt"
sfdisk --dump /dev/sda > "$RESPALDO/sda-antes.sfdisk"
sgdisk --backup="$RESPALDO/sda-antes.gpt" /dev/sda
vgcfgbackup -f "$RESPALDO/ubuntu-vg-antes.conf" ubuntu-vg
lsblk -b -o NAME,SIZE,FSTYPE,MOUNTPOINT,TYPE | tee "$RESPALDO/lsblk-antes.txt"
df -B1 / | tee "$RESPALDO/df-antes.txt"
sha256sum "$REF" | tee "$RESPALDO/referencia-antes.sha256"

growpart /dev/sda 3
udevadm settle
[[ $(blockdev --getsize64 /dev/sda3) -gt 30000000000 ]] || {
  echo 'el kernel no ve la partición ampliada; detener y reiniciar invitado antes de continuar' >&2; exit 3;
}
pvresize /dev/sda3
lvextend -l +100%FREE /dev/ubuntu-vg/ubuntu-lv
resize2fs /dev/ubuntu-vg/ubuntu-lv

date -u +%FT%TZ | tee "$RESPALDO/fin_utc.txt"
lsblk -b -o NAME,SIZE,FSTYPE,MOUNTPOINT,TYPE | tee "$RESPALDO/lsblk-despues.txt"
df -B1 / | tee "$RESPALDO/df-despues.txt"
sha256sum "$REF" | tee "$RESPALDO/referencia-despues.sha256"
echo "$HASH  $REF" | sha256sum -c -
LIBRE_B=$(df -B1 --output=avail / | tail -1 | tr -d ' ')
printf 'libre_b=%s\nholgura_patron_b=%s\nholgura_global_b=%s\nrespaldo=%s\n' \
  "$LIBRE_B" "$((LIBRE_B-PRESUPUESTO_PATRON_B))" \
  "$((LIBRE_B-PRESUPUESTO_GLOBAL_B))" "$RESPALDO"
(( LIBRE_B > PRESUPUESTO_GLOBAL_B )) || exit 4
