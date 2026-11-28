# B4: ampliación de disco de Sensor1 (28-nov-2026)

## Estado tras ampliar el disco virtual

A las 18:46 UTC Sensor1 volvió a estar encendido y `/dev/sda` pasó de 80 a **180 GiB** (193 273 528 320 bytes). `/dev/sda3` y el volumen lógico de la raíz siguen en 82 623 577 600 y 82 619 400 192 bytes, respectivamente; ext4 dispone de unos 15,7 GB libres. El laboratorio dio `parado: si`: V2 detenido, V1 permanente activo. No se borró ni trasladó ningún original.

`m4rk` pertenece al grupo sudo, pero `sudo -n` requiere contraseña para `growpart` y LVM; SSH como root no está disponible. El disco virtual ya está ampliado por el usuario. **Falta aplicar y verificar la ampliación dentro del invitado.**

## Procedimiento preparado

`operacion/ampliar_sensor1_180g.sh` está copiado en Sensor1 como `/tmp/cf-ampliar-sensor1.sh`, con SHA-256 idéntico `a5c357a5d4c10241ca7c42b0db4bf6dbc9f0a96f4b26a2e3fe79279c495f3f35`. `bash -n` y `--comprobar` terminaron rc 0. La primera versión del preflight falló porque `blockdev` no permite lectura sin privilegios; se corrigió para usar `lsblk`, sin tocar particiones. Se conservan ambos registros en `evidencias/bloque4/piloto-guardas-2026-11-28/`.

El script exige host, raíz ext4/LVM y que `/dev/sda3` sea la última partición; guarda la tabla de particiones y estado LVM antes del cambio, extiende `sda3`, PV, LV y ext4, y comprueba **≥69 000 000 000 bytes libres**. Escribe `/tmp/cf-ampliar-sensor1.log` y las tablas antes/después en `/tmp`. El paso privilegiado preparado es `sudo bash /tmp/cf-ampliar-sensor1.sh` en Sensor1. Quedó **pendiente de ejecución por sudo**; no se declara C12 aprobado hasta verificar el resultado.

El piloto final, V4-a y las 49 h permanecen sin iniciar.
