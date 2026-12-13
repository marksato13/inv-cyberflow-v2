# B4 · Capacidad y preparación del cierre
**Dictamen vigente del 12 de diciembre de 2026, 23:14:39 de Lima · BLOQUEADO.** Es la hora de la última lectura del corte. Se necesita ampliar Sensor1, acreditar la envolvente de escritura y terminación y verificar la cuota y el contrato instalado antes de solicitar las 49 h. Se conservan observación pasiva, EVE, cotejos completos y sus limitaciones, incluidos los fallos. Esta revisión solo hizo consultas administrativas y un ensayo Linux adicional sin red experimental. No cambió discos, servicios, permisos ni instalaciones.

[Presupuesto calculado](presupuesto.json) · [Lecturas](campo.json) · [Intervención condicionada](INTERVENCION.md) · [Ensayo y reproducción](REPRODUCCION.md) · [SHA-256](SHA256SUMS) · [Matriz](../../../../docs/MATRIZ-B1-B4-V4A-2026-11-30.md)

## 1. Capacidad útil antes de cualquier cambio

La revisión parte de la [entrega de Uziel 840328c](https://github.com/marksato13/inv-cyberflow-v2/commit/840328c20897934f52cbf9a96512c291e93e8b91). Se mantienen la [base v5](../../cierre-prolongado-2026-12-11/presupuesto-49h-v5.json), los pisos de [v8](../resolucion-20261212/presupuesto-v8-con-cuota-propuesta.json) y el mayor presupuesto local de las [referencias del piloto](../../piloto-integrado-2026-11-29/sensibilidad-presupuesto-revisada.json). Los importes siguientes están en bytes. Cada fila representa un filesystem distinto. El saldo usa el libre observado menos el consumo prospectivo y la reserva actual. Los supuestos de parada aún requieren validación.

| Equipo y montaje | Libre | Consumo incluido drenaje | Reserva actual | Libre mínimo recalculado | Saldo actual |
|---|---:|---:|---:|---:|---:|
| Sensor1 / |111591813120|211257400524|25623970612|264071750655|−125289558016|
| Bastión /srv/cf-datos |65178271744|9992497570|15917200000|25909697570|39268574174|
| Bastión / |2477936640|1583800384|663673242|2247473626|230463014|
| srv-dmz / |26137194496|20851985273|5227438900|26064981592|57770323|
| DC1 / |35102367744|2546040610|7020473549|3546040610|25535853585|
| Clientes / |4583071744|2797600768|916614349|3497000960|868856627|

Las rutas /home y /var/log se cargan a la raíz correspondiente. En DC1 se excluye el tmpfs /tmp. La holgura de srv-dmz y la raíz del bastión es estrecha. Volver a medir al admitir el plan y bloquear ante cualquier insuficiencia. Los dispositivos de la guardia instalada abarcan Sensor1 y los dos del bastión. La vigilancia de referencias por separado cada 20 s con piso de 1 GB no garantiza la reserva recalculada de este cuadro. Se debe contrastar también el crecimiento y la reserva en los otros tres equipos antes de admitir la configuración final.

## 2. Conciliación y custodia

* Sensor1 pasó de 127960752128 B en [v6](../presupuesto-v6.json) a 126594252800 en la [preparación](../preparacion-20261212/presupuesto-por-montaje.json), 110583996416 [durante los ensayos](../resolucion-20261212/montajes-sensor-durante-ensayo.json), 111692042240 [al cierre v8](../resolucion-20261212/montajes-finales.json) y 111591813120 en este corte. Variación neta desde v6 de −16368939008 B. Tras la medición intermedia se recuperaron 1108045824 B netos hasta v8. Desde entonces se consumieron otros 100229120 B. No hay atribución por fichero para todo el intervalo.
* Los dos árboles visibles de ensayos del día 11 ocupan 3572150272 y 4490063872 B físicos. La [entrada r2](../resolucion-20261212/resultados/sensor/cierre-bin-20261212/fixture-49h-r2/ENTRADAS.json) documenta 4944326230 B lógicos de referencias corregidas en Sensor1 además del antecedente con cabecera distinta. La [insuficiencia de 131072 conexiones](../preparacion-20261212/resumen-capacidad.json) dejó picos de 356845056 y 350668296 B con RC 1 y 3. Son máximos muestreados, no saldos actuales. Los árboles anteriores pueden preceder a la primera foto. No se les atribuye toda la caída. El inventario parcial da 7419199488 B en V2, incluidos 2041507840 de reanálisis y 1880719360 de capturas, 8971591680 en V1 y 2448412672 en journal. No sumar subdirectorios a sus padres.
* Bastión datos pasó de [79514804224](../resolucion-20261212/libres-para-presupuesto.json) a 65331179520 B antes de esta revisión. Los [dos PCAP del primer orden](../resolucion-20261212/resultados/entradas-regeneradas-clon.json), los [del orden original](../resolucion-20261212/resultados/entradas-regeneradas-orden-original.json) y la [imagen desmontada](../resolucion-20261212/resultados/filesystem-propuesto-4GiB.json) explican por magnitud 14183562996 de 14183624704 B. Quedan 61708 B de diferencia indicativa al combinar longitudes lógicas con bloques físicos. No es una conciliación por inodo. La muestra nueva dejó exactamente 152907776 B físicos y el mismo descenso de libre. En la raíz del bastión la diferencia desde v8 es −7241728 B, sin atribución individual.
* La cuenta de lectura no pudo recorrer los dos árboles de Uziel. El administrador puede aportar únicamente los agregados de la [lista de lectura](INTERVENCION.md). Los 4096 B de una carpeta denegada no representan su contenido. No se financia el plan con recuperaciones supuestas. Los originales, parciales, intentos, respaldos y manifiestos se conservan. Las entradas deterministas, las copias de código identificadas y las imágenes instrumentales son regenerables técnicamente, pero no se autoriza su retirada. Todo lo existente ya pesa en `df`.

## 3. Partidas y coexistencia

| Sensor1 | Bytes prospectivos | Criterio |
|---|---:|---|
| PCAP gzip archivado |22837000000|Pico sostenido v5 |
| EVE de origen y copia |2197000000 + 2469000000|Inodo fuente y evidencia archivada coexisten |
| CSV V1 |571813550|Se conserva v5, por encima de los 3,47 MB/h en reposo |
| Journal y logs de V1 |4294967296 + 2147483648|Sustituyen los 300 y 800 MB. Journal permite más de otro inventario actual de 2448412672 B. V1 supera dos veces la hipótesis anterior |
| Otros servicios |2147483648|Otra provisión del tamaño de logs V1 para escritores independientes, excluye EVE, journal, CSV y anillo |
| Registros copiados |24473731483|20258491257 de extremo + 73498402 DNS + 3068000000 de series + 1 GiB de otros registros. Se sustituye el agregado de 9162000000 B |
| Resultados, generador y restantes |2223000000|Partida restante de v5. El generador se transfiere al cerrar |
| Descompresión PCAP |56087000000|Contingencia íntegra de 49 × bruto horario. Los lectores incrementales no demuestran la exclusión de toda materialización en el conjunto del cierre |
| Anillo y copia sin comprimir en curso |2147483648|Hipótesis de hasta 1 GiB de originales pendientes y 1 GiB de copia simultánea. Separa tránsito de gzip final |
| Imagen física SQLite |4294971392|Medida en bastión. Una sola imagen, sin sumar ficheros internos, cuota antigua o suplemento v6 |
| Margen de ventana y bloques |2151474499|5 % sobre 43029489980 B de partidas ordinarias, excluye referencias ya proyectadas con guardas, contingencia, cola e imagen. Los 7470 s adicionales del tope inicial sobre 176400 s representan 4,24 % |
| Parada y drenaje adicionales |83214991360|Solo el crecimiento extraordinario posterior a la última lectura admitida, por encima de lo ya presupuestado |
| **Total** |**211257400524**|Se conserva el peor solapamiento salvo exclusiones acreditadas |

El [archivador](../../../../captura/archivar_v2.py) copia el original cerrado del anillo, comprime la copia y verifica el contenido antes de retirar esa copia. El original del anillo, la copia y el gzip pueden coexistir. El [cierre](../../../../operacion/cerrar_v2.sh) transfiere el PCAP del extremo por tubería a Sensor1. No se imputa otra copia en disco al bastión. El DNS sí pasa por datos del bastión y se copia a Sensor1. En bastión se conservan 3068000000 de originales y 3165788864 de gzip, 11000000 del auditor, la referencia DNS y 1 GiB para restantes y temporales. La [compresión verificada](../../../../operacion/comprimir_cierre.py) contempla fallo con original retenido. Si no se comprime, el espacio queda reservado. Raíz conserva 185 MB y 1 GiB para servicios, sin pagar las escrituras del otro montaje.

Para srv-dmz y DC1 se descuenta una sola vez la reserva local de 1000000000 de la sensibilidad global antes de aplicar el mayor piso. Se añaden 256 MiB de servicios en srv-dmz y 2 GiB en DC1. Clientes tiene 1 GiB de resultados y otro de servicios. Son asignaciones de planificación. La de srv-dmz deja poco margen y requiere comprobación específica. El registro del servidor y las trazas auxiliares han de caber dentro de sus asignaciones. Ningún límite de journal se deduce de comentarios de configuración.

## 4. Parada y drenaje

El [vigía](../../../../operacion/vigia_v2.py) deja de renovar y solicita parada. Comprueba `terminado` antes de pedir `PARAR` al archivador. Ante falta de confirmación conserva el archivo activo. Al terminar exige estado y manifiesto de la misma ejecución. Una salida incompleta sigue siendo insuficiente. Para dimensionar se usa el siguiente escenario de estrés. Ninguno de estos tiempos se ha añadido como prórroga.

| Fase | s presupuestados | Derivación |
|---|---:|---|
| Detección |60|Hueco máximo admisible en el plan. Una medición tardía invalida, sin asegurar que el proceso pueda actuar |
| Retirada y petición |20|Una llamada del ejecutor, con timeout |
| Confirmación |470|15 pausas de 10 s y hasta 16 consultas de 20 s. El vencimiento del permiso de 90 s o gracia inicial de 120 s transcurren en paralelo |
| Orden al archivador |20|Una llamada tras confirmación |
| Seguimiento |1800|Presupuesto del monitor, sin implicar fin del escritor |
| Última vuelta |110|Una pausa y hasta cinco llamadas en la rama de medición de tres montajes e identidad del loop |
| **Total** |**2480**|Hipótesis de almacenamiento. Una ampliación del colector obliga a revisar la última vuelta |

El [drenaje aislado](../resolucion-20261212/resultados/drenaje-tecnico/) recorrió 106680072 B y 84000 paquetes en 9,331 s, pico de 244875264 B. Conservar RC 1 por huecos. Escoger 32 MiB/s en Sensor1 redondea hacia arriba a potencia de dos el cociente de ocupación pico y tiempo del caso, 26,24 MB/s. Ese cociente no mide una tasa máxima de escritura. La cola de 2 GiB cubre más de ocho veces aquella ocupación. El [servicio observado](../resolucion-20261212/limites-captura-solo-lectura.json) rota cada 5 s, sin límite de bytes por fichero. Las demás tasas supuestas son 1 MiB/s en datos, 256 KiB/s en Clientes y 128 KiB/s en las demás raíces. Esta última supera los 91735 B/s del máximo por minuto de srv-dmz promediado en 60 s. No implica un límite de ráfaga. Los bytes por fase y montaje figuran en [presupuesto.json](presupuesto.json).

**Qué falta demostrar.** Acotar escrituras agregadas y cola con contadores de bloques, ficheros abiertos, latido y un observador independiente de la conexión SSH. Con entrada local identificada y sin tráfico, medir la secuencia desde última lectura válida, solicitud, pérdida de canal, confirmación efectiva de todos los PID y FD de la ejecución, cola vacía, fsync y manifiesto estable. Incluir un compresor lento, fallo de canal y escritor persistente. Probar que un límite de almacenamiento o una parada independiente contienen la rama sin confirmación. Si el escritor sigue vivo, ninguna multiplicación de tasa por timeout acredita una cota. Ante lectura perdida, cola mayor, cambio de dispositivo, consumidor no identificado o presupuesto excedido, retirar permiso, conservar parciales y exigir intervención. No matar ni truncar servicios ajenos. Las rotaciones de servicios no autorizan descontar recuperaciones futuras.

## 5. Propuesta para ESXi

Sea F el libre inicial antes de la imagen nueva, B el consumo incluido su coste y R₀ el piso anterior. Se exige `F ≥ B + max(R₀, ceil(F/5))`. El mínimo es `max(B+R₀, ceil(5B/4))`. La reserva se congela tras el crecimiento sobre el libre real y se mantiene durante el uso. La imagen ya pagada se descuenta de B al medir después del montaje. La prueba de frontera rechaza un byte menos. Los 14873713314 B publicados por Uziel eran un déficit parcial de otra foto.

* Libre útil necesario en Sensor1 **264071750655 B**. Faltan **152479937535 B** útiles. Con el piso antiguo fijo la diferencia sería solo 125289558016 B.
* Disco de 200 a **384 GiB**. Se reservan 1 GiB del incremento para alineación, PV y extents sin asignar. De los 183 GiB que irían al LV se reconoce el 90 % como libre. Se descuentan 19649475380 B de forma prospectiva para metadatos y bloques no disponibles. La diferencia actual entre LV y total ext4 es 3515400192 B y entre libres totales y disponibles 8663089152 B, en conjunto 5,76 % del LV. El 10 % es una precaución, no una predicción del formateador.
* El mínimo nominal con esos supuestos es 385244259441 B. Se redondeó al siguiente múltiplo de 32 GiB para absorber deriva de ocupación y variación de geometría. Objetivo 412316860416 B. Proyección de libre 288437091532 B antes y 284142120140 B después de la imagen. Reserva 57687418307 B y saldo adicional 19492272701 B. Sustituir estas proyecciones por `df` y coste físico reales antes de emitir el contrato. Revisar también capacidad física del datastore, incluidos thin provisioning y respaldos.

## 6. Alcance y decisión

El [candidato b86e206](../resolucion-20261212/despliegue-candidato.json) mantiene respaldos y comprobación de 12 archivos por equipo en cuatro equipos, 12 pruebas de guardia y diez pasos del bloque instalado. La [prueba específica](REPRODUCCION.md) añade evidencia de mezcla y límites. La cobertura pasiva RC 0 con cuatro fuentes y rotaciones 6/5 y la inspección de EVE siguen satisfechas en su intervalo. No se repitieron. C10 y los fallos previos quedan intactos.

**Bloqueado.** Faltan capacidad física autorizada, límites acreditados de servicios y parada, admisión del volumen respaldado y verificación con el montaje operativo. La prueba de integridad desde clon puede comprobar la aritmética sin esos permisos. Continuidad real de 49 h, tasas, pérdidas, sincronía, rotaciones, cadencia y resultado científico corresponden a una captura futura con autorización distinta. Ninguna de ellas se exige como evidencia anticipada.
