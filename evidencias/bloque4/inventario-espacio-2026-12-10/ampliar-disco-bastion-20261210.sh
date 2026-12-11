#!/bin/bash
# Bastión (VM-GESTION): usar los 80 GB añadidos a /dev/sda como partición nueva montada en /srv/cf-datos.
# No toca sda1 (raíz) ni la swap. Ejecutar: sudo bash ~/ampliar-disco-bastion-20261210.sh
set -euo pipefail
D=/dev/sda
echo "== 1. Releer tamaño del disco"
echo 1 > /sys/class/block/sda/device/rescan
sleep 2
lsblk -o NAME,SIZE,TYPE,MOUNTPOINT $D
TAM=$(($(cat /sys/block/sda/size) * 512 / 1024 / 1024 / 1024))
[ "$TAM" -ge 90 ] || { echo "El kernel sigue viendo ${TAM} GiB: revisa el cambio en ESXi"; exit 1; }
if [ -e ${D}3 ]; then echo "sda3 ya existe; no creo nada"; else
  echo "== 2. Tabla actual"
  sfdisk -d $D | tee /root/sda-tabla-antes-20261210.txt
  echo "== 3. Crear sda3 primaria en el espacio libre del final"
  echo ',,83' | sfdisk --no-reread --append $D
  partx -a ${D} 2>/dev/null || partx -u ${D}
  sleep 2
fi
lsblk -o NAME,SIZE,TYPE,FSTYPE,MOUNTPOINT $D
blkid ${D}3 | grep -q cf-datos || mkfs.ext4 -L cf-datos ${D}3
mkdir -p /srv/cf-datos
grep -q 'LABEL=cf-datos' /etc/fstab || echo 'LABEL=cf-datos /srv/cf-datos ext4 defaults,nofail 0 2' >> /etc/fstab
mountpoint -q /srv/cf-datos || mount /srv/cf-datos
chown gadmin:gadmin /srv/cf-datos
echo "== Resultado"
df -h / /srv/cf-datos
