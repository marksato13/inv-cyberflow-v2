# B4 · Presupuesto por fases y contención de V2

**13 de diciembre de 2026, 01:49:59 de Lima · BLOQUEADO para solicitar las 49 h.** Con el programa acotado y los controles descritos aquí, **mantener los 200 GiB de Sensor1**. La ampliación calculada en los seis montajes es cero. El sistema instalado aún carece de las garantías de esta revisión. Los 384 GiB de [v9](../capacidad-20261212/README.md) quedan como antecedente. Sus órdenes de ampliación, umbrales y contrato quedan retirados de la recomendación vigente.

[Decisión](../DECISION.md) · [Matriz](../../../../docs/MATRIZ-B1-B4-V4A-2026-11-30.md) · [Cálculo](presupuesto.json) · [Código de la política](../../../../operacion/fases_v2.py) · [Parada y lectores](ESCRITORES.md) · [Intervención pendiente](ADMISION.md) · [Reproducción](REPRODUCCION.md) · [SHA-256](SHA256SUMS)

## De 211,26 a 72,96 GB prospectivos en Sensor1

| Conciliación | Bytes |
|---|---:|
| Escenario de estrés v9 |211257400524|
| Retirar la escritura ficticia de 32 MiB/s durante 2480 s de espera |−83214991360|
| Retirar la expansión conjunta de todos los PCAP para este cierre incremental |−56087000000|
| Subtotal conservado |71955409164|
| Segunda salida de DNS presupuestada por fichero |+73498402|
| Cuatro horas adicionales de servicios independientes |+927244749|
| **Pico simultáneo provisionado v10** |**72956152315**|

Se sustituyen las dos hipótesis tras revisar [llamadas, colas, tiempos, pruebas y excepciones](ESCRITORES.md). Los 72,96 GB son un escenario de admisión. Las mediciones directas corresponden al libre, al coste de la imagen técnica y a cargas parciales o virtuales. El resto son provisiones de ingeniería, incluidas las proyecciones apoyadas en máximos de otros intervalos. Si se cambia a extracción masiva, se pierde la contención o se reutiliza un cierre distinto, este escenario deja de ser admisible. Conservar el material y recalcular antes de operar.

## Seis montajes

Mediciones de [inicio](campo.json) y [fin](campo-final.json) con `df -B1 -P`. Se usan bytes disponibles al usuario, después de históricos, respaldos, imágenes y parciales existentes. La diferencia entre tamaño, uso y disponible no se recupera como crédito. Cada fila se financia en su propio filesystem. En los invitados /home y /var/log se imputan a su raíz según el inventario anterior. El tmpfs de DC1 queda fuera. El plan final debe cotejar el dispositivo de cada ruta.

| Montaje | Libre F | Crecimiento pico B | Reserva R | F mínimo recalculado | Saldo F−B−R |
|---|---:|---:|---:|---:|---:|
| Sensor1 / |111504728064|72956152315|25623970612|98580122927|12924605137|
| Bastión /srv/cf-datos |65152778240|7465527492|15917200000|23382727492|41770050748|
| Bastión / |2481696768|1346394218|663673242|2010067460|471629308|
| srv-dmz / |26136846336|20548839812|5227369268|25686049765|360637256|
| DC1 / |35101978624|2469785240|7020395725|3469785240|25611797659|
| Clientes / |4583030784|2235136042|916606157|2793920053|1431288585|

R = máximo del piso heredado y techo de F/5. F mínimo = máximo de B + piso y techo de 5B/4. La reserva se fija con el libre previo a la cuota nueva, también después de cualquier ampliación futura. No decrece con el consumo. El mínimo resuelve de nuevo la regla. Puede diferir de B + la reserva de la foto cuando domina el 20 %. El verificador prueba la frontera entera y el byte inferior en cada fila.

En 1727 s, el libre de datos del bastión bajó 25493504 B, exactamente los bloques de los cuatro árboles técnicos nuevos, que se conservan. En Sensor1 el cambio fue −22908928 B y desde v9, −87085056 B. En las demás raíces las diferencias del intervalo fueron −77824 B en bastión, −81920 B en srv-dmz, −925696 B en DC1 y −16384 B en Clientes. Son cambios netos entre dos fotos. No identifican tasas brutas, ráfagas ni escritores. [Conciliación de históricos](../capacidad-20261212/README.md#2-conciliación-y-custodia). Ninguna liberación supuesta financia este cálculo.

## Qué coexiste

En cada columna se retiene lo ya presupuestado, incluso restos de un fallo. Las columnas son instantáneas conservadoras sucesivas, no sumandos. Parada ya incorpora toda la continuidad adicional de servicios hasta el final del cierre.

| Montaje | Captura | Parada | Traslado | Análisis | Compresión final |
|---|---:|---:|---:|---:|---:|
| Sensor1 |45258677681|46185922430|70733152315|72956152315|72956152315|
| Bastión datos |4152741824|4152741824|4299738628|4299738628|7465527492|
| Bastión raíz |1258741824|1346394218|1346394218|1346394218|1346394218|
| srv-dmz |20526926713|20548839812|20548839812|20548839812|20548839812|
| DC1 |2294480452|2469785240|2469785240|2469785240|2469785240|
| Clientes |2147483648|2235136042|2235136042|2235136042|2235136042|

* Sensor1 conserva 22837000000 B de PCAP gzip, 2197000000 B de crecimiento de EVE fuente y 2469000000 de archivo EVE. Se prevén 1 GiB de anillo y 1 GiB de copia intermedia coexistente. Se mantienen 571813550 B de CSV V1, 2 GiB de logs V1, 4 GiB de journal y 2 GiB de otros servicios. Estos últimos excluyen las partidas anteriores. El margen heredado de 2151474499 B equivale al 5 % de 43029489980 B. Los 7470 s de holgura inicial sobre 176400 s son 4,24 %. El margen absorbe ventana y bloques. No aumenta topes individuales.
* El extremo se envía por tubería a Sensor1, sin un PCAP en el bastión. DC1 conserva PCAP y JSONL, pasan por el volumen de datos y terminan en Sensor1. Son copias físicas distintas. En Sensor1 se añaden 20258491257 B de extremo, 2 × 73498402 DNS, 3068000000 de series y 1 GiB de otros registros. La partida de 2223000000 cubre resultados y generador recibido. El generador llega al final del traslado, antes del análisis. Se carga una sola vez en la columna de análisis.
* Una imagen de 4294967296 B lógicos, coste observado de 4294971392 B físicos en el [instrumento del bastión](../resolucion-20261212/resultados/filesystem-propuesto-4GiB.json), se provisiona en Sensor1 desde el principio. SQLite, journal de SQLite, ventanas, filas intermedias y particiones comparten ese espacio por turnos. No volver a sumar su contenido. La imagen antigua en bastión ya figura en F. Si el coste real supera el previsto hay que recalcular. Tras pagarla quedan 68661180923 B de crecimiento en Sensor1 antes de descontar lo ya escrito.
* Bastión datos conserva 3068000000 B de series, 11000000 de auditor, 1 GiB de otros y temporales, los dos ficheros DNS y hasta 3165788864 de gzip coexistente con las series. Respeta la opción de fallo con original y parcial retenidos. La raíz soporta 185000000 de otros y 1 GiB de servicios. Los originales del extremo y DNS quedan en sus servidores, más 256 MiB y 2 GiB de servicios respectivamente. Clientes conserva 1 GiB de generador y 1 GiB de servicios. Los fondos de servicios de estos equipos son asignaciones, no cuotas instaladas.

## Decisión por montaje

1. **Sensor1**. Conservar su disco de 200 GiB. El libre requerido de 98,58 GB es previo a la asignación de la imagen. Sin intervención en ESXi, partición, PV ni LV. Solo preparar la cuota dentro del libre existente bajo autorización específica.
2. **Bastión datos, DC1 y Clientes**. Mantener tamaños y ubicación. Coste adicional de ampliación cero. No trasladar al bastión copias de extremo, nuevas imágenes o históricos para facilitar el cierre.
3. **Bastión raíz y srv-dmz**. Mantener rutas de trabajo y temporales del bastión en /srv/cf-datos, prohibir el retorno automático a / y reservar en srv-dmz el único PCAP local de extremo. Verificar el libre antes de admitir. Con los márgenes actuales se evita ampliar. Si aumentara la ocupación, evaluar una capacidad nominal alternativa de 2 GiB por montaje. Con un supuesto del 90 % útil serían 1932735283 B adicionales por fila. Bastión raíz pasaría a reserva 882886411 B y saldo 2185151422 B. En srv-dmz serían 5613916324 y 1906825483 B. Son sensibilidades si el incremento se incorpora al mismo filesystem. La raíz del bastión en sda1 tiene otra partición detrás. Un volumen nuevo requeriría migración autorizada y un cálculo separado, sin sumar discos independientes. No se ha medido el coste de esa migración ni se propone hacerla.

## Dictamen

Se mantienen los cotejos de Uziel, la observación pasiva de cuatro fuentes con RC 0 y rotaciones A/B 6/5, la inspección EVE y el [despliegue anterior](../resolucion-20261212/despliegue-candidato.json) en su alcance original. Las insuficiencias históricas y C10 siguen intactos. Esta revisión añadió únicamente pruebas aisladas y lecturas administrativas. **V10 está en el repositorio, sin instalar**. Faltan la [admisión física y operativa](ADMISION.md), el cotejo del contrato instalado, la prueba de recibos y el control de servicios en los equipos de destino. Seguimiento de pérdidas, sincronía, continuidad y resultados científicos durante las 49 h siguen siendo cuestiones longitudinales. No hay autorización de inicio.
