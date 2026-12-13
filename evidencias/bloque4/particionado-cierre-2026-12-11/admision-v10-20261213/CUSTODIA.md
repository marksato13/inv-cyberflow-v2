# Conservación y recuperación · V10

## Retirada cerrada

[Registro de las cinco rutas](retiros.json) · [Comprobador de contenidos](comprobar_releases.py). Rutas relativas al directorio personal del operador en Sensor1. Cada fila incluye la URL exacta de recuperación, tamaño, bytes físicos, SHA-256 del paquete y del flujo descomprimido, modo, UID, GID, mtime en ns y huella ordenada de contenidos y metadatos internos.

| Ruta bajo `~/cyberflow-v2/` | Bytes | Archivos |
|---|---:|---:|
| bloque1/paquete-bloque1.tgz |105931220|23|
| paquetes-r4/bloque1-r4-V2-VD2-20261126T090705Z.tgz |26152145|491|
| paquetes-r4/bloque1-r4-V2-VD3-20261126T104230Z.tgz |26178152|492|
| paquetes-r4/bloque1-r4-V2-VD4-20261126T141333Z.tgz |26036329|484|
| paquetes-r4/bloque1-r4-V2-VD6-20261126T151456Z.tgz |26003534|480|
| Total |210301380|1970|

Se descargaron de las releases [bloque1-cierre](https://github.com/marksato13/inv-cyberflow-v2/releases/tag/bloque1-cierre-2026-11-26) y [bloque1-r4](https://github.com/marksato13/inv-cyberflow-v2/releases/tag/bloque1-r4-2026-11-26) con una copia limpia del repositorio. Se leyeron los gzip hasta el final y se verificaron todos los archivos regulares del tar. Los hashes del contenedor entero cubren también las demás entradas. La recuperación comprueba nombre, modo, tamaño, mtime, UID, GID y SHA-256 de cada archivo en orden. Para reponer el contenedor usar la URL registrada, cotejarlo en una ubicación nueva, restablecer propietario, grupo, permisos y fecha registrados y evitar sobrescribir destinos. Número de inodo y bloques describen el original local.

Se comprobó ausencia de captura y de referencias desde el código operativo, la separación de respaldos y la identidad de cada paquete. Se exigieron un enlace, ausencia de atributos extendidos, metadatos estables, hash coincidente, `flock` y concesión exclusiva de escritura del kernel hasta la retirada. Registro sincronizado en `~/cyberflow-v2/revisiones/RETIRO-RELEASES-V10-20261213.jsonl`. **210317312 B físicos retirados.** No se ha contabilizado el beneficio otra vez en el presupuesto. La lista automática adicional queda vacía. Conservar imágenes de ensayo, mezclas, particiones técnicas, restos, árboles de otros responsables, herramientas instaladas y respaldos de reversión que carecen de recuperación independiente o siguen siendo necesarios.

## Archivo privado

[Recibos por lote](custodia.json) · [Inventario público comprimido](inventario-privado.jsonl.gz). Cada línea es una lista JSON `[lote, ordinal desde 1, ID identificable o null, clase, bytes, sha256]`. Se omiten rutas privadas y contenido. La clase es una clasificación por nombre. Los registros auxiliares incluyen inventarios y eventos. Cada ordinal sigue la lista de entrada del archivo correspondiente.

En el volumen de datos del bastión se crearon cinco tar PAX dentro de un directorio 0700, ficheros 0600. La raíz del archivo es `/srv/cf-datos/custodia-privada-sensor1-v10-20261213`. Cada lote fue registrado fuera de captura y se releyó para cotejar nombres privados, unicidad, tamaños y SHA-256 por miembro con el inventario de origen. La huella del tar quedó en el recibo. Estas son copias locales restringidas. No se acredita una copia externa, cifrado en reposo o independencia física del almacenamiento del bastión.

| Lote | Procedencia y archivo | Entradas | Bytes de contenido |
|---|---|---:|---:|
| sensor1-capturas | 27 directorios históricos de capturas V2, `capturas-cerradas.tar` |8934|1851531712|
| sensor1-referencias | pruebas, revisiones y privados seleccionados, `referencias-sensor1.tar` |170|289500472|
| bastion-referencias | ejecuciones y revisiones, `referencias-bastion.tar` |64|4430075|
| dc1-referencias | referencias DNS y revisiones, `referencias-dc1.tar` |40|4206636|
| srvdmz-referencias | extremo, `referencias-srvdmz.tar` |11|286024872|

Son 9219 entradas, 2435693767 B de miembros y 2452224000 B de contenedores. El primer lote comprende 8854 PCAP, 27 EVE, 27 inventarios y 26 manifiestos. En `V2-PARADA-ARCHIVADOR-20261125T030053Z` falta el manifiesto entre los archivos seleccionados. Se conserva la ausencia. Los tar y las fuentes se mantienen privados. El cotejo de paquetes, tiempos, nombres internos, metadatos y existencia física de las copias requiere acceso a esos originales y recibos. El inventario público permite comprobar conteos, tamaños y huellas declaradas. No se copiaron como evidencia cerrada los servicios activos ni el anillo vivo.

## Conciliación

En el [registro de montajes](ultima.json), `previo` corresponde a la inspección anterior a las transferencias. Los datos del bastión pasaron de 65152778240 B a 62698971136 B al congelar el presupuesto. El descenso de 2453807104 B incluye las cinco copias, sus índices y otros cambios del volumen. La ocupación ya está descontada en el libre.

Sensor1 pasó de 111482671104 a 109012643840 B en esa ventana, aun con la retirada. Durante los traslados hubo 192 PCAP en el anillo con 2701305349 B lógicos en una lectura administrativa. A las 07:30 se registraron 189 y 21935503 B lógicos. El libre se recuperó hasta 111544160256 B. El movimiento del anillo es compatible con esos cambios. No se atribuye todo el delta a un único escritor. El [archivador](../../../../captura/archivar_v2.py) limita a 1 GiB la cola elegible desde el inicio menos una rotación, excluyendo lo ya procesado. Conservar además el GiB para copia transitoria. El volumen del anillo ya existente figura en el libre. Si la cola elegible supera su tope, conservar y parar. Evitar traslados y publicación mientras haya captura.
