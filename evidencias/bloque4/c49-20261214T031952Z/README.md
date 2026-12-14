# C49 · V2-C49-20261214T031952Z · 14 de diciembre de 2026

**Dictamen `no_aprobada`, cierre RC 4, `fin_no_acreditado`.** El vigía interrumpió la generación al rechazar la marca temporal de la medición de presupuesto de Clientes. Transcurrieron 28 213,714 s entre el primer lanzamiento de perfil y el manifiesto final de Clientes, de 176 400 s previstos. El único intento autorizado terminó. No hubo reintento, ataques ni entrenamiento. Las pruebas de preparación y los intentos históricos conservan sus resultados.

[Programa y semillas](../../../programas/captura-49h.json) · [Código operativo cfd7200](https://github.com/marksato13/inv-cyberflow-v2/commit/cfd72009c2083f6b0510b49be4c46d4a685135d0) · [Matriz B1–B4](../../../docs/MATRIZ-B1-B4-V4A-2026-11-30.md) · [Manifiesto](SHA256SUMS)

## Índice de comprobación

| Evidencia | Qué permite revisar |
|---|---|
| [Instalación](versiones.json) | 71 entradas por destino en cinco equipos, versiones Python, respaldos previos de Sensor1 y VM-GESTION, huellas y resultado de las 114 pruebas Linux. Las 16 comprobaciones auxiliares se enumeran como antecedentes. |
| [Preflight](preflight.json) | Dos fases efectivas de 16 controles cada una, cinco sondas satisfactorias, V1, acuses, orden de lectura y presupuesto inicial. El contador bruto de una comprobación negativa en Clientes corresponde al aviso informativo de cruce de medianoche UTC. |
| [Ejecución, cierre y recibos](ejecucion.json) | Programa, tiempos, manifiestos proyectados, señales, PID, InvocationID, salida y grupos vacíos. Parada, exclusión, medición del monitor y candado. |
| [Serie de aislamiento](c13.json.gz) | Dos preflights y 93 lecturas de vigía, con enlaces entre recibos. |
| [Seguimiento](vigilancia.json.gz) | Presupuesto, vigía, supervisión, referencias y SPAN. Las columnas SPAN son envío, recepción, descartes, paquetes y bytes. Los tiempos numéricos son segundos Unix. |
| [Auditor](auditor.json) y [guardia](guardia.json) | Estados de cuatro fuentes, extremos, rotaciones y RC. Incidencias de consola y seguimiento local. |
| [Proyección por transacción](transacciones.csv.gz) | Identificador, perfil, instantes, inicio relativo, bloque, jornada, nivel, clase y acción. No incluye cargas útiles, URL ni respuestas. |
| [Inventario privado proyectado](inventario.json.gz) y [custodia](custodia.json) | 5 808 filas con equipo, ruta relativa, bytes y SHA-256. Se omiten dos textos de acuse y se sustituye una dirección de gestión por el rol DC1. |
| [Verificador](reproducir.py) y [salida esperada](esperado.json) | Recálculo sin red del alcance disponible y contraste del rechazo. |

## Cronología

Hora de Lima, UTC−5. Se conservan las marcas de cada sistema. Las diferencias entre relojes no son cotas de latencia física.

| Fecha y hora | Hecho |
|---|---|
| 13 dic 22:19:55 | Comienza la ventana del lanzador. V1 incorporó una regla global desde el 13 a las 22:09:55 hasta el 16 a la 01:34:25. Se verificaron el respaldo, permisos y único cambio semántico. Las lecturas inicial, efectiva y de cierre eligieron la misma regla. |
| 13 dic 22:20:26,221 | Primer paquete del anillo conservado. El proceso del archivador arrancó a las 22:20:59,785. Se conserva el margen previo. |
| 13 dic 22:21:01,309 | Fin de la última sonda. Comienzo permitido a las 22:25:02, con guarda mínima de 240 s. |
| 13 dic 22:25:10,933 | Primer proceso de perfil lanzado. Los seis eventos de inicio propios quedan entre 22:25:11,114 y 22:25:11,216. El programa preveía fin el 15 a las 23:25:02 y margen final de 120 s. |
| 14 dic 06:15:08,636 | Última decisión favorable del presupuesto. El último permiso registrado por el vigía fue a las 06:15:10,085. |
| 14 dic 06:15:22,632 | Decisión 1 971, único veto, `clientes:medicion_vencida`. |
| 14 dic 06:15:24,647 | Clientes dejó manifiesto incompleto. Los seis perfiles indicaron interrupción. |
| 14 dic 06:15:25,070 | El vigía consignó `presupuesto:clientes:medicion_vencida` tras retornar la orden de parada. El registro no fecha el envío exacto. |
| 14 dic 06:15:37,049 | Último paquete registrado en Sensor1. El archivador finalizó a las 06:15:43,162, contención confirmada y RC 1. A las 06:15:51,823 el vigía registró generación confirmada y archivo finalizado. |
| 14 dic 06:18:46,305 | Aviso de srv-dmz por falta de crecimiento durante más de 180 s dentro del intervalo planificado. La generación ya había terminado. |
| 14 dic 08:01:57 | Codex volvió a consultar el bastión y detectó la parada. La última lectura local conservada era de las 04:16:19. Se perdió la consola independiente y la espera del lector local terminó con código 1073807364. No se atribuye la causa del veto al canal de gestión. |
| 14 dic 08:03:54,737 | Inicio del único cierre. Confirmación de parada y liberación de las referencias de srv-dmz y DC1 a las 08:04:07,295 y 08:04:08,387. El cierre devolvió RC 4 a las 08:04:08,793. |
| 14 dic 08:05:08,894 | Terminación identificada del auditor por SIGTERM entre consultas. Se conserva RC −15. |

El fin de Clientes precedió en **6 523,739 s** la liberación de la última referencia. Hubo un retraso operativo de atención. El vigía detuvo generador y archivador. Las referencias siguieron activas hasta el cierre manual. El supervisor auxiliar esperaba al auditor tras acabar el lanzador y carecía de una vía autónoma de cierre tras el aborto. El visor independiente se desconectó más de una vez. La disponibilidad ininterrumpida de la guardia no está acreditada.

## Motivo y límites de la reconstrucción

La [regla de vigencia](../../../operacion/presupuesto_vivo.py) exige una marca finita y una edad entre 0 y 60 s inclusive, calculada en el bastión con la hora informada por el equipo. El [vigía](../../../operacion/vigia_v2.py) persiste el resultado, la hora del registro y los saldos. Faltan el valor original de `epoch` de Clientes de ese ciclo, la hora exacta de evaluación y los extremos de la consulta. El registro no distingue edad negativa, exceso de 60 s o marca no finita. El intervalo de 13,996 s entre decisiones consecutivas tampoco es la edad de la medición. Un desfase estimado anteriormente por SSH carece de la resolución y simultaneidad para sustituirla. Los ejemplos de borde en el verificador son exclusivamente técnicos.

Los saldos sobre umbral, en bytes, al producirse el veto fueron positivos en los seis montajes.

| Sensor1 | Bastión datos | Bastión raíz | srv-dmz | DC1 | Clientes |
|---:|---:|---:|---:|---:|---:|
| 12 894 151 377 | 39 315 899 580 | 470 339 068 | 352 858 133 | 25 599 843 892 | 1 430 102 383 |

El [vigilante de referencias](../../../operacion/vigilar_referencias.py) fija la hora de inicio del ciclo antes de consultar ambos equipos. Cada escritura obtiene otra marca. Para el último aumento de srv-dmz a 407 706 267 bytes, la diferencia entre inicio y escritura fue 0,840225 s. El aviso se escribió aproximadamente 0,000409 s después de la muestra que lo activó. El verificador conserva ambas series y exige la misma muestra, equipo, bytes y condición. El incidente posterior sigue registrado. No se emplea para explicar el primer veto.

El [control de cierre](../../../operacion/guardia_cierre.py) exige referencias sin señal de fallo, manifiestos completos y contención satisfactoria. Los dos recibos individuales de referencia dieron salida 0, procesos ausentes y grupos vacíos. El indicador de referencia y los dos manifiestos incompletos impiden continuar. Se conserva el candado, único fallo en 11 comprobaciones finales. Se confirmaron ausencia de procesos propios, V1 en servicio y Clientes encendida. El valor `hasta_planificado_epoch=0.0` procede del arranque diferido del archivador con `--hasta-epoch 0`. Se conservan por separado el plan, el tope y el fin efectivo de la parada.

## Datos parciales

Cada perfil corresponde a un único origen experimental. De P1 a P6 se usaron en orden las direcciones 10.10.20.21 a 10.10.20.26. El verificador contrasta la correspondencia con el programa y cuenta los identificadores únicos según el tiempo relativo de cada perfil.

| Perfil | J1-B1 | J1-B2 | J2-B1 parcial | Total |
|---|---:|---:|---:|---:|
| P1 | 830 | 850 | 400 | 2 080 |
| P2 | 2 315 | 2 548 | 1 188 | 6 051 |
| P3 | 136 | 140 | 32 | 308 |
| P4 | 1 668 | 1 646 | 392 | 3 706 |
| P5 | 310 | 232 | 64 | 606 |
| P6 | 850 | 824 | 224 | 1 898 |
| Total | 6 109 | 6 240 | 2 300 | 14 649 |

Se conservaron todas las filas del generador. Son 4 351 DNS, 7 519 obtenciones, 1 853 consultas y 926 envíos. El generador clasificó 14 649 como `ok`. Hubo 13 061 en nivel base y 1 588 en aumentado. Estas cuentas brutas no demuestran cobertura de paquetes o aceptación científica. Los once bloques siguientes no se ejecutaron. Las cinco sondas del preflight están separadas de este denominador. No se generaron etiquetas, ventanas aceptadas, exclusiones de análisis, partición entrenable ni resultados para bloques ausentes.

En origen coincidieron 5 674 archivos de PCAP con su inventario, el hash de EVE y las 13 entradas del manifiesto de Clientes. El archivador declaró 2 960 380 899 bytes lógicos de PCAP y 126 003 906 de EVE, sin huecos registrados. En 12 968 muestras de SPAN del intervalo de paquetes no aumentó el contador de descartes. El manifiesto también registra **399 661 de incremento de rx_dropped de la NIC**. Se conserva el hallazgo. Su relación con las transacciones experimentales requiere contraste privado del tráfico y los contadores. No cabe concluir pérdida nula o asignar el total a la población.

La serie C13 contiene 95 recibos compatibles hasta el último ciclo documentado, sin fase final tras el rechazo. La proyección de pfSense conserva 586 consultas por fuente, 13 rotaciones de system.log en A y 12 en B, ninguna de ntpd.log. El dictamen de los cuatro almacenes sobre el inicio del lanzador hasta el fin del archivador fue `sin_eventos`. Su RC −15 y la falta de cobertura de las 49 h impiden acreditar la observación completa. No se recortó el plan para aprobar.

La puerta de cierre impidió transferir las referencias, conciliar, deduplicar, calcular C10 formal, extraer y comprobar las [28 características](../particionado-cierre-2026-12-11/admision-v10-20261213/esquema.json). El dictamen vigente conserva esas limitaciones.

## Custodia

Se releen los archivos de cada paquete local y se cotejan SHA-256, tamaño, nombre, UID, GID, modo y mtime en ns con los originales. En VM-GESTION, Sensor1, Clientes y DC1 se verificaron cuatro archivos privados, directorios 0700 y ficheros 0600, sin mover los originales. Estos paquetes comparten equipo con la fuente. No se certifica una copia en otro dominio de fallo.

En srv-dmz se verificó el original de 407 706 267 bytes. El empaquetado comprimido calculado en memoria requería 381 194 609 bytes frente a 325 001 237 de saldo sobre el umbral al comprobarlo. Se conservó el original sin crear el paquete local ni retirar el candado. **Copia privada adicional pendiente**. El inventario y el hash no permiten recuperarlo sin acceso al original.

## Reproducción

Usar la raíz de un clon de este commit y Python 3.11 o posterior con la biblioteca estándar, sin conexión al laboratorio. El programa de 49 h identifica el plan y las semillas. No se ejecuta el generador.

```bash
D=evidencias/bloque4/c49-20261214T031952Z
sha256sum -c "$D/SHA256SUMS"
python3 -B "$D/reproducir.py"
```

En Windows se puede usar `python -X utf8 -B evidencias/bloque4/c49-20261214T031952Z/reproducir.py`. RC 0 del verificador significa que se reproduce el rechazo, no que la captura se apruebe.

* **Recalculable.** SHA-256 del contrato a partir de la [plantilla técnica](../particionado-cierre-2026-12-11/admision-v10-cuota-20261213/contrato.json) y las huellas publicadas, códigos por equipo, C13 disponible, guarda, SPAN, conteos y tramos, vigencia en ejemplos sintéticos, saldos, secuencia, incidente de referencia, reglas de cobertura parcial de pfSense y rechazo con la puerta real en memoria.
* **Solo cotejable.** Registro del veto temporal, estado de campo, señales y recibos de administración, guardia, multiplicidad de respaldos y controles realizados en origen. Los hashes se contrastan con los recibos. La integridad de los paquetes, tramas, metadatos privados y tramos originales de pfSense requiere acceso a sus bytes. Los dos instantes omitidos al evaluar la vigencia tampoco aparecen en los registros privados consultados.
* **Antes de otra decisión.** Revisar la adquisición horaria conservando en futuras mediciones inicio y fin de consulta, reloj remoto, instante evaluador, edad con signo y motivo preciso. Resolver la atención del cierre tras aborto y la custodia de la referencia. Cualquier nueva generación requiere autorización independiente.
