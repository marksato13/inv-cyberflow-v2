# B4: ampliación de disco de Sensor1 (28-nov-2026)

## Estado tras ampliar el disco virtual

A las 18:46 UTC Sensor1 volvió a estar encendido y `/dev/sda` pasó de 80 a **180 GiB** (193 273 528 320 bytes). `/dev/sda3` y el volumen lógico de la raíz siguen en 82 623 577 600 y 82 619 400 192 bytes, respectivamente; ext4 dispone de unos 15,7 GB libres. El laboratorio dio `parado: si`: V2 detenido, V1 permanente activo. No se borró ni trasladó ningún original.

`m4rk` pertenece al grupo sudo, pero `sudo -n` requiere contraseña para `growpart` y LVM; SSH como root no está disponible. El usuario ejecutó el paso privilegiado a las 21:09 UTC. Se conserva abajo el estado previo y el resultado.

## Procedimiento preparado

`operacion/ampliar_sensor1_180g.sh` está copiado en Sensor1 como `/tmp/cf-ampliar-sensor1.sh`, con SHA-256 idéntico `a5c357a5d4c10241ca7c42b0db4bf6dbc9f0a96f4b26a2e3fe79279c495f3f35`. `bash -n` y `--comprobar` terminaron rc 0. La primera versión del preflight falló porque `blockdev` no permite lectura sin privilegios; se corrigió para usar `lsblk`, sin tocar particiones. Se conservan ambos registros en `evidencias/bloque4/piloto-guardas-2026-11-28/`.

El script exige host, raíz ext4/LVM y que `/dev/sda3` sea la última partición; guarda la tabla de particiones y estado LVM antes del cambio, extiende `sda3`, PV, LV y ext4, y comprueba **≥69 000 000 000 bytes libres**. Escribe `/tmp/cf-ampliar-sensor1.log` y las tablas antes/después en `/tmp`. El paso privilegiado fue `sudo bash /tmp/cf-ampliar-sensor1.sh` en Sensor1.

## Resultado verificado

La ejecución terminó `aceptacion=ok` a las **21:09:29 UTC**. Descargué los tres originales de `/tmp` sin recodificarlos y comprobé sus hashes frente a Sensor1:

| Original | SHA-256 |
|---|---|
| `cf-ampliar-sensor1.log` | `841b7d4c6de97a721e8d2372c13d276e89b020a8b6f78d3f52aa14fc565924d3` |
| `cf-ampliar-sda.before.sfdisk` | `a1588249fe084ddf11376454b7d3fd9956691e9e3a9d51bb13bbc20840fa095a` |
| `cf-ampliar-sda.after.sfdisk` | `282ba90b85065d363f96bf160e996d6b66b6a60b18d33cb09e9bac368d4b9861` |

La advertencia inicial de GPT indicaba que la tabla secundaria aún estaba en el fin del disco antiguo. `growpart` la ajustó. La comparación de tablas muestra que `sda1` y `sda2` conservaron inicio, tamaño y UUID; `sda3` conservó inicio y UUID y pasó de **161 374 175** a **371 089 375 sectores**. `pvresize` y `lvextend` pasaron el LV de 76,95 a 176,95 GiB. `resize2fs` amplió ext4 en línea a 46 385 152 bloques de 4 KiB; el diario del kernel confirma el cambio y no muestra errores en esa ventana.

El postcheck independiente dio `/dev/sda` **193 273 528 320 B**, `/dev/sda3` **189 997 760 000 B**, LV **189 993 582 592 B** y `/` ext4 con **117 036 826 624 B libres** (35 % usado). Supera en **48 036 826 624 B** el mínimo preparatorio de 69 GB. El espacio de referencia medido fue 10 193 891 328 B en srv-dmz y 35 124 756 480 B en DC1. Las carpetas históricas siguen presentes; no se borró ni trasladó ningún original. La última comprobación dio `parado: si`, con V2 detenido y V1 permanente activo. Evidencias: `evidencias/bloque4/ampliacion-sensor1-2026-11-28/`.

El código desplegado en Sensor1 sigue en `c56d751`: el JSON del piloto tiene SHA-256 `21bf149d…03245`, el de 49 h `3fc7b033…016652c`, el paso de stats `dd8384c2…0814d3a` y la deduplicación `6ec71ab6…d04b2d`; `generar_programas.py --comprobar` terminó rc 0 (`codigo-postresize.txt`). `SHA256SUMS-originales` coteja los tres archivos originales descargados; la comparación de tablas y el diario del kernel se publican junto con el postcheck.

**Estado:** la capacidad local frente al **presupuesto provisional** de 50 GB de captura, 15 GB de trabajo de cierre y 4 GB de reserva está comprobada. C12 completo sigue pendiente: el piloto expresamente autorizado deberá medir GB/h por nivel y el cierre V4-a deberá medir el espacio temporal real, recalcular el presupuesto y verificar que sigue cabiendo antes de las 49 h. La ampliación no demuestra esas tasas ni ejecuta el cierre completo.

El piloto final, V4-a y las 49 h permanecen sin iniciar.
