# Intervención pendiente de autorización separada

[Primero revisar el cálculo](README.md#5-propuesta-para-esxi). Propuesta de 200 a 384 GiB para un único disco de Sensor1. No se han ejecutado los bloques de cambio. El equipo de gestión carece de `govc` y de configuración autenticada de ESXi. La cuenta de Sensor1 recibió solicitud de contraseña en `sudo -n vgs`. Se requiere un administrador en consola para el mantenimiento, sin compartir credenciales ni ampliar sudo general.

## Lecturas previas

El operador puede aclarar la atribución residual sin copiar originales. Solo se necesitan los tamaños agregados de cada árbol y los tamaños de las imágenes y parciales. Ejecutar en cada sistema con el propietario o administrador.

```bash
# Sensor1
sudo du -x -B1 --max-depth=2 /home/uziel/trabajo-cyberflow
sudo find /home/uziel/trabajo-cyberflow -xdev -type f \( -name '*.sqlite*' -o -name '*.img' -o -name '*.parcial*' \) -printf '%b %s\n'
# VM-GESTION, únicamente este comando
sudo du -x -B1 --max-depth=1 /srv/cf-datos/reproduccion-uziel-20261212
```

En `find` la primera columna cuenta bloques de 512 B y la segunda mide longitud. No sumar los hijos otra vez. Para la preparación en Sensor1, entrar en Bash de administración solo en una ventana aprobada. Confirmar ausencia de campañas, cierres y transferencias. Si una comprobación falla, detener el procedimiento y guardar la salida.

```bash
set -euo pipefail
umask 077
test "$(id -u)" = 0
test "$(hostname -s)" = cyberflow-sensor
test "$(findmnt -n -o SOURCE /)" = /dev/mapper/ubuntu--vg-ubuntu--lv
test "$(findmnt -n -o FSTYPE /)" = ext4
test "$(blockdev --getsize64 /dev/sda)" = 214748364800
test "$(blockdev --getsize64 /dev/sda3)" = 211472596480
test "$(blockdev --getsize64 /dev/ubuntu-vg/ubuntu-lv)" = 211468419072
lsblk -b -o NAME,HCTL,TYPE,SIZE,FSTYPE,START,UUID,MOUNTPOINTS /dev/sda
readlink -f /sys/class/block/sda/device
pvs --units b --nosuffix -o pv_name,pv_size,pv_free,pv_uuid,vg_name
vgs --units b --nosuffix -o vg_name,vg_free,vg_extent_size
lvs -o vg_name,lv_name,lv_size,devices
df -B1 -P /
for x in sfdisk growpart vgcfgbackup pvresize lvextend resize2fs mkfs.ext4 fallocate losetup; do command -v "$x"; done
```

Verificar que sda3 es la última partición y único PV del grupo, libre inicial del VG cero, distribución lineal dedicada y extensión compatible con 183 GiB. Revisar el sistema de archivos y cualquier error de E/S antes de proseguir.

## Respaldo y consola de ESXi

Exigir copia completa restaurable de la VM en otro almacenamiento, comprobación de restauración, inventario de VMDK/controladoras y registro de la ventana. Guardar además la tabla y metadatos de LVM. El directorio de respaldo debe ser nuevo.

```bash
R=/var/lib/cyberflow-respaldos/B4-capacidad-384
mkdir -m 700 "$R"
sfdisk --dump /dev/sda > "$R/particiones.sfdisk"
cat /sys/class/block/sda3/start > "$R/inicio-sda3"
vgcfgbackup -f "$R/ubuntu-vg.conf" ubuntu-vg
lsblk -b -J -o NAME,SIZE,START,FSTYPE,UUID,MOUNTPOINTS > "$R/discos.json"
(cd "$R" && sha256sum particiones.sfdisk inicio-sda3 ubuntu-vg.conf discos.json > SHA256SUMS && sha256sum -c SHA256SUMS)
```

Copiar el respaldo fuera de la VM y cotejar sus hashes allí. En vSphere identificar la VM por `cyberflow-sensor`, inventario y correspondencia del único disco de 214748364800 B con el HCTL invitado `2:0:0:0`. No inferir el número de controladora ESXi directamente de HCTL. Registrar nombre real y ruta VMDK, ausencia de instantáneas o consolidación pendiente y datastore con capacidad física para 197568495616 B adicionales más sobrecarga y política del sitio. Ante ambigüedad, detener. En Editar configuración, cambiar **solo ese VMDK a 384 GiB**. Confirmar 412316860416 B. La [guía del fabricante](https://knowledge.broadcom.com/external/article?articleNumber=323136) distingue disco virtual y filesystem invitado.

## Tras el cambio autorizado del VMDK

En la misma sesión de Sensor1. Ante tamaño antiguo, detenerse y coordinar un reinicio de mantenimiento autorizado. No reiniciar automáticamente. La [simulación de growpart](https://manpages.debian.org/bookworm/cloud-guest-utils/growpart.1.en.html) debe conservar el inicio de sda3 y las otras particiones.

```bash
echo 1 > /sys/class/block/sda/device/rescan
udevadm settle
test "$(blockdev --getsize64 /dev/sda)" = 412316860416
(cd "$R" && sha256sum -c SHA256SUMS)
growpart -N /dev/sda 3
```

Después de validar la simulación, ampliar en orden [PV](https://man7.org/linux/man-pages/man8/pvresize.8.html), [LV](https://man7.org/linux/man-pages/man8/lvextend.8.html) y [ext4](https://man7.org/linux/man-pages/man8/resize2fs.8.html). Se deja el resto de extents sin asignar.

```bash
growpart /dev/sda 3
udevadm settle
cmp "$R/inicio-sda3" /sys/class/block/sda3/start
test "$(blockdev --getsize64 /dev/sda3)" -ge 407967350272
pvresize /dev/sda3
pvs --units b --nosuffix -o pv_name,pv_size,pv_free,vg_name
test "$(vgs --noheadings --units b --nosuffix -o vg_free ubuntu-vg | xargs)" -ge 196494753792
lvextend -L +183G /dev/ubuntu-vg/ubuntu-lv /dev/sda3
test "$(blockdev --getsize64 /dev/ubuntu-vg/ubuntu-lv)" = 407963172864
resize2fs /dev/ubuntu-vg/ubuntu-lv
findmnt /
lsblk -b -o NAME,SIZE,TYPE,FSTYPE,MOUNTPOINTS /dev/sda
df -B1 -P / | tee "$R/df-ampliado.txt"
F=$(df -B1 --output=avail / | tail -1 | xargs)
test "$F" -ge 264071750655
```

Cualquier cambio parcial queda registrado. No reducir el disco, el PV ni el LV ni reescribir la tabla antigua en caliente. Ante fallo aislar la VM y recuperar desde la copia comprobada bajo control del administrador. Los metadatos por sí solos no restauran el contenido.

## Cuota física, solo tras autorizarla y comprobar el libre

Se propone un directorio nuevo bajo control de root, sin reemplazar imágenes. Volver a tomar F inmediatamente antes del pago. [Preasignar](https://man7.org/linux/man-pages/man1/fallocate.1.html) tras crear ext4, igual que en el ensayo. Sin persistencia automática ni limpieza de parciales.

```bash
test "$(hostname -s)" = cyberflow-sensor
F=$(df -B1 --output=avail / | tail -1 | xargs)
test "$F" -ge 264071750655
RES=$(( (F+4)/5 ))
if ((RES < 25623970612)); then RES=25623970612; fi
D=/var/lib/cyberflow-b4-cuota
mkdir -m 755 "$D"
I=$D/cierre.img
M=$D/sqlite
mkdir -m 755 "$M"
(set -o noclobber; : > "$I")
test -f "$I"
test ! -L "$I"
truncate -s 4294967296 "$I"
mkfs.ext4 -q -m 0 -F "$I"
fallocate -l 4294967296 "$I"
sync -f "$I"
mount -o loop,nodev,nosuid,noexec "$I" "$M"
mountpoint -q "$M"
test "$(findmnt -n -o FSTYPE --target "$M")" = ext4
findmnt --target "$M"
losetup -j "$I"
chown m4rk:"$(id -gn m4rk)" "$M"
chmod 700 "$M"
COSTE=$(( $(stat -c %b "$I") * 512 ))
test "$COSTE" -ge 4294967296
test "$COSTE" -le 4294971392
test "$(df -B1 --output=avail "$M" | tail -1 | xargs)" -ge 3376974740
test "$(df -B1 --output=avail / | tail -1 | xargs)" -ge "$((RES+211257400524-4294971392))"
printf 'libre_previo=%s reserva=%s coste=%s\n' "$F" "$RES" "$COSTE" > "$R/pago.txt"
df -B1 -P / "$M" > "$R/df-cuota.txt"
sha256sum "$R/pago.txt" "$R/df-cuota.txt"
```

Si los costes exceden lo modelado o las identidades cambian, conservar y recalcular. No usar espacio de la reserva. Para retirar el montaje en una ventana autorizada, confirmar que no hay procesos, descriptores ni cierres activos, ejecutar `sync -f "$M"`, `umount "$M"` y comprobar que `losetup -j "$I"` queda vacío. Guardar imagen y parciales, sin formatear de nuevo ni desmontar a la fuerza.

## Admisión posterior, sin arrancar la campaña

Congelar el plan del ID real con rutas disjuntas, contadores iniciales de bloques y dispositivos medidos, ancla e inodo de EVE, reserva calculada y límites de la versión 9. La imagen ya pagada queda fuera de `restante`. Fijar `temporales=56087000000`, `drenaje=83214991360` y mantener F previo como base de reserva de Sensor1. El contrato de cierre debe indicar la imagen y montaje anteriores, anfitrión `/`, 4294967296 B lógicos y de cuota, reserva RES, un cotejo, 1800 s y 4000000 KiB. Usar una sola versión congelada para las tres etapas. El presupuesto numérico y el doble de esta entrega **no son plantillas de ejecución**.

En VM-GESTION con el plan resuelto guardar su SHA fuera del árbol de ejecución y cotejarlo con el registro del lanzador, el argumento del vigía y la copia de Sensor1 antes del cierre. Usar las siguientes órdenes únicamente en la fase de admisión. PLAN y H deben apuntar a la copia y huella fijadas independientemente y disponibles en cada equipo.

```bash
# VM-GESTION
test "$(sha256sum "$PLAN" | cut -d' ' -f1)" = "$H"
python3 -B "$HOME/cyberflow-v2/codigo/operacion/presupuesto_vivo.py" "$PLAN"
# Sensor1 como propietario operativo
python3 -B "$HOME/cyberflow-v2/codigo/operacion/plan_cierre.py" "$PLAN" --sha256 "$H" --comprobar-montaje
stat -c '%d:%i %U %a' "$HOME/cyberflow-v2/codigo/operacion/cierre-temporales.lock"
```

Verificar los 12 hashes por equipo del [plan instalado](../resolucion-20261212/plan-despliegue-candidato.json) y respaldar cualquier cambio antes de instalarlo. Ensayar únicamente las diferencias sobre la cuota real, con un proceso técnico que retenga el mismo candado, rechazo concurrente RC 75 y conservación de un parcial identificado tras fallo. Exigir permisos efectivos de lectura y escritura, identidad del loop y rechazo ante SHA, montaje o reserva incorrectos. Un fichero de huella no vacío en el bastión no acredita por sí mismo igualdad. No iniciar el lanzador para esta verificación. Sin estas pruebas y sin resolver el caso de escritor persistente, la decisión permanece bloqueada.
