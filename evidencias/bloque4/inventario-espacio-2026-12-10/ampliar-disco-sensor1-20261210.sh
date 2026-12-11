#!/bin/bash
# Sensor1: ampliar la raíz LVM en caliente tras subir el disco en ESXi (180 -> 200 GB).
# No para servicios ni reinicia. Ejecutar: sudo bash ~/ampliar-disco-sensor1-20261210.sh
set -euo pipefail
echo 1 > /sys/class/block/sda/device/rescan
sleep 2
lsblk -o NAME,SIZE,TYPE,MOUNTPOINT /dev/sda
df -h /
growpart /dev/sda 3 || echo "(growpart: nada que ampliar o ya ampliado)"
pvresize /dev/sda3
lvextend -r -l +100%FREE /dev/ubuntu-vg/ubuntu-lv || echo "(lvextend: sin espacio libre nuevo)"
echo "== Resultado"
lsblk -o NAME,SIZE,TYPE,MOUNTPOINT /dev/sda
df -h /
