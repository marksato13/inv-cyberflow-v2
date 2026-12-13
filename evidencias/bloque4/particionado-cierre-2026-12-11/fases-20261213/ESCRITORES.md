# Parada, drenaje y lectura incremental

[Presupuesto](presupuesto.json) · [Lanzador](../../../../operacion/lanzar_v2.sh) · [Vigía](../../../../operacion/vigia_v2.py) · [Cierre](../../../../operacion/cerrar_v2.sh)

## Qué escribe cuando se pierde el control

Una espera del controlador puede coincidir con el periodo de gracia de otro proceso o transcurrir cuando este ya terminó. En [v9](../capacidad-20261212/README.md#4-parada-y-drenaje), 244875264 B de ocupación máxima divididos por 9,331 s de un drenaje con huecos se usaron para escoger 32 MiB/s. Esa ocupación mezcla archivos y colas. No es un contador de bytes escritos. Multiplicarla por 2480 s de esperas sucesivas originó 83214991360 B sin acreditar. Se conserva el RC 1 y todo el [ensayo anterior](../resolucion-20261212/resultados/drenaje-tecnico/).

Para cada salida acotada se financia desde el comienzo su **total hasta la última escritura**, incluida la fracción en vuelo. Si W son los bytes ya cargados y L su techo, quedan como máximo L−W dentro del programa admitido. Se añade aparte la coexistencia de copias y colas que viven en otros ficheros. Durante la detección y retirada se descuenta de ese mismo saldo lo escrito. Si el techo es de supervisión sin cuota física, excederlo invalida el escenario y obliga a parar. No se afirma que el SO impida cualquier exceso entre muestras. Los escritores independientes tienen una asignación de continuidad propia.

Las tasas históricas se pueden cotejar en la [hora diagnóstica](../../correccion-auditoria-eventos-2026-12-08/calcular_presupuesto_49h.py), la [sensibilidad del piloto](../../piloto-integrado-2026-11-29/sensibilidad-presupuesto-revisada.json) y el [presupuesto v5](../../cierre-prolongado-2026-12-11/presupuesto-49h-v5.json). Se conserva el cálculo alto por minuto aunque el patrón previsto resulte menor. Un promedio por minuto no acota una ráfaga de un segundo.

| Escritor y evidencia de volumen | Detección, cola y coste simultáneo | Fin normal o contención ante fallo |
|---|---|---|
| Clientes, perfiles. 2315624 B en la hora de referencia | Archivos de transacciones, salidas y manifiestos del ID dentro de 1 GiB. Sin cota empírica de bytes de una acción pendiente. La guardia revisa consumo y cadencia | [Supervisor](../../../../operacion/v2ctl.py) recibe PARAR_V10 o pierde permiso a los 90 s, 120 s antes del primero. Son ramas alternativas. Consulta cada segundo, TERM a sus hijos, 15 s, KILL y hasta 5 s de verificación. Exigir códigos por hijo y manifiesto. Ningún reinicio |
| Sensor1, [archivador](../../../../captura/archivar_v2.py). 19077227 B/min brutos máximos. 471205414 B crudos y 191862808 gzip en el episodio | Anillo ajeno rotado cada 5 s. Hasta 1 GiB para originales, incluida rotación abierta, y 1 GiB para una copia en curso. Se comprueba la cola pendiente al recorrerla y se rechaza una copia mayor o cambiante. Gzip en el mismo proceso, hasta 22837000000 B agregados, incluyendo la salida parcial actual. Flujo por bloques, hash de vuelta, inventario y sincronización antes de retirar solo la copia intermedia validada | [Guardián local](../../../../operacion/contencion_v2.py) con tope inicial fijo. Antes de activar, vence como máximo en T_ARCH + 3600. Con pulso se aplica pérdida de 150 s, marca inválida, PARAR o tope, lo primero que ocurra. Bucle nominal de 0,25 s, TERM, gracia 30 s, KILL y espera 5 s. El recibo exige recolección del hijo. El anillo externo sigue su propia rotación |
| Sensor1, EVE. 360527 B/min de máximo histórico, 18338737 B copiados en el episodio | Fuente de Suricata independiente y sin rotar según política conservada. El archivador comprueba hasta 2469000000 B al escribir líneas. No asume captura válida al encontrar una línea corrupta. La copia se contabiliza aparte de la fuente | La copia acaba con el archivador. El origen continúa. Se mantiene control de tamaño, dispositivo, inodo, ancla, progreso y espacio. Cualquier hueco o sustitución incompatible conserva la insuficiencia |
| srv-dmz, extremo. Máximo previo 5504090 B/min | Captura propia sin otro archivo de cola en disco. Tope por PCAP 20258491257 B, incluida la última descarga de buffers. El monitor cada 20 s evalúa proceso, fichero, progreso y reserva | Unidad cf-v2-ext del ID. SIGINT, TimeoutStopSec de 15 s y grupo de control. Límite de vida de 180000 s desde su propio arranque. Exigir estado de salida y estadísticas, hash de origen y copia |
| DC1, DNS. Máximo conjunto 19969 B/min en el piloto | PCAP y JSONL, cada uno admite hasta 73498402 B. El máximo observado era conjunto. Se financian ambos techos porque el límite se aplica por archivo. Sin una segunda cola de disco | Unidad cf-v2-dns del ID, TERM y misma política temporal. RC, PID, PCAP con datos y registro exigidos. La existencia del archivo no demuestra emparejamiento |
| Bastión, registros y vigilancia. 21479575, 4550467 y 4514532 B/h de series VIP, Sensor1 y DC1 en la referencia | Registros en volumen de datos. El vigía revisa el contrato antes de renovar, nominalmente cada 10 s. Hueco presupuestario máximo 60 s y referencia reciente hasta 90 s. Son umbrales de rechazo | El fin de sondeo y vigilancia se verifica por descriptor del proceso que corresponde al guion, destino y fichero de PID del ID. Las esperas de SSH no conceden producción adicional. El auditor pasivo conserva su presupuesto separado |
| Sensor1 y bastión, transferencia y análisis | Referencias ya cerradas, copias por tubería, resultados, cuota y temporales de una operación por turno. La [compresión final](../../../../operacion/comprimir_cierre.py) puede dejar original y gzip juntos | Sin permiso de generación. Si falla un paso de v10 se conservan parciales, se registra el fallo y se interrumpe el análisis. Un canal perdido no demuestra el fin de un proceso remoto. Verificar exclusión y recibos antes de cualquier actuación |

Las referencias conservan 2940 min, los 270 s de márgenes y la provisión previa del 25 % de la sensibilidad, descontando la reserva local de 1 GB que ya se cobra en R. [LimitFSIZE](https://man7.org/linux/man-pages/man2/getrlimit.2.html) es por fichero. [RuntimeMaxSec](https://man7.org/linux/man-pages/man5/systemd.service.5.html) y [KillMode](https://man7.org/linux/man-pages/man5/systemd.kill.5.html) son mecanismos locales. Sus relojes no acreditan que la E/S haya terminado. La duración de preparación se descuenta de la vida disponible de cada referencia. Su vencimiento anticipado invalida la cobertura. No se prolonga.

Ante presión, el vigía retira permiso e intenta confirmar el fin de Clientes antes de solicitar PARAR. El guardián independiente puede cortar por pérdida de canal aun sin esa confirmación. El resultado queda incompleto. Las esperas de confirmación, seguimiento y espera de manifiestos no amplían ningún tope. V2 usa exclusivamente hijos propios o unidades del ID. Los hijos directos del guardián y del supervisor de perfiles en Linux reciben señal de muerte si desaparece su padre. Si se pierde también el guardián puede faltar el manifiesto de emergencia. La ausencia de recibo conserva el bloqueo. Un proceso atascado en E/S no interrumpible sigue sin tener tiempo de fin acreditado.

El [control de cierre](../../../../operacion/guardia_cierre.py) requiere dos recibos con MainPID previo positivo, el mismo ExecMainPID al final, salida normal, estado inactivo, MainPID final cero y resultado satisfactorio. Si systemd descarga una unidad transitoria antes de guardar el estado, se rechaza la evidencia. Ante ausencia de confirmación se retiene el candado de transferencia. El [dictamen](../../../../operacion/estado_global.py) trata exceso, recibo ausente, política incoherente o incidente como `no_aprobada`. Las rutas históricas mantienen sus modos.

## Servicios que continúan

Se reservan cuatro horas adicionales para estos servicios. Es una hipótesis de planificación separada de los plazos del controlador. Dos cotejos secuenciales admiten 1800 s cada uno. Los tiempos técnicos fueron 1208,909 y 1150,770 s. Se provisionan otras tres horas para recepción, extracción, verificación, conciliación, compresión y comprobación final. No se ha establecido una duración máxima de todo el cierre. Si la proyección deja de caber, mantener datos y detener el avance antes de cargar el siguiente paso. Recalcular si se necesita más tiempo.

Se carga por escritor el techo entero de su provisión de 49 h multiplicada por 4/49. En Sensor1 se obtienen 179346939 B de EVE fuente, 46678658 de CSV, 175304788 de logs V1, 350609576 de journal y 175304788 de otros. Suman 927244749 B. EVE y CSV en reposo habían dado 8035332 y 3470570 B/h aproximadamente. Para los otros servicios no hay tasas brutas individuales fiables. No se descuenta espacio que quizá liberen por rotación.

| Montaje | Prolongación lineal a 4 h del neto observado, sin los ensayos nuevos | Provisión de 4 h | Saldo si se duplicara a 8 h |
|---|---:|---:|---:|
| Sensor1 |191018277|927244749|11997360388|
| Bastión raíz |648909|87652394|383976914|
| srv-dmz |683062|21913099|338724157|
| DC1 |7718601|175304788|25436492871|
| Clientes |136613|87652394|1343636191|
| Bastión datos |0|0|41770050748|

La fila de datos conserva hasta el final los fondos de registros, temporales y compresión. Si otro servicio escribiera allí, se necesita otra provisión. El contraste de dos fotos apoya el orden de magnitud. Para acreditar la ejecución se requieren las [comprobaciones restantes](ADMISION.md).

## Por qué se sustituye la descompresión de 56,087 GB

El [cálculo original](../../correccion-auditoria-eventos-2026-12-08/calcular_presupuesto_49h.py) proyectó 19077227 × 60 × 49 = 56087047380 B brutos. La contingencia redondeada de 56087000000 B equivaldría a guardar **todas** las rotaciones descomprimidas a la vez. El camino activo siguiente no ejecuta gunzip masivo ni crea una copia cruda para volver a leerla.

| Paso del cierre | Función revisada y estado que sí conserva |
|---|---|
| Cobertura | [paquetes](../../../../captura/cobertura_v2.py) consume cabecera y tramas. Se escriben los informes de cobertura |
| Extracción | [iter_tramas y procesar](../../../../extraccion/extraer_v2.py) leen rotaciones y conservan estado retrospectivo, SQLite, filas temporales y ventanas de EVE |
| Verificación | [indexar_pcap y referencia](../../../../extraccion/verificar_v2.py) indexan tiempos y releen los fragmentos que necesita cada prefijo. Se reutiliza iter_tramas |
| Copias | [tramas](../../../../captura/copias_espejo.py) alimenta el cotejo con [particiones](../../../../captura/particiones_espejo.py) |
| DNS | [pcap](../../../../captura/contraste_dns.py) lee tramas y conserva el estado DNS |
| Extremo | [cargar](../../../../captura/comparar_extremo.py) usa [tramas](../../../../captura/lector_pcap.py) y [particiones](../../../../captura/particiones_extremo.py) |

Conciliación usa registros. Metadatos usa inventario, fronteras y huecos. Revisión de criterios toma salidas. Los hashes se leen en flujo. La verificación gzip del archivador descomprime para calcular el hash sobre bloques, sin crear otro fichero. El PCAP independiente del extremo y el de DC1 sí están materializados y ya se cobran en sus montajes.

[Medición Linux](lectores-linux.json) sobre cuatro rotaciones generadas por [lectores.py](lectores.py), 41746528 B brutos y 20475111 gzip. Cinco recorridos consumieron 32768 tramas cada uno y el índice registró cuatro archivos. En cada recorrido se midieron cero llamadas de escritura, cero wchar y cero write_bytes en /proc/self/io. El gancho de apertura rechazaba escrituras y el lector rechazaba lecturas gzip sin límite. La máxima petición de esta entrada fue 1258 B. Es evidencia del camino incremental, sin afirmar ese tamaño como máximo de otras tramas.

La extracción y una verificación de prefijo produjeron 33 filas en 9,745 s, RSS del proceso 57544 KiB. SQLite tuvo 11321344 B por páginas, journal observado 32768 B y filas temporales 40960 B. La ventana EVE técnica estaba vacía. Se midió el recorrido de referencia y luego se [contrastó el cambio de ubicación](integracion-linux.json) sin cambiar el CSV. Estos son auxiliares de análisis. Un cierre alternativo que expanda PCAP a disco u opere en paralelo exige otro presupuesto.
