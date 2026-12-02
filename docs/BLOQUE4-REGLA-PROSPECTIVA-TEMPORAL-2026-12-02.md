# B4: regla operativa prospectiva, versión 1

**Estado al redactar la versión 1:** código y procedimiento preparados en repositorio, aún sin desplegar. La [ejecución posterior](BLOQUE4-TANDAS-PROSPECTIVAS-2026-12-02.md) se desplegó y terminó **NO APTA**. Este texto conserva [C10 formal](../operacion/revisar_criterios.py), el piloto y todos los intentos NTP con sus dictámenes originales; no autoriza otra medición, la hora, otro piloto ni 49 h.

## Decisión única para nuevas tandas y la hora

La nueva regla `temporal-prospectiva-v1` **sustituye prospectivamente**, solo para decidir si la comparación temporal está operativamente lista para la hora diagnóstica, la condición numérica de incertidumbre **<0,25 ms**. No cambia esa puerta en los intentos ya ejecutados: sus `estado_tanda=no_pasa` y sus archivos se conservan. Tampoco sustituye C10 ≤5 ms, ni crea otra puerta numérica (`<0,35 ms` sigue siendo una meta exploratoria, sin efecto en el control). Cada nueva salida conserva `estado_puerta_025_original` para mostrar qué habría dicho la puerta anterior, pero la decisión operativa se registra por separado.

**Apta para diagnóstico** exige, conjuntamente: un único `ntpd` y reloj de A para VIP60 y VIP10, A MASTER/B BACKUP, fuente Sensor1→`10.10.60.1` y DC1→`10.10.10.1`, ocho muestras íntegras por host en cada una de tres tandas T0/T0+60/T0+120, al menos un par a ≤20 ms, un intervalo relativo finito recalculable y su incertidumbre total registrada, stratum/refid estables, vigilancia local y de VIP continua, instantáneas y logs CARP/ntpd íntegros sin cambios ni ajustes. La separación de 20 ms y los límites de vigilancia son los ya publicados para esta adquisición; no son afirmaciones de precisión de reloj. El ancho del intervalo se publica **sin umbral de aprobación**. Si falta una lectura, identidad, referencia o cobertura, la puerta queda indeterminada y **no** autoriza generar tráfico. Un salto, cambio de identidad/CARP/fuente, evento ntpd, proceso muerto o alerta demostrado da `no_apta` y detiene. Un fallo demostrado prevalece aunque otra parte sea insuficiente; ambas causas quedan registradas. No se repite una tanda fallida para elegir una favorable.

La [regla](../operacion/regla_temporal_prospectiva.py) se aplica en [tres tandas](../operacion/ejecutar_tres_tandas_ntp.py) y en el [supervisor de la hora](../operacion/ejecutar_supervision_c10.py); [control_temporal_c10.py](../operacion/control_temporal_c10.py) hace que el lanzador y el vigía paren/invalide ante la misma evidencia. El modo por defecto `historica_025` permanece disponible y sin reetiquetar. Una puerta apta permite **considerar**, tras revisión y autorización separada, la hora de 60 minutos. Antes de generar tráfico durante esa hora deben aprobarse de nuevo sus tres tandas de preflight efectivo y el preflight V2 normal: la condición temporal depende del instante. Durante la hora se repite la comparación cada minuto y se vigilan ambos clientes y ambas VIP; cualquier fallo o insuficiencia detiene o invalida. La prueba de captura sigue exigiendo sus propios PCAP, EVE, DNS y controles de integridad. La aptitud temporal por sí sola no declara captura correcta, C10 conforme ni causa del desfase.

**Después de la hora**, se conservan incluso las muestras de una ejecución abortada. Se evalúan por separado: (a) integridad/cobertura de captura y referencias, según V4-a y el programa de 60 min; (b) intervalos de comparación temporal y continuidad; (c) el C10 aplicable a esa ejecución, **sin cambiar su código ni las marcas DNS**; y (d) atribución causal exploratoria, solo si sus cotas y anclas alcanzan cada DNS. Una atribución indeterminada limita la conclusión a desfase aparente y comparación temporal observada; no se traduce en fallo de captura ni en conformidad. La hora no certifica los 14 bloques ni la continuidad de 49 h. El paso a 49 h requiere revisión y autorización aparte.

## Fijación anterior y fuentes posteriores

La [plantilla](../programas/atribucion-c10-fijacion.template.json) contiene `null`: **no hay cotas de laboratorio acreditadas por este commit**. Antes de medir, completar cada valor que pueda justificarse, su fundamento y la ruta del documento/registro de soporte. [El constructor](../operacion/construir_atribucion_c10.py) guarda su hash, el del programa y el de este protocolo con `fijado_epoch`; no permite usar un valor sin fuente. Si una cota sigue desconocida, se deja `null` y la atribución posterior se emite `atribucion_indeterminada`. Su acción `registrar` crea `registro-previo.json` con el hash de la fijación; se conserva y se anota ese hash en el preflight del bastión **antes** del inicio. El constructor posterior exige ambos instantes ordenados y hashes coincidentes. Un campo de fecha y un hash calculados después no prueban por sí solos la precedencia: el registro operativo anterior al tráfico también debe revisarse. El código y la fijación se revisan/despliegan con hashes antes del preflight; este documento no ordena ese despliegue.

| Cota predefinida | Procedencia exigida; aún no acreditada | Uso |
| --- | --- | --- |
| `u_aparente_q_ms`, `u_aparente_r_ms` | Resolución/representación de las marcas en PCAP y JSONL de DC1/Sensor1, redondeo de lectura y límite de asociación por ID; contrastar la misma transacción con originales. No tomar la semianchura de la sonda NTP ni corregir recorrido. | Expandir `DC1−Sensor1` de consulta/respuesta. |
| `u_t_s` | Cota del emparejamiento entre `mitad_local_epoch` de la sonda y la marca DNS en el **mismo reloj DC1**, incluyendo bracket de lectura y posibles ajustes; los vigilantes solo acreditan ausencia de saltos observados. | Acotar tiempo de búsqueda de anclas. |
| `u_posicion_s` | Cota de la diferencia entre la marca del generador y `lanzamiento.real.generador_inicio_epoch` del bastión, incluidos offset relativo, resolución y deriva durante la hora. No se presupone que ambos relojes coincidan. | Asignar bloque, nivel y cuarto sin cruzar fronteras. |
| `deriva_relativa_max_ppm` | Cota física o calibración independiente válida **entre** anclas para ambos relojes, con vigencia y condiciones declaradas. Los umbrales de alerta 100/1000 ppm de los vigilantes no son por sí mismos esa prueba. | Expansión conservadora de anclas NTP. |
| `max_gap_anclas_s` | Frecuencia de las tandas prevista y peor separación entre los pares elegidos, fijada antes; el límite del evaluador prospectivo es ≤60 s. Si la elección real deja huecos mayores, esos DNS quedan indeterminados y no se amplía retrospectivamente. | Cobertura máxima de interpolación. |

Los **datos posteriores** son `tanda-*-sensor.json`, `tanda-*-dc1.json`, auditorías, vigilantes, identidad/CARP, eventos, instantáneas, `calidad-contraste-dns.json`, `generador/programa.json`, `lanzamiento.json` y manifiestos de captura. Se conservan con hash y sin seleccionar filas por resultado. [crear_manifiesto_anclas_c10.py](../operacion/crear_manifiesto_anclas_c10.py) enumera **todas** las tandas programadas desde `control.json`, incluyendo preflight; una ausente deja el manifiesto indeterminado. [preparar_anclas_atribucion_c10.py](../operacion/preparar_anclas_atribucion_c10.py) usa el par realmente elegido y conserva el estado de la puerta original. [preparar_continuidad_atribucion_c10.py](../operacion/preparar_continuidad_atribucion_c10.py) deriva `continuidad.json` de los tres vigilantes, el control, el resumen y los logs originales de eventos: una fuente ilegible o ausente produce indeterminación, y un evento demostrado prevalece. Esa continuidad observada **no constituye** por sí sola una cota física de deriva. El constructor exige coincidencia de hashes de programa, protocolo y soportes de cotas, fijación anterior al inicio real, PCAP DC1 V2 y todas las filas DNS de la ejecución. Deriva perfil de la fila, nivel/bloque del programa y la posición, destino DNS programado y condición P6 ON solo para transacciones realmente emitidas. Una fila sin bloque o nivel inequívoco no se descarta: la salida es indeterminada. El [evaluador de atribución](../operacion/evaluar_atribucion_c10.py) sigue separado del dictamen formal.

## Procedimiento preparado para una ejecución **posteriormente autorizada**

En el bastión, desde la raíz del mismo commit desplegado, con rutas nuevas para cada ID:

```bash
# ANTES: editar una copia de la plantilla con cotas justificadas y fuentes originales accesibles.
python3 operacion/construir_atribucion_c10.py fijar \
  /ruta/plantilla-completada.json programas/diagnostico-c10-60m.json \
  docs/BLOQUE4-REGLA-PROSPECTIVA-TEMPORAL-2026-12-02.md /ruta/ID/fijacion.json
python3 operacion/construir_atribucion_c10.py registrar \
  /ruta/ID/fijacion.json /ruta/ID/registro-previo.json
# Registrar SHA-256 de registro-previo.json, fijacion.json, programa, protocolo y código
# en el preflight del bastión antes de la ejecución; comprobar parada y preflight.
# Una comprobación técnica de tres tandas, si se autoriza por separado:
python3 operacion/ejecutar_tres_tandas_ntp.py /ruta/ID/tres-tandas \
  --t0 T0_UTC_EPOCH --modo vip_mismo_reloj --regla prospectiva_v1
# Tras revisión y autorización expresa de la hora, el supervisor hace tres tandas frescas
# antes de habilitar el tráfico mediante control_temporal_c10:
python3 operacion/ejecutar_supervision_c10.py /ruta/ID/hora-control \
  --desde-epoch INICIO_UTC_EPOCH --hasta-epoch FIN_UTC_EPOCH \
  --preflight-desde-epoch PREFLIGHT_UTC_EPOCH \
  --referencia 10.10.60.1 --modo vip_mismo_reloj --regla prospectiva_v1
# En otra terminal, solo con preflight aprobado y autorización de la hora:
CF_TIPO_EJECUCION=verificacion_dirigida CF_CONTROL_TIEMPO_C10_DIR=/ruta/ID/hora-control \
  bash operacion/lanzar_v2.sh diagnostico-c10-60m.json D60 GB_NECESARIOS
```

El lanzador crea el ID real `V2-D60-...`; vincularlo al directorio de control y a la fijación antes de analizar los resultados. El supervisor y el lanzador tienen que coordinar `INICIO`, `FIN=INICIO+3600` y el margen de preflight publicado; `control.json` debe reflejar el intervalo efectivo antes de generar. La comprobación global, hashes remotos, CARP, espacio, SPAN, EVE y servidores siguen en el preflight V2. **No ejecutar** esos comandos con este corte: faltan autorización, revisión y cotas de laboratorio para la atribución.

Tras una hora válida o abortada, generar `anclas.json` con el manifiesto de **todas** sus tandas y derivar `continuidad.json` de las vigilancias y logs; conservar el contraste DNS y el programa originales. Luego:

```bash
python3 operacion/crear_manifiesto_anclas_c10.py /ruta/ID/hora-control /ruta/ID/tandas-manifiesto.json
python3 operacion/preparar_anclas_atribucion_c10.py /ruta/ID/tandas-manifiesto.json /ruta/ID/anclas.json
python3 operacion/preparar_continuidad_atribucion_c10.py \
  /ruta/ID/hora-control/control.json /ruta/ID/hora-control/vigilante-sensor.jsonl \
  /ruta/ID/hora-control/vigilante-dc1.jsonl /ruta/ID/hora-control/vigilante-vips.jsonl \
  /ruta/ID/hora-control/eventos-evaluados-hora.json \
  /ruta/ID/hora-control/eventos-hora-fin-delta.json /ruta/ID/continuidad.json
python3 operacion/construir_atribucion_c10.py construir \
  /ruta/ID/fijacion.json /ruta/ID/registro-previo.json \
  /ruta/ID/calidad-contraste-dns.json \
  /ruta/ID/programa.json /ruta/ID/lanzamiento.json /ruta/ID/anclas.json \
  /ruta/ID/continuidad.json docs/BLOQUE4-REGLA-PROSPECTIVA-TEMPORAL-2026-12-02.md \
  /ruta/ID/entrada-atribucion.json
# Solo si la entrada tiene tipo=prospectiva y todos los soportes están revisados:
python3 operacion/evaluar_atribucion_c10.py /ruta/ID/entrada-atribucion.json \
  /ruta/ID/resultado-atribucion.json
```

Los comandos de construcción salen con código 3 y dejan el motivo si falta una cota/fuente; no se pasa esa salida indeterminada al evaluador. `anclas.json` y `continuidad.json` son **posteriores**; no forman parte de la fijación previa. Los originales privados se conservan y se publican derivados saneados con hashes. Ningún resultado de este procedimiento altera los dictámenes históricos.

# Anexo posterior: vigilante de reloj, propuesta no desplegada

El [diagnóstico del bracket de 67 107 ns](BLOQUE4-VIGILANTE-LECTURA-2026-12-02.md) distingue adquisición insuficiente de discontinuidad temporal demostrada mediante el intervalo de las dos lecturas `CLOCK_MONOTONIC_RAW` que rodean `CLOCK_REALTIME`. La propuesta añade extremos RAW y estado explícito a cada fila futura; conserva 50 µs, 1,2 s, 100 ppm y aborto sin reintentos. El auditor de continuidad usa la misma comparación. Ninguna fila lenta se descarta, ningún hueco aprueba y una discontinuidad demostrada prevalece. **No se desplegó ni se ejecutó otra comprobación**; la serie del 2-dic permanece **NO APTA**. Este anexo no cambia C10 ni la puerta histórica de 0,25 ms.
