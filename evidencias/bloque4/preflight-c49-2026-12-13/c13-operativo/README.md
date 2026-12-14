# Adopción de C13 · 13 de diciembre de 2026

**Instalado y verificado en el laboratorio. Generación bloqueada hasta validar el intervalo de ejecución.** Horas de Lima (UTC−5). No se invocó el lanzador ni se activaron referencias, archivador, sondas o perfiles. Se mantienen los históricos, el programa, las 252 semillas, seis perfiles, siete jornadas y la cuota existente.

[Protocolo](https://github.com/marksato13/inv-cyberflow-v2/blob/cf671cfce89539f10d9265e3431453509f77f01c/evidencias/bloque4/preflight-c49-2026-12-13/c13-sombra/PROTOCOLO.md) · [Integración](https://github.com/marksato13/inv-cyberflow-v2/commit/462b0716107c8a3f90617ee981041bc724595029) · [Versión instalada](https://github.com/marksato13/inv-cyberflow-v2/commit/43ace5939442797e3ee2b66cac7cc9c80ff59553) · [Recibos de instalación](instalacion.json) · [SHA-256](SHA256SUMS)

## Comprobaciones y vigencia

| Control | Evidencia |
|---|---|
| Laboratorio | [Parada y condiciones](previas.json). 11/11 controles de parada, cinco equipos sincronizados, sin procesos incompatibles, candados del cierre libres. Se verificaron cuota, orígenes, ancla EVE, anillo, SPAN, permisos consultados de ambas referencias y presencia de la consola en ese corte. La disponibilidad futura del responsable requiere atención activa. |
| Instalación | Se prepararon ambas copias antes de sustituir archivos individualmente por renombrado atómico. Se cotejaron propietario, grupo, modo, SHA-256, importaciones y pruebas instaladas. Segunda actualización limitada al lector, al validador y a VERSION-C13. Inventarios finales de 28 entradas en VM-GESTION y 35 en Sensor1. |
| Pruebas | [Linux, 111 correctas](linux.json). La [primera evaluación](historial-linux.json) detectó una referencia estática obsoleta al comando del archivador y una ruta de aborto que podía parar las referencias antes que sus observadores. Se corrigieron ambas. Pasaron 109 pruebas y después otras dos de adquisición. Se ejercitaron las dos fuentes con 589 supervisiones sintéticas, sin atribuirles continuidad de campo. |
| Exclusión V1 | Una única regla añadida, comprobada por lectura posterior y en ambos cortes. Del 13 a las 12:25:50 al 15 a las 15:50:20. El [recibo inicial](fallo.json) conserva nombre del respaldo, hashes anterior y posterior, comprobación de permisos y comparación semántica del resto del TOML. |
| Primer intento | PF-C13-1797183348. RC 1, 15/16. C13 insuficiente, sin atribuir contaminación. Se detuvo la secuencia. |
| Validación instalada | [VAL-C13-1797183595](control.json), 12:39:55 a 12:40:55. Fases inicial y efectivo del script administrativo, RC 0 y 16/16 en ambas. Misma ventana de 183 870 s, del 13 a las 12:35:50 al 15 a las 15:40:20, con 600 s adicionales por extremo para V1. Se esperaron 35 s entre fases para observar avance de la traza. |

El SHA-256 del contrato de validación es `ba3ec74af43e85f0b86a19c99d003ce44bba677890f076a8a62476bac2549360`. Se deriva del contrato admitido conservando `autoriza_captura=false`. Cada lectura se vincula al ID, al contrato y al recibo anterior. El vigía comprueba cada 300 s y rechaza huecos superiores a 360 s. Si falta evidencia pide parada sin imputar contaminación. El cierre contrasta los recibos y las muestras, exige exclusión previa y lee la regla al finalizar sin añadirla retrospectivamente. Se conserva la ruta estricta histórica.

En los dos cortes corregidos ambos inventarios demostraron ausencia de tabla. No se asignaron ceros a conjuntos inexistentes. DC1 registró cero líneas. Se mantuvieron la identidad del agente, el modo sin aplicación y la inactividad del servicio anterior y su temporizador. De 88 819 a 88 821 entradas, dos añadidas, 152 aplicaciones históricas, cero nuevas y cero inválidas.

## Incidencia preservada

Se cotejaron en srv-dmz los 23 500 727 bytes de la lectura fallida por SHA-256 y el prefijo de la revisión anterior. La línea 88 807 llegó a las 12:36:01.248 entre las 12:35:59.854 y las 12:36:01.696. El lector usaba una única hora antes de recorrer el flujo. Ahora comprueba la marca después de recibir cada línea completa y exige que la última no exceda el fin del recibo. Se conservaron datos y plazos. El primer dictamen permanece insuficiente.

## Capacidad

Se mantiene la imagen pagada una sola vez. El coste físico observado fue de 4 294 971 392 bytes y el espacio útil de 4 126 875 648. Holgura en bytes sobre el umbral V10 en el [control corregido](control.json).

| Montaje | Holgura |
|---|---:|
| Sensor1 | 12 894 151 377 |
| Datos del bastión | 39 315 899 580 |
| Raíz del bastión | 470 339 068 |
| srv-dmz | 352 858 133 |
| DC1 | 25 599 843 892 |
| Clientes | 1 430 102 383 |

## Reproducción sin laboratorio

Desde la raíz de este commit, Python 3.13.5 en Linux, biblioteca estándar, Bash y utilidades GNU. Las pruebas de integración usan dobles.

```bash
D=evidencias/bloque4/preflight-c49-2026-12-13/c13-operativo
sha256sum -c "$D/SHA256SUMS"
python3 -B "$D/verificar.py"
python3 -B -m unittest -v tests.test_revision_c13 tests.test_c13_preflight tests.test_criterios_prolongados tests.test_revisar_criterios tests.test_vigia tests.test_c13_operativo tests.test_preflight_anillo tests.test_coordinacion_referencias tests.test_plan_cierre
```

[Verificar](verificar.py) reconstruye los dos contratos administrativos por ID, recalcula C13 y el intervalo V1, coteja respaldos y reproduce el caso límite con dos líneas sintéticas y las marcas registradas. La constatación independiente de los procesos, permisos, contenido TOML, inventarios originales, traza y metadatos de instalación requiere acceso privado. Se publican proyecciones y huellas.

## Reversión

Fuera de captura comprobar versión, candado e inventario. Usar por orden inverso las carpetas `C13-OPERATIVO-43ace5939442` y `C13-OPERATIVO-462b0716107c` bajo `/srv/cf-datos/revisiones` del bastión y `~/cyberflow-v2/revisiones` de Sensor1. Comparar cada SHA instalado, copiar el respaldo `anterior-<nombre>` a un temporal del mismo directorio de destino, verificar metadatos y sustituir atómicamente. Apartar los nuevos que carecían de original conservando su contenido. Cotejar con el inventario previo. Parar ante divergencias. Para V1 conservar el respaldo junto a la configuración. Antes de restaurarlo comprobar ausencia de capturas dependientes y coincidencia del hash posterior. Conservar la protección de intervalos que sigan requiriéndola.

## Pendiente

**Actualización de las 21:54:42 de Lima.** El [control de parada](parada.json) confirmó 11/11, sin candado y con el mismo código. La consola de guardia reconocida al mediodía ya no estaba disponible. La regla anterior, conservada sin cambios, termina el 15 a las 15:50:20 y ya no alcanza para una nueva ventana completa desde este corte. Se requieren un acuse vigente y una exclusión vinculada al nuevo horario antes de continuar. Los resultados de mediodía no se extrapolan.

El control administrativo no acredita la fecha efectiva del archivador ni la de la última sonda. La ventana de V1 es fija. Ante un cambio de inicio, hay que verificar cobertura y aplicar la exclusión correspondiente antes de generar. El ID experimental necesita contrato propio, guardia disponible, referencias activas, confirmación del archivador y sondas de Clientes con guarda de 240 s. Deben superarse las comprobaciones de ese intervalo. No se utilizó la autorización de captura, ni se cambió manualmente ningún veto.
