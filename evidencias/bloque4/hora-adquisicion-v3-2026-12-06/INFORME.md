# Hora diagnostica V3: no aprobada, cerrada y sin repeticion

Ejecucion **V2-ADQV3-D60-20261207T040636Z**. Se conserva el dictamen `no_aprobada` (`fallido`, codigo 1), los originales privados y todos los historicos. No se completo la hora. No hubo reintentos automaticos ni se iniciaron las 49 h. V2 detenido, V1 activo, Clientes encendida sin generadores, verificacion final sin fallos ni elementos no verificados.

## Correccion del arnes y acceso a la hora

El arnes corregido `0873b466225194588f9cef189b6329c85cf26843` conserva el maximo de 240 s. Nueve regresiones offline y la unica nueva comprobacion tecnica aprobaron: 182.9002783719916 s monotonic y 182.90114092826843 s wall, incluyendo parada. Evidencia y reproduccion: [arnes R2](../arnes-v3-r2-2026-12-06/README.md). El intento anterior de 240.2344005 s sigue [no aprobado](../adopcion-v3-2026-12-06/INFORME.md). La reserva interna de 30 s no amplia el limite. No se altero el criterio durante la comprobacion ni durante la hora.

Se ejecutaron preflight efectivo y tres tandas frescas a epochs 1796616240, 1796616300 y 1796616360; todas conformes. El supervisor real paso de vacio a primera lectura pendiente y segunda comparacion valida dentro de 3 s. La generacion se habilito despues de estas puertas. Total posterior: once tandas durante la generacion, de las que diez aprobaron y la ultima veto la secuencia. Las tres tecnicas previas no se reutilizaron.

## Version y configuracion efectiva

Candidato operativo `7bcc77e913c5244e3234f0a1612e4ae99892dcf1`; arnes `0873b466225194588f9cef189b6329c85cf26843`. [Versiones y hashes por equipo](versiones.json), [manifiesto del despliegue](../adopcion-v3-2026-12-06/manifiesto-por-equipo.json), [respaldos y despliegue](../adopcion-v3-2026-12-06/despliegue.json), [compatibilidad Python](../adopcion-v3-2026-12-06/compatibilidad-python.json). Bastion/DC1 Python 3.13.5; Sensor1/Clientes 3.12.3. El codigo_version `078d3bf` que emite el lanzador identifica el checkout base remoto, no los archivos actualizados: los hashes desplegados fijan la version efectiva. No debe confundirse con el candidato.

Modo explicito `diagnostico_adquisicion_v3`, referencia VIP de mismo reloj, adquirente nativo, ocho consultas por equipo/tanda, espaciado previsto 4 s y tandas cada 60 s. Sonda, auditor, supervisor, controlador y vigia usan el modo diagnostico; el vigilante continuo conserva su subprotocolo `observacion_intervalos_v2`. La puerta de 0.25 ms no se aplica. Faltando cotas externas, intervalo fisico null y atribucion fisica indeterminada. Los comandos efectivos de supervisor, cancelacion, parada y cierre estan en [ejecucion.json](ejecucion.json); el controlador ejecuto una vez `bash lanzar_v2.sh diagnostico-c10-60m.json ADQV3-D60 10`, con `CF_TIPO_EJECUCION=verificacion_dirigida` y `CF_CONTROL_TIEMPO_C10_DIR` apuntando al control registrado. Cierre unico: `bash cerrar_v2.sh V2-ADQV3-D60-20261207T040636Z`.

El [programa](../../../../programas/diagnostico-c10-60m.json) se identifica por SHA-256 `3b33964d2e9b5541a79a3e8ca30387bcbebf52a16fc229f53c94b3c77eaccfc7`. El plan previo fijaba generacion 1796616960..1796620560 (3600 s), captura hasta 1796620680, sin repeticion. Los instantes UTC corresponden al 7-dic; en Lima son las 23 h del 6-dic.

| Intervalo | Inicio UTC | Fin UTC | Duracion |
|---|---|---|---|
| Generacion prevista | 04:16:00 | 05:16:00 | 3600 s |
| Generador real, primer perfil a entorno final | 04:16:06.412896 | 04:26:35.786308 | 629.373412 s |
| Archivador, manifiesto | 04:07:38.569987 | 04:26:50.361785 | 1151.791798 s |
| Paquetes conservados | epoch 1796616426.987178 | epoch 1796617602.952238 | 1175.965060 s |

El inicio del proceso lanzador del generador fue 04:16:06.281642; la primera orden de perfil, usada para duracion, 04:16:06.412896. Se distinguen estas marcas. El manifiesto del archivador dice `hasta_planificado_epoch=0.0`: se conserva, sin corregirlo a posteriori; el plan efectivo del lanzador esta en su propio registro. Los brackets y tiempos de cada consulta permiten recalcular intervalos reales; la espera tras timeout hace que las consultas DC1 6 y 7 ya no esten exactamente a 4 s respecto del plan.

## Causa exacta del veto

Tanda prevista 1796617560 (04:26:00 UTC), DC1, indices base cero:

- i=5: `timed out`, sin respuesta ni bracket final registrado. No se reconstruye.
- i=6: respuesta con leap=3, stratum=0 y refid literal `RATE`; la cola TX entrega la peticion de i=5, no la de i=6. Su TX antecede al bracket inicial de i=6; el retardo calculado alcanza 4800.803611 ms. El validador conserva y rechaza protocolo invalido, TX no asociado, orden local y retardo invalidos. No se reasigna artificialmente esa marca.
- i=7: `timed out`, sin respuesta ni bracket final registrado. No hay consulta i=8: se detuvo al acabar esta tanda; no se adquirieron tandas posteriores.

Las consultas Sensor1 de esa tanda fueron validas. El auditor conserva denominador ocho y marca `dc1:consulta_invalida` e `identidad_ntp_no_uniforme`, con estado `indeterminado` y retorno 3. Los procesos de sonda devolvieron 0 al completar sus archivos, lo que no equivale a ocho consultas validas; la puerta del auditor rechazo el contenido. Todas las consultas publicadas: 224 (14 x 2 x 8), 221 integras y tres rechazadas. Ninguna adquisicion completa se clasifico como incierta. Los vigilantes continuos tienen 1678 lecturas por equipo y comparaciones conformes sobre el intervalo efectivamente observado.

**No fue un veto por bracket mayor de 50 us, por ocho pares menores de 0.25 ms ni por ausencia de cotas fisicas.** Fue perdida de evidencia y protocolo/asociacion TX invalidos. `RATE` es el dato observado; no se atribuye una causa de infraestructura ni se demuestra un salto fisico a partir de esos registros. No se cambia la sonda para tolerarlo ni se repite.

## Secuencia de parada (UTC)

| Componente/evento | Instante | Evidencia |
|---|---|---|
| Supervisor registra tanda no conforme y fallo | 04:26:34.068039 | temporal.json, control/fallo.json |
| Controlador cancela; retorno de cancelacion | 04:26:34.628185 | ejecucion.json, cancelacion-final |
| Generador recibe interrupcion `secuencia_detenida` | 04:26:35.081319 | supervisor-generador.jsonl |
| Los seis perfiles finalizan con codigo 3 | 04:26:35.701992..35.702342 | supervisor-generador.jsonl |
| Generador confirma fin | 04:26:35.804332 | supervisor-generador.jsonl |
| Orden de parada del archivador retorna | 04:26:36.402554 | archivador-parada.json |
| Vigia detecta control fallido | 04:26:39.243037 | vigia.jsonl |
| Vigia escribe invalidacion | 04:26:39.243222 | invalidaciones.jsonl |
| Vigia registra su orden de parada | 04:26:39.671597 | vigia.jsonl |
| Archivador termina | 04:26:50.361785 | manifiesto-archivador.json |
| Cierre formal termina con rc=1 | 04:34:42.210 | cierre.jsonl |
| Verificacion final termina con rc=0 | 04:34:49.098192 | parada-final-integrada.json |

La primera orden efectiva fue del controlador, al leer el fallo del supervisor. El vigia actuo despues del fin del generador. Su mensaje `vigilante_sin_progreso` aparece despues de la parada de los vigilantes y no es la causa primaria; el mismo evento enlaza el fallo original de la tanda. La invalidacion retrospectiva registrada abarca epochs 1796617585.0659..1796617599.2408116, sin reinterpretarla como instante de deteccion.

## Resultado y C10 calculable

263 transacciones conciliadas, todas `correcto`, dentro de T1 (0..720 s). P1=36, P2=95, P3=6, P4=68, P5=14, P6=44. T2..T5: cero. [Filas y tramos](conteos-entradas.json). Generador y archivador `incompleta`; cero huecos PCAP/EVE y cero EVE corruptas segun manifiesto, 234 ficheros PCAP. Cierre: conciliar, cobertura, fronteras, extraer, verificar, calidad_copias, calidad_dns, calidad_extremo, metadatos y calidad_sonda, todos rc=0; el dictamen sigue siendo fallo porque completar el analisis no aprueba la ejecucion.

C1 falla por generacion incompleta; C8 por captura incompleta; C10 por mediana aparente de cobertura 0.016794 s >0.005 s (263 transacciones). Ademas, los 86 intercambios DNS comprobados (172 diferencias) no cubren el primer cuarto de la captura: primer par epoch 1796616967.14043, frente a captura 1796616458.569987..1796617610.361785. La mediana DNS descriptiva es 0.000454 s, pero **no satisface la puerta de cobertura temporal y no se usa para aprobar C10**. La sincronizacion NTP inicial/final figura conforme; no elimina estos incumplimientos. No se deduce un desfase fisico certificado de una mediana aparente.

El dictamen agrega generador incompleto, archivador incompleto, vigia paro, supervision con invalidacion, C1, C8 y C10. Calidad/espejo/referencias/transferencias/analisis constan completos o conformes en los resultados intermedios. Los requisitos de 49 h siguen pendientes aparte; no se ejecutaron para resolverlos.

La [tabla historica 420 a 419](../adopcion-v3-2026-12-06/dns-420-a-419.json) permanece intacta: una sonda preflight `v2ctl` fuera del generador explica el intercambio restante. No corresponde a los 86 intercambios de este nuevo intento y no se mezcla con ellos.

## Alcance publico y originales privados

[Reproduccion y limites](REPRODUCCION.md), [indice de evidencia](INDICE.md), [manifiesto SHA-256](SHA256.json). El paquete permite recalcular la decision temporal, C10 desde entradas intermedias, conteos y motivos del dictamen desde resumenes. No equivale a reproducir todo el cierre desde PCAP/EVE. Los originales, las respuestas completas de servicios y los payloads permanecen privados; se especifican las comprobaciones dependientes de ellos. No se afirma verificacion independiente integral de esas partes.
