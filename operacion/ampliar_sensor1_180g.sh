#!/usr/bin/env bash
# Ampliación única y conservadora del sistema raíz de Sensor1 tras llevar sda a 180 GiB.
# Uso: bash este_script --comprobar (sin privilegios); sudo bash este_script (una vez).
set -euo pipefail
export PATH=/usr/sbin:/usr/bin:/sbin:/bin

DISCO=/dev/sda
PARTICION=/dev/sda3
LV=/dev/ubuntu-vg/ubuntu-lv
RAIZ=/dev/mapper/ubuntu--vg-ubuntu--lv
MIN_DISCO_B=190000000000
MIN_PART_B=170000000000
MIN_LIBRE_B=69000000000

comprobar() {
  [ "$(hostname)" = cyberflow-sensor ] || { echo 'equipo distinto de Sensor1' >&2; exit 1; }
  [ "$(findmnt -no SOURCE /)" = "$RAIZ" ] || { echo 'raíz inesperada' >&2; exit 1; }
  [ "$(findmnt -no FSTYPE /)" = ext4 ] || { echo 'sistema de archivos inesperado' >&2; exit 1; }
  [ "$(lsblk -nrpo NAME,TYPE "$DISCO" | awk '$2=="part" {ultimo=$1} END {print ultimo}')" = "$PARTICION" ] \
    || { echo 'sda3 no es la última partición' >&2; exit 1; }
  disco_b=$(lsblk -b -dn -o SIZE "$DISCO" | tr -d ' ')
  [ "$disco_b" -ge "$MIN_DISCO_B" ] || { echo "disco demasiado pequeño: $disco_b" >&2; exit 1; }
  echo "disco_b=$disco_b particion_b=$(lsblk -b -dn -o SIZE "$PARTICION" | tr -d ' ') raiz=$RAIZ fs=ext4"
  lsblk -b -o NAME,SIZE,FSTYPE,MOUNTPOINT,TYPE "$DISCO"
  df -B1 /
}

if [ "${1:-}" = --comprobar ]; then
  comprobar
  exit 0
fi
[ "$#" -eq 0 ] || { echo 'argumento no reconocido' >&2; exit 2; }
[ "$(id -u)" -eq 0 ] || { echo 'ejecutar con sudo' >&2; exit 1; }

umask 022
LOG=/tmp/cf-ampliar-sensor1.log
exec > >(tee -a "$LOG") 2>&1
echo "inicio_utc=$(date -u +%FT%TZ)"
comprobar
echo '== Respaldo de tabla y estado LVM antes'
sfdisk -d "$DISCO" > /tmp/cf-ampliar-sda.before.sfdisk
pvs; vgs; lvs

particion_b=$(lsblk -b -dn -o SIZE "$PARTICION" | tr -d ' ')
if [ "$particion_b" -lt "$MIN_PART_B" ]; then
  echo '== Ampliar última partición'
  growpart "$DISCO" 3
  partprobe "$DISCO" || true
  udevadm settle
fi
particion_b=$(lsblk -b -dn -o SIZE "$PARTICION" | tr -d ' ')
[ "$particion_b" -ge "$MIN_PART_B" ] || {
  echo "kernel aún ve partición pequeña ($particion_b); reiniciar Sensor1 y continuar después" >&2
  exit 3
}

echo '== Ampliar volumen físico y lógico'
pvresize "$PARTICION"
libres=$(vgs --noheadings -o vg_free_count ubuntu-vg | tr -d ' ')
if [ "$libres" -gt 0 ]; then
  lvextend -l +100%FREE "$LV"
fi
echo '== Ampliar ext4 en línea'
resize2fs "$LV"
sfdisk -d "$DISCO" > /tmp/cf-ampliar-sda.after.sfdisk
pvs; vgs; lvs
lsblk -b -o NAME,SIZE,FSTYPE,MOUNTPOINT,TYPE "$DISCO"
df -B1 /
libre_b=$(df -B1 --output=avail / | tail -1 | tr -d ' ')
[ "$libre_b" -ge "$MIN_LIBRE_B" ] || { echo "espacio insuficiente: $libre_b" >&2; exit 4; }
echo "aceptacion=ok libre_b=$libre_b fin_utc=$(date -u +%FT%TZ)"
