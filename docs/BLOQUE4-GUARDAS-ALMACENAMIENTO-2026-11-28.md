# Preparación B2/B4: anclas, relojes y capacidad (28-nov-2026)

> Estado posterior: `BLOQUE4-AMPLIACION-SENSOR1-2026-11-28.md` documenta la ampliación completada de partición, LVM y ext4, con 117,04 GB libres. La sección de almacenamiento de abajo conserva el estado previo. C12 final y V4-a siguen pendientes del piloto autorizado.

No se ejecutó el piloto final, el cierre V4-a ni las 49 h. Se conservan el despliegue `268083b`, la prueba técnica concurrente V4-b, T1/T2 y las entradas originales.

## Piloto y extracción E1

El piloto de 1 800 s (`fa2e789e6e7ee0cf03bb9f32439cd80997f66bfc395a8f9bb5ab80fc4e5a9312`) tenía dos bloques de 180 s y doce de 120 s. `extraer_v2.marcar()` aplica 230 s desde el arranque o la frontera previa. La auditoría anterior al tráfico, con la asignación de bloque/nivel de `metadatos_v2.py`, encontró **0 anclas utilizables** en las 114 combinaciones bloque × perfil × nivel. Terminar la simulación del generador no demostraba interacción con el extractor. El JSON anterior se conserva byte a byte en `evidencias/bloque4/piloto-guardas-2026-11-28/piloto-30min-historico.json`.

`piloto-integrado.json` dura 10 080 s: J1–J7 de 1 440 s, dos bloques de 720 s en cada jornada. En J4, J6 y J7 los pulsos abreviados se ubican a 360–540 s de **cada** bloque; dejan una franja previa y otra posterior tras la guarda. La prueba usa `extraer_v2.marcar()` con sus 230 s, anclas cada 10 s, fronteras reales y la asignación por centro de ventana; recorre las fases 0–9 s del reloj. Resultado: **114/114 combinaciones con al menos 17 anclas**; P6 tiene al menos cinco anclas ON por nivel. `tests/test_piloto_extraccion.py` confirma que el piloto anterior falla en esta propiedad y el nuevo la cumple, sin rebajar la guarda. El SHA-256 nuevo es `21bf149d784908a54b8d7538d912722658968710090fb4af79ae8f04bba03245`. `captura-49h.json` sigue en 176 400 s y SHA-256 `3fc7b0331f9b0d89ce0ad2c00e305ad944739a262715d5600cda5c186016652c`.

El preflight del piloto integrado se invocará con `GB=6`: exige 6 GB para captura y cierre más los 4 GB de reserva de parada. La extrapolación corta T8 para 2,8 h es 2,18 GB de PCAP, 2,73 GB con 25 % de margen; los 6 GB dejan espacio de trabajo, pero son una cota preparatoria que se verificará en V4-a. El piloto no se inició.

| Patrón | Evidencia dirigida ya disponible | Comprobación prevista en piloto integrado | Sigue pendiente |
|---|---|---|---|
| P1–P6: DNS, HTTP/HTTPS, respuestas, pausas y semillas | T1/T2, auditoría Excel y `test_generador_v3.py` | Seis perfiles en las siete jornadas con registro y conciliación | Tasas, cuerpos y continuidad observados durante el piloto y 49 h |
| Base J1/J5 y aumentos J2 P1/P2, J3 P3/P4 | T1/T2, calendario exacto y ventanas de 10 s | Anclas extraídas en ambos bloques de cada jornada, calidad y metadatos | Duraciones de siete horas y ajuste estadístico en datos definitivos |
| Ráfagas J4 P1/P2/P4 | T2 prueba transiciones; generador valida nivel | Pulso después de la guarda en ambos bloques, referencia antes/después | Siete ráfagas de cinco minutos de J4 definitiva |
| Reducido y periodos base J6; reducido y ráfagas base J7 | T2 y validación de ON/OFF P6 | Ambos niveles y ON de P6 en los dos bloques de cada jornada | Frecuencias/deriva y calendario largo definitivos |
| Fronteras, E1, extracción, referencias y cierre | Prueba estática de 114 combinaciones y V4-b sintética concurrente | Cadena real `lanzar_v2.sh` → `cerrar_v2.sh`, C7/C9–C13 y V4-a | V4-a **pendiente** de autorización expresa del piloto |

Los comandos de reproducción sin tráfico son `python programas/generar_programas.py --comprobar`, `python programas/auditar_anclas.py programas/piloto-integrado.json` y `python -m pytest -q tests/test_piloto_extraccion.py tests/test_generador_v3.py`. El registro de esa pasada es `pruebas-dirigidas.txt`: 14/14. Las dos auditorías JSON detallan cada combinación.

## Cierre técnico V4-b: cuatro intentos conservados

La salida `evidencias/bloque4/preparacion-2026-11-28/medicion/medicion.json` corresponde a una **EVE sintética técnica**, separada de investigación. El caso completo aprobó al primer intento (16,876 s, rc 0, hash `2ee45968…e94`). El caso de falta deliberada de muestra posterior terminó rc 3 y **no se convirtió en éxito**. Sus cuatro lecturas del mismo intervalo completo de 49 h fueron:

| Intento | Lectura | Escritura | Evaluación | Estado |
|---:|---:|---:|---:|---|
| 1 | 16,759 s | 1,442 s | 0,173 s | `insuficiente`, sin muestra posterior |
| 2 | 15,523 s | 1,420 s | 0,157 s | `insuficiente`, sin muestra posterior |
| 3 | 15,396 s | 1,392 s | 0,157 s | `insuficiente`, sin muestra posterior |
| 4 | 15,415 s | 1,410 s | 0,157 s | `insuficiente`, sin muestra posterior |

Hubo tres esperas de 6 s; total 88,060 s, RSS máximo 39 460 KiB, sin retroceso por marcas desordenadas, salida con hash conservado. Los descartes de tcpdump y Suricata fueron cero antes, durante y después, sin reinicios. El fallo anterior r8 de RSS 1 686 068 KiB sigue en `evidencias/bloque1/rendimiento-b1-b3/medicion-r8-fallida.json`. Ninguno de estos casos ejecutó `cerrar_v2.sh` completo; V4-a sigue abierto.

## Reloj de DC1

E3 histórico midió DC1 aproximadamente 6,5–7 ms detrás de Sensor1 mediante PCAP de DNS; la lectura de su propio `chronyc` no medía esa relación. Se probó primero NTP de cuatro marcas de Sensor1 a DC1 (`desfase-ntp-dc1.json`): 12/12 sin respuesta, pese a que DC1 escucha en UDP/123. La sonda UDP efímera en puerto 54321 tampoco recibió respuestas (`reloj-directo-dc1-sensor.json`, 0/50), por lo que no se usó para concluir.

La medida válida abrió **dos SSH persistentes** desde el bastión, uno a Sensor1 y otro a DC1, y alternó 60 intercambios de cuatro marcas por equipo, sin ajustar ninguno de los relojes. Se repitió con otras 60 parejas. La mediana DC1 − Sensor1 fue **−3,866 ms** y **−3,965 ms**; en las diez parejas de menor latencia de la primera serie, los desfases fueron −3,79 a −4,02 ms, con semiancho máximo de ida y vuelta 0,78 ms. La mediana medida cumple el criterio C10 de magnitud ≤5 ms **en estas dos comprobaciones preparatorias**. La observación histórica E3 no se elimina: ocurrió en otro momento. NTP aparecía sincronizado en ambos equipos, pero DC1 usaba `a.ntp.br` y Sensor1 `10.10.60.1`; las sondas al servidor común tuvieron respuestas parciales por límite de frecuencia y no sustituyen la medida cruzada. Datos completos y scripts están en `evidencias/bloque4/piloto-guardas-2026-11-28/` y `tests/medir_reloj_ssh.py`. Queda comprobar C10 al comienzo y al fin del piloto y durante las 49 h; la deriva prolongada no está demostrada.

## Almacenamiento: solución local definida, instalación bloqueada

Inventario de Sensor1 a las 17:45 UTC: un único `/dev/sda` de 80 GiB, `/dev/sda3` y LVM ocupan el disco; `/` ext4 tiene **15 704 043 520 bytes libres**. No hay partición, volumen o disco secundario local libre. Las carpetas anteriores `cf-e4` (18,95 GB), `cf-vivo` (7,11 GB), `cyberflow` (6,74 GB) y `cyberflow-v2` (6,98 GB) se mantienen; no se borró ni trasladó ningún original. La estación tiene C: 70,38 GB y D: USB 61,03 GB libres, pero son destinos remotos y no sustituyen capacidad local durante la captura. Bastión 2,57 GB y srv-dmz 10,2 GB tampoco son destino de PCAP de Sensor1. Salidas: `inventario-local-sensor1.txt` e `inventario-estacion.json`.

El presupuesto **provisional** para 49 h es 38,22 GB de PCAP a tasa T8, +25 % de margen, 0,60 GB de EVE y 1,62 GB de referencia srv-dmz: redondeado a **50 GB**. Para Sensor1 se reserva además **15 GB de trabajo del cierre** (extracción, análisis y escrituras; cota operativa propuesta, todavía no medida en cierre completo) y **4 GB de reserva de parada**, total **69 GB libres al inicio**. Faltan al menos **53,30 GB** frente al libre medido. La solución local concreta es ampliar el VMDK de Sensor1 en **100 GB adicionales como mínimo** y extender `/dev/sda3`, el volumen LVM y ext4; la aceptación exige `df -B1 /` con **≥69 000 000 000 bytes disponibles**, espacio de cierre vigilado en V4-a, originales intactos y los hashes previos conservados. Una ampliación de 100 GB decimales dejaría aproximadamente 115,7 GB libres, 46,7 GB sobre la cota provisional. No se eligió transferencia concurrente, por lo que no se hizo una prueba de transferencia que pudiera confundirse con capacidad local instalada.

**Bloqueante real:** el preflight ESXi (`esxi-preflight.json`) no tiene `govc` ni configuración de conexión; Sensor1 responde `sudo: a password is required` para LVM (`inventario-local-sensor1.txt`). No hay acceso operativo para ampliar el disco y el sistema de archivos. La solución está dimensionada, pero **no instalada ni verificada**; C12 y la aptitud para 49 h permanecen pendientes. El piloto autorizado deberá medir la tasa por nivel y el espacio temporal real, actualizar la cota y comprobar la ampliación antes de la captura definitiva. No se debe iniciar la captura definitiva con los 15,70 GB actuales.

## Despliegue del programa corregido

Se desplegó el commit `a8179e0f4eede1775ef615423c0d64c750ad4e12` en bastión, Sensor1 y Clientes con archivo SHA-256 `2ce268c98d79d6cdf484e634d785bc847a5b0f019410d09efd0275e9f0520c57`. La primera orden dejó el paquete en `/home/gadmin` cuando el instalador lo buscaba en `/tmp`; falló en el bastión antes de tocar Sensor1 o Clientes. Se conserva `despliegue-a8179e0.txt`. El código previo quedó respaldado como `codigo-268083b`. Se copió el **mismo** archivo a `/tmp` y el reintento terminó rc 0 (`despliegue-a8179e0-reintento.txt`). El verificador inicial tenía un error de comillas para el bastión; sus resultados de Sensor1 y Clientes eran válidos, y se repitió esa parte en `verificacion-bastion-a8179e0.txt`.

Los tres equipos declararon `a8179e0`, conservaron `codigo-268083b` y ya no usan el JSON de 30 min. `piloto-integrado.json` dio SHA-256 `21bf149d…03245`, `captura-49h.json` `3fc7b033…016652c`, `generar_programas.py` `5e16a6df…739ef04b` y `lanzar_v2.sh` `805496af…62efc65e` en los tres. `python3 programas/generar_programas.py --comprobar` terminó rc 0 en cada equipo. El registrador de DC1 conservó hash `f4d17e4d…4c116`. `parado-antes-despliegue.jsonl` y `parado-despues-despliegue.jsonl` terminaron `parado: si`, con V1 permanente activo y sin procesos V2.

**Revisión posterior instalada.** El commit `1af31dd3c78b59f7a2a1ccc1a83eb22a6a4bd31a` hace que la auditoría use el modo continuo predeterminado del extractor y valida el archivo antes de mover el código en el instalador. Su archivo tuvo SHA-256 `52b767e43bf184d271fab5b30af9353b7c5914260bf11f9d78b4aaa3cfa2777f`. La primera invocación por tubería ejecutó la instalación en los tres equipos pero devolvió rc 127 por un `\r` final de PowerShell; se conserva `despliegue-1af31dd.txt`. La repetición desde el script ya instalado terminó **rc 0**, sin cambiar la versión (`despliegue-1af31dd-verificado.txt`). En bastión, Sensor1 y Clientes: VERSION `1af31dd`, respaldo `codigo-a8179e0` presente, programas `--comprobar` rc 0 y hashes idénticos: piloto `21bf149d…03245`, captura `3fc7b033…016652c`, auditor `0db09dce…5a51467`, instalador `8e485693…7fa556`. Sensor1 rehizo la auditoría con el código desplegado y su JSON coincide exactamente con el publicado localmente: 10 080 s, mínimo 17 anclas, P6 ON mínimo cinco. `parado-final-1af31dd.jsonl` terminó rc 0 y `parado: si`.

**Versión operativa al cierre de esta preparación:** `c56d75199980234450a880ea1de04b472029840f`. Actualiza la exigencia del preflight del piloto a 6 GB más 4 GB de reserva. Archivo desplegado SHA-256 `3a57702098a0660afeeaf4859fe0a404278b7ff397bd95d4fc3bea72eaead3f5`; bastión, Sensor1 y Clientes terminaron rc 0, conservaron `codigo-1af31dd`, validaron los programas y dieron hashes iguales: piloto `21bf149d…03245`, captura `3fc7b033…016652c` y lanzador `3ace7cac…20d4a5d`. `parado-final-c56d751.jsonl` terminó rc 0 y `parado: si`. Registros: `despliegue-c56d751.txt` y `verificacion-*-c56d751.txt`.
