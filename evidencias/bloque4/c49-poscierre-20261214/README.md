# Revisión posterior de V2-C49-20261214T031952Z

**14 de diciembre de 2026, Lima. Dictamen inalterado `no_aprobada`, RC 4 por `fin_no_acreditado`.** El [informe histórico](https://github.com/marksato13/inv-cyberflow-v2/blob/a75f082cf04e16fba82f1e4e51f1a633197dca4e/evidencias/bloque4/c49-20261214T031952Z/README.md) conserva lo observado al cierre, incluidas las cuatro copias locales, el candado y la interrupción de la guardia. Esta revisión registra una sola transferencia autorizada después de la parada y pruebas técnicas separadas. No hubo repetición de la captura, cierre de campo, entrenamiento ni ataques. La instalación del laboratorio no cambió.

[Recibo de custodia](custodia.json) · [Tiempo](tiempo.json) · [Contadores y proyección PCAP](sensor.json.gz) · [Estadísticas con extremos](estadisticas.json.gz) · [Linux](linux.json) · [Reproducción](reproducir.py) · [Resultado esperado](esperado.json) · [SHA-256](SHA256SUMS) · [Matriz](../../../docs/MATRIZ-B1-B4-V4A-2026-11-30.md)

## 1. Custodia privada de srv-dmz resuelta

Se verificaron los hashes de los dos programas instalados y nueve documentos del cierre, incluidas las dos unidades. Se contrastaron el ID del candado, su propietario y su contenido. Diez controles pasaron y el único fallo correspondió al candado existente. Se verificaron identidad de montaje, permisos, espacio y ausencia del destino. Todas las horas siguientes son de Lima.

| Hora | Acción acreditada |
|---|---|
| 08:43:41,167 | Se retiró únicamente el candado de este ID con `transferir.py candado quitar` |
| 08:43:41,927 | Inicio registrado de `externa-1797255821927` |
| 08:43:49,474 | Fin registrado RC 0 tras escritura exclusiva, sincronización y relectura |
| 08:43:54,820 | Parada comprobada, 11/11, RC 0, V1 activo y Clientes encendida |
| 08:45:39,531 | Segunda comprobación del paquete sin repetir la transferencia |

El PCAP original de **407 706 267 bytes** sigue en srv-dmz. SHA-256 `6e5f5e6b305068140209a95c1d0c7e9189aaeaa99ef83f0bfab0ebccffd8f16a`. En el volumen de datos del bastión se conservó `referencia-srvdmz.tar`, PAX de un miembro y 407 715 840 bytes, en el directorio privado del ID. SHA-256 del paquete `352f7b4ace922edfce7fa2a66cd08cf403487fb4b52966a099e7098217177d97`. Se cotejaron contenido, nombre, tamaño, UID, GID, modo y mtime en ns. Directorio 0700 y archivo 0600. El origen se releyó después de la copia. Quedaron 62 259 957 760 bytes libres con piso de 23 367 772 996. Los otros cuatro paquetes siguen en los equipos de origen. Este recibo no acredita redundancia externa de todo el laboratorio.

El verificador público contrasta el recibo con el inventario previo y la secuencia de controles. Para volver a verificar los bytes se requiere acceso privado. En el directorio privado del bastión se pueden usar `sha256sum referencia-srvdmz.tar`, `tar --full-time --numeric-owner -tvf referencia-srvdmz.tar` y `tar -xOf referencia-srvdmz.tar -- V2-C49-20261214T031952Z.pcap | sha256sum`. En el directorio del original se usa `sha256sum V2-C49-20261214T031952Z.pcap`. Ninguna de estas verificaciones requiere retirar otro candado.

## 2. Medición de Clientes

La [versión instalada](../../../operacion/presupuesto_vivo.py) calculaba la edad en el bastión inmediatamente después de la última consulta, a Clientes. El registro 1 971 solo contiene `clientes:medicion_vencida`. La medición anterior fue favorable. El límite admitido sigue siendo una edad finita en [0, 60] s, además de continuidad, crecimiento y reserva.

* El [vigía](../../../operacion/vigia_v2.py) esperaba el retorno de la orden de renovación antes de registrarla. La marca del archivo de permiso en Clientes fue 06:15:10,089897 y el registro del retorno en el bastión fue 06:15:10,084825. La diferencia de **5,072 ms** en sentido inverso al orden de la operación respalda una discrepancia entre relojes o fechados. Esta operación fue anterior al veto.
* La siguiente sesión próxima en el journal de Clientes se abrió a las 06:15:22,456229 y cerró a las 06:15:22,641206. El bastión registró el veto a las 06:15:22,632117. La proyección conserva tiempos Unix y monotónicos de las sesiones en µs. El journal no identifica la orden de cada sesión. Las consultas de sincronización en los dos equipos no devolvieron avisos en la ventana examinada. El estado sincronizado obtenido después no determina el desfase de ese ciclo.
* De la última modificación del permiso hasta el registro del veto transcurren 12,542220 s según ambas marcas. Si el reloj de Clientes no retrocedió desde la renovación y el del bastión no retrocedió entre evaluación y registro, una edad mayor de 60 s resulta incompatible con esa secuencia. **La hipótesis mejor respaldada es una edad negativa**. Faltan el epoch remoto y el instante de evaluación para demostrarla. No se corrige retrospectivamente ningún valor.
* Con medición previa válida, NaN o infinito provocarían también `seguimiento_perdido`. El verificador ejecuta la función histórica con casos sintéticos separados de la investigación. La edad negativa y una edad mayor de 60 s con un previo suficientemente antiguo pueden producir por separado el único motivo registrado. Los 13,995748 s entre registros no son una medición de edad.

El [candidato de presupuesto](https://github.com/marksato13/inv-cyberflow-v2/blob/cbd679725c85a368f4e28f5b5ba6522657d9eadd/operacion/presupuesto_vivo.py) consulta primero los cuatro remotos y termina con los dos montajes del bastión. Conserva el orden relativo de cada grupo, el contrato y las comprobaciones. Registra inicio y fin locales, monotónico, epoch de origen, evaluación común, edad con signo, estado y errores parciales. No suma tolerancia, espera deliberada ni reintentos. Un dato adelantado sigue vetando. El orden cambia prospectivamente y requiere validación en el entorno instalado antes de adoptarse.

## 3. Atención del aborto sin la terminal

El lanzador histórico dejó el vigía en sesión independiente y terminó después de arrancarlo. El auxiliar de guardia quedó esperando al auditor. Cuando se cortó el seguimiento no hubo un consumidor local de la confirmación de drenaje. El generador terminó a las 06:15:24,647. La última referencia se liberó 6 523,739 s después.

En el [candidato](https://github.com/marksato13/inv-cyberflow-v2/commit/cbd679725c85a368f4e28f5b5ba6522657d9eadd) el vigía de C49 entrega la parada al [módulo de atención](https://github.com/marksato13/inv-cyberflow-v2/blob/cbd679725c85a368f4e28f5b5ba6522657d9eadd/operacion/atencion_aborto.py) desde su propia sesión. Comprueba ID, candado, contrato, lanzamiento, veto, fin de generación, archivo incompleto y recibo de contención. Si todo coincide, invoca una sola vez `cerrar_v2.sh ID --solo-aborto`. El cierre comparte una reclamación exclusiva con el operador y conserva el rechazo y el candado. El código de retorno 4 con recibos de ambas referencias es el resultado esperado en este caso. Se impiden transferencias y análisis por esa vía.

La solución probada cubre el aborto de presupuesto confirmado con el vigía vivo. Una caída del bastión, un vigía muerto, falta de confirmación, recibos incompletos u otro tipo de parada requieren intervención. El registro de intervención no acredita que alguien lo haya leído. La guardia debe seguir comprobando desde otra consola el canal de aviso, la salida del auditor y los recibos de ambas referencias. Si falta alguno, debe conservar el candado y constatar el estado del ID antes de intervenir. No reintentar un cierre ya reclamado. El candidato no sustituye a la persona de guardia ni da por resuelto el relevo humano.

## 4. Contador de interfaz en Sensor1

Se leyeron en Sensor1 los 5 674 PCAP comprimidos ya inventariados, se cotejaron sus hashes y se contaron 14 906 136 tramas Ethernet sin recortar los originales. Los intervalos se definen por las marcas almacenadas, sin inferir una simultaneidad que el lector de sysfs no registró. La [documentación del kernel](https://docs.kernel.org/networking/statistics.html) distingue las estadísticas de recepción, descarte y errores de recepción perdidos. El [antecedente dirigido de B1](../../../docs/BLOQUE1-CIERRE.md) identificó en este sensor una correspondencia entre SNAP etiquetado y descartes del núcleo. No se repitió esa prueba.

| Intervalo | PVST+ | CDP | Otras | Total |
|---|---:|---:|---:|---:|
| Antes de la primera lectura NIC | 476 | 2 | 15 169 | 15 647 |
| Desde la marca inicial NIC hasta la final, extremo derecho excluido | 398 524 | 1 053 | 14 490 912 | 14 890 489 |
| Tras el contador final | 0 | 0 | 0 | 0 |

El PCAP empezó 33,563416 s antes de la marca inicial de contadores y terminó **6,113333 s antes** de la marca final. El anillo ya no conservaba los segundos siguientes. Hubo 399 661 incrementos en `rx_dropped` y 399 577 tramas SNAP etiquetadas observadas en la parte común. La diferencia aritmética es 84. Para `rx_packets` el delta de 14 893 815 supera el total contado en la parte común en 3 326. **Ninguna resta mide paquetes experimentales perdidos.** No se imputaron tramas a la cola ausente. La variación de `rx_missed_errors`, `rx_errors` y descartes softnet fue cero. Se conservaron las estadísticas de tcpdump disponibles en los extremos, sin inferir continuidad a partir de una instantánea.

El recorte del archivador contiene 3 559 eventos stats sin los dos extremos exigidos para el intervalo PCAP completo. Se recuperó de la fuente dedicada la ventana original con 30 s de margen por lado, tras cotejar dispositivo, inodo y ancla. Los 3 559 eventos coinciden con sus homólogos en los 3 570 de la ventana. El [evaluador de Suricata](../../../operacion/suricata_stats.py) empleó 3 566 eventos para acotar el primer y último paquete. Muestras exteriores a 7,782 s y 6,164 s, hueco máximo 8,004 s y **Δ kernel_drops = 0**. Se mantienen separados el resultado insuficiente del recorte y el contraste posterior. El contador de Suricata no acredita C7, ausencia total de pérdidas ni la causa de cada descarte de la interfaz.

El [archivador candidato](https://github.com/marksato13/inv-cyberflow-v2/blob/cbd679725c85a368f4e28f5b5ba6522657d9eadd/captura/archivar_v2.py) conserva una serie adicional durante V10 con extremos de lectura reales y monotónicos, cinco contadores y valores ausentes explícitos. La agenda intenta tomar una muestra cada 5 s al pasar por el bucle y una al cerrar. No garantiza cadencia exacta ni inventa muestras de los bordes. Para el próximo análisis se podrán contrastar intervalos que queden enteros dentro del PCAP, declarando por separado los extremos sin cobertura.

## Reproducción y límites

Desde la raíz de esta entrega, con Python 3.11 o posterior, ejecutar en Linux los pasos siguientes. Las rutas de los dos clones deben estar separadas.

```bash
set -eu
D=evidencias/bloque4/c49-poscierre-20261214
sha256sum -c "$D/SHA256SUMS"
python3 -B "$D/reproducir.py"
git clone --single-branch --branch codex/c49-vigilancia-poscierre-20261214 https://github.com/marksato13/inv-cyberflow-v2.git ../c49-candidato
git -C ../c49-candidato checkout --detach cbd679725c85a368f4e28f5b5ba6522657d9eadd
python3 -B "$D/reproducir.py" ../c49-candidato
cd ../c49-candidato
bash -n operacion/lanzar_v2.sh
bash -n operacion/cerrar_v2.sh
python3 -B -m unittest -v tests.test_poscierre_c49 tests.test_presupuesto_integrado tests.test_vigia tests.test_archivado
```

Se comprueban los 26 hashes de entradas del banco al suministrar el clon candidato. [Pruebas](https://github.com/marksato13/inv-cyberflow-v2/blob/cbd679725c85a368f4e28f5b5ba6522657d9eadd/tests/test_poscierre_c49.py) con datos sintéticos, SSH y servicios simulados. En Linux con Python 3.13.5 pasaron 46/46, RC 0. El primer ensayo Linux falló por falta del intervalo planificado en el doble. Se conservó su recibo y se corrigió el caso. En Windows se corrigió asimismo un conteo de prueba que incluía la verificación de cuota como si fuese otra lectura de montaje. El cierre de ensayo usó el Bash candidato en una sesión sin terminal y un directorio temporal. No se ejecutaron capturas ni se desplegó el candidato.

Para cotejo privado, [extraer_sensor.py](extraer_sensor.py) recibe la ruta absoluta a la captura de este ID y [extraer_estadisticas.py](extraer_estadisticas.py) la ruta a la EVE dedicada original de Sensor1. Ambos devuelven JSON sin payload. La segunda fuente sigue creciendo y se contrasta el segmento conservado por offsets y hash, no la igualdad de tamaño futuro. El recálculo público parte de proyecciones. Los originales, la identificación de las fuentes, el contenido del paquete PAX y los registros íntegros requieren acceso privado. No se recuperaron las dos marcas omitidas, el extremo posterior del anillo ni una prueba causal individual de los descartes. Esta entrega no modifica el dictamen ni autoriza otro intento.
