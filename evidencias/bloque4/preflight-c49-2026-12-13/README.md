# C49 · Arranque bloqueado antes del lanzador

**13 de diciembre de 2026, Lima.** El preflight de laboratorio de las 10:59:12 devolvió **RC 1**. Hay autorización para una captura legítima de 176 400 s. Se iniciaron **0 de 1**. No hubo sondas experimentales, registro de referencias, archivado V2, generación, entrenamiento ni reintento. No existen ID experimental, plan materializado de ejecución ni datos para un cierre científico. `MARK-C49-001` identifica la coordinación. Este resultado no altera los dictámenes anteriores.

[Alcance](alcance.json) · [Equipos y versiones](equipos.json) · [Preflight y presupuesto](preflight.json) · [Contraste de incidencias](diagnostico.json) · [Estado al salir](parada.json) · [Verificación offline](verificar.py) · [Manifiesto](SHA256SUMS).

## Alcance y secuencia

La [admisión aprobada](https://github.com/marksato13/inv-cyberflow-v2/blob/85d77a859502dce6a279dc1dd74e101fdd62c64d/evidencias/bloque4/particionado-cierre-2026-12-11/admision-v10-cuota-20261213/README.md) sigue siendo el antecedente técnico. El corte usa el árbol [2be8976](https://github.com/marksato13/inv-cyberflow-v2/commit/2be89769bdad85f6d2c9a3c80d7d39062b5dc693), candidato operativo `4803be70f9d5d8ac4c735c24ec644dfe8a843c14`. Se cotejaron 56 archivos por destino en total y dos auxiliares. Se comprobó también la ruta efectiva del registrador DNS. El campo VERSION legado del sensor no representa por sí solo los módulos instalados.

El [programa V2-C49](../../../programas/captura-49h.json) de huella `3fc7b0331f9b0d89ce0ad2c00e305ad944739a262715d5600cda5c186016652c` conserva seis perfiles, siete jornadas, 14 bloques, 40 tramos de nivel y 252 semillas distintas. Sus intervalos son relativos. No se les atribuyeron tiempos reales ni transacciones de investigación.

1. A las 10:57:48–50 se comprobó el acceso en cinco equipos. No se detectaron procesos incompatibles ni ocupación de los candados. Se comprobaron los seis orígenes, sincronización notificada por los sistemas, indicadores de las dos referencias y ancla, inodo y muestra reciente de EVE. La muestra de estadísticas registró cero descartes. El anillo PCAP tenía un segundo de antigüedad en el preflight. Son comprobaciones puntuales. Los permisos de referencia se consultaron con `sudo -n -l` sobre órdenes representativas, sin crear unidades.
2. En el bastión se ejecutaron `volumen_datos.comprobar()`, `presupuesto_vivo.medir` y `presupuesto_vivo.evaluar` con la [plantilla de admisión](../particionado-cierre-2026-12-11/admision-v10-cuota-20261213/contrato.json) intacta. El campo técnico `autoriza_captura=false` sigue intacto. El plan definitivo con ID y SHA común se difiere hasta que las condiciones permitan usar el flujo autorizado.
3. Se ejecutó una vez `bash "$HOME/cyberflow-v2/codigo/operacion/preflight_lab.sh" 1797177552 1797361422 69` como comprobación previa al lanzador. Ventana calculada del 13 a las 10:59:12 al 15 a las 14:03:42 de Lima. Incluye 176 400 s, 3 600 s iniciales, 150 s previos, 120 s finales y 3 600 s de holgura. Los 69 GB redondean el crecimiento neto previsto para Sensor1. El control independiente en bytes aplica la reserva completa. No se alcanzó la segunda comprobación sobre la ventana efectiva.
4. Se constató el veto antes de invocar [lanzar_v2.sh](../../../operacion/lanzar_v2.sh). Sin cambios en las claves de confianza, la configuración de V1, los servicios ni la cuota. No se creó un candado de ejecución.

## Motivos y condiciones para retomar

| Hallazgo | Consecuencia y acción |
|---|---|
| SPAN | El bastión rechazó la identidad SSH del switch. Una comprobación de identidad estricta sin autenticar devolvió 255. La huella ofrecida difiere de la guardada. Esto dejó sin lectura la sesión, velocidad y MTU. Son tres fallos del script con una causa de acceso común. No se sabe si cambió la configuración de SPAN. Verificar el dispositivo y su huella por consola de confianza antes de conciliar el registro. |
| Exclusión V1 | Cuarto fallo del script. Ninguna regla global cubría el cálculo preliminar. Se comprobó antes de la intervención normal del lanzador. No demuestra que haya fallado el instalador de la exclusión. Cuando proceda, respaldar y verificar la regla para el intervalo inicial y el efectivo con los márgenes del lanzador. No aplicar ahora una ventana ficticia. |
| Aislamiento C13 | El script imprimió `srvdmz_sets_vacios=ok` pese a dos errores de consulta. El conteo sobre salida vacía pierde el RC de la orden anterior. En el contraste administrativo, el listado se leyó con RC 0 y la tabla objetivo no figuró. Cada consulta individual devolvió RC 1. En DC1 el contraste devolvió RC 0 y salida vacía. El [control de sombra](https://github.com/marksato13/inv-cyberflow-sistema/blob/5d849bf6e072a23b4763d5ab7392aafedb2d31a7/deploy/etapa4/srvdmz/estado_sombra.py) distingue esa ausencia de una tabla activa. El [criterio C13](../../../docs/BLOQUE4-CRITERIOS-PROLONGADOS-2026-11-29.md) y el [vigía](../../../operacion/vigia_v2.py) requieren valores conocidos. Se preservan dos incógnitas. Conciliar la fuente de los contadores con el modo sombra y garantizar lecturas válidas en preflight, supervisión y final, sin simular ceros ni activar reglas para pasar. No se acreditó aplicación de restricciones. |
| Atención | La coordinación se reservó con la cuenta de Mark. Sin acuse de una persona de guardia en consola independiente ni relevo confirmado. Antes de iniciar, demostrar la recepción de un aviso y registrar quién lo atiende. Seguir el [procedimiento de cierre](../particionado-cierre-2026-12-11/admision-v10-recibos-20261213/README.md#atención-del-cierre). La vigilancia revisa cada 20 s y el latido debe tener menos de 60 s. El aviso de 3 h 30 min requiere acuse inmediato. Una etapa activa puede seguir escribiendo y requiere intervención antes del límite de 4 h o de comprometer la reserva. |

El script informó cuatro fallos entre 18 comprobaciones. La insuficiencia C13 se detectó al cotejar stderr y los códigos individuales. La atención se evalúa por separado. Un diagnóstico posterior de lectura agotó 95 s en el canal a srv-dmz y no se obtuvo el recibo complementario de DC1 por esa vía. El acceso directo por el bastión respondió después en ambos equipos. Se conservó la incidencia, sin atribuirle una causa ni iniciar un nuevo preflight.

## Capacidad

La imagen conserva 4 294 971 392 B físicos pagados una sola vez y 4 126 875 648 B útiles. Se comprobaron montaje y permisos sin recrear ni formatear. La primera columna de saldo utiliza el cálculo vivo admitido. La última mantiene íntegro el crecimiento futuro y no da crédito por consumos ya observados. Todos los importes están en bytes.

| Montaje | Libre | Reserva | Saldo vivo | Saldo sin créditos |
|---|---:|---:|---:|---:|
| Sensor1 | 107132657664 | 25623970612 | 12895458001 | 12847506129 |
| Bastión datos | 62698528768 | 15917200000 | 39315899580 | 39315801276 |
| Bastión raíz | 2471800832 | 663673242 | 470339068 | 461733372 |
| srv-dmz | 26126925824 | 5225424487 | 352858133 | 352661525 |
| DC1 | 35084533760 | 7017407284 | 25599843892 | 25597341236 |
| Clientes | 4581494784 | 916309607 | 1430102383 | 1430049135 |

## Estado final

A las 11:05:48 el verificador instalado [comprobar_parado.sh](../../../operacion/comprobar_parado.sh) terminó con RC 1, cero fallos y una lectura no verificada. **Resultado formal indeterminado** por conexión rechazada al inventario del hipervisor de datos. La consulta al hipervisor de captura había sido satisfactoria. No se observaron procesos del bastión, archivador, referencias V2 ni candado. El anillo, Suricata y limpieza de Sensor1 seguían activos. A las 11:06:17 la comprobación directa en Clientes verificó identidad, programa y ausencia de generadores y supervisores, con `pgrep` RC 1 y cero PID. No se sustituye el resultado del hipervisor por esta lectura del invitado. Recuperar la consulta administrativa de inventario para certificar la parada formal.

## Reproducción sin laboratorio

Usar Python 3.11 o superior, biblioteca estándar, Git y finales LF. Desde la raíz extraída en el commit de este informe, ejecutar lo siguiente.

```bash
python3 -B evidencias/bloque4/preflight-c49-2026-12-13/verificar.py
sha256sum -c evidencias/bloque4/preflight-c49-2026-12-13/SHA256SUMS
```

El verificador termina con RC 0 al reproducir el bloqueo. Recalcula programa, hashes, reservas, saldos y los cuatro fallos. Prueba el tratamiento de dos valores desconocidos con la función real de C13 y un caso artificial separado. Usa la última marca de las seis lecturas para reproducir la evaluación de un lote sin serie previa. No demuestra una cadencia futura. Se cotejan los recibos de SSH, estados, códigos y la declaración de no inicio. La transcripción mínima del contraste de aislamiento está identificada como tal. No se reconstruyen muestras ausentes.

Los [hashes de los once registros fuente](huellas-privadas.json) identifican las entradas locales. Las proyecciones omiten identidades SSH, rutas administrativas personales y datos de infraestructura innecesarios. El cotejo de los originales y de la sesión administrativa requiere acceso privado. No se afirma que los hashes sustituyan el respaldo. No se produjeron PCAP, EVE ni manifiestos de una ejecución científica nueva.
