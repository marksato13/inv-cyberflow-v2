# Resolución de la medición temporal preparatoria de C10

**Alcance:** sondas NTP de diagnóstico, sin generación ni captura V2. No se repitió el piloto `V2-PILOTO-20261129T204311Z`, no se ejecutó la prueba dirigida de 60 minutos y no comenzaron las 49 h. Su dictamen y sus originales permanecen intactos. Los [JSON originales y reevaluaciones](../evidencias/bloque4/ntp-c10-preparacion-2026-11-30/) son evidencia técnica separada del conjunto de investigación.

## Método y hallazgos

La primera referencia común `10.10.60.1`, medida con marcas de usuario, tenía cota mínima de red conjunta **0,454 ms** (antecedente conservado en el [protocolo](BLOQUE4-PREPARACION-DIAGNOSTICO-C10-2026-11-30.md)). Se probó `10.10.10.1`, referencia NTP común de estrato 2 alcanzable por ambos equipos. La sonda [sondar_ntp_kernel.py](../operacion/sondar_ntp_kernel.py) usa `SO_TIMESTAMPING`: `TX_SCHED` para salida y `RX_SOFTWARE` para recepción; no ajusta relojes ni servicios. Descarta KoD, respuestas no coincidentes, saltos locales durante una consulta y retardo inválido. Se eligió `TX_SCHED` porque los intentos con `TX_SOFTWARE` no entregaron marca de envío en estos invitados. La sonda [RX solamente](../operacion/sondar_ntp_rx_kernel.py) y el [control de socket](../operacion/probar_socket_timestamping.py) quedan publicados para explicar la depuración.

Cada equipo aporta un intervalo conservador de offset respecto de la misma referencia. El [evaluador](../operacion/evaluar_ntp_comun.py) suma las semianchuras de ambos intervalos y, si sus puntos medios difieren, una cota de **2 × 1 000 ppm × separación**: 1 000 ppm por *cada* reloj en sentidos opuestos. El [auditor](../operacion/auditar_ntp_kernel.py) compara `CLOCK_REALTIME` con `CLOCK_MONOTONIC_RAW` entre muestras válidas; verifica que el cambio observado no exceda 1 000 ppm. Esta cota es una hipótesis operativa conservadora, no una garantía del servidor NTP ni de intervalos futuros. Los sondeos de ráfaga por sí solos tampoco prueban continuidad entre ráfagas. El estado `precision_condicionada` significa únicamente que una tanda local tuvo muestras íntegras, continuidad local observada y cota calculada <0,25 ms. `puerta_intervalo` permanece `pendiente`. **Una tanda no aprueba la prueba de 60 minutos.**

| Intento UTC 30-nov | Referencia, cadencia | Sensor1/DC1 válidas | Incertidumbre total revisada | Resultado de esa tanda |
|---|---|---:|---:|---|
| 13, 07:29 | `10.10.10.1`, 12 a 1,1 s | 12/12, 12/12 | 0,220943 ms | Condicional favorable |
| 14, 07:30 | `10.10.10.1`, 12 a 1,1 s | 8/12, 7/12 | 0,238985 ms | **No pasa:** muestras faltantes |
| 15, 07:31 | `10.10.10.1`, 6 a 1,1 s | 6/6, 6/6 | 0,305280 ms | **No pasa:** precisión |
| 16, 07:32 | `10.10.10.1`, 8 a 4 s | 8/8, 8/8 | 0,196561 ms | Condicional favorable |
| 17, 07:34 | `10.10.10.1`, 8 a 4 s | 8/8, 8/8 | 0,268010 ms | **No pasa:** precisión |

Los intentos 1–11 (errores de marca, timeouts y controles de referencias), el 12 (cota 0,228759 ms **supeditada a una continuidad introducida manualmente que aún no se había registrado**) y las primeras evaluaciones 13–17 se conservan sin sustitución. El intento a `10.10.60.1` con marcas del kernel dio 0,262856 ms; una consulta directa Sensor1→DC1 no recibió respuesta. El intento 14 incluyó timeouts/respuestas inválidas; no se infiere que todo fallo sea limitación de tasa del servidor. Las reevaluaciones `kernel-auditoria-revision-intento*.json` añaden la deriva de ambos relojes sin editar los JSON originales. La [guía reproducible](../evidencias/bloque4/ntp-c10-preparacion-2026-11-30/REPRODUCCION.md) da los comandos y el manifiesto de hashes.

Las [pruebas dirigidas](../evidencias/bloque4/ntp-c10-preparacion-2026-11-30/ntp-tests-resumen.json) pasaron 4/4 y la [suite completa](../evidencias/bloque4/ntp-c10-preparacion-2026-11-30/suite-resumen.json) 388 pruebas y 53 subpruebas (77,67 s); se conservan sus resultados por caso. La [comprobación de parada](../evidencias/bloque4/ntp-c10-preparacion-2026-11-30/parado-despues-sondas.jsonl) dio `parado:si`, cero fallos, con V1 permanente activo.

## Decisión preparatoria

**La puerta temporal sigue sin pasar de forma repetible.** Dos tandas favorables no justifican certificar <0,25 ms durante 60 minutos, especialmente con las tandas 14, 15 y 17 fallidas. El impedimento concreto es la variabilidad de retardo de las rutas/servicio NTP común y, para el intervalo futuro, la falta de supervisión continua de continuidad local y de la referencia. No se ejecutará la prueba dirigida bajo estas condiciones. Para una siguiente revisión se necesita una referencia común con rutas y marcas cuya cota completa sea <0,25 ms en tandas repetidas y durante todo el intervalo, registrar continuidad entre tandas y verificar disponibilidad sin respuestas faltantes. Una referencia directa o marcas de hardware podrían reducir la cota; aún no están instaladas ni verificadas. El programa técnico de 60 minutos, sus semillas, los cinco tramos y el objetivo diagnóstico se mantienen sin cambios.

**C10 formal permanece igual:** mediana absoluta ≤5 ms, ≥30 DNS y cobertura de cuartos en cada uno de los 14 bloques de 3,5 h de la captura definitiva. Las cinco medianas de la prueba propuesta serían solo diagnóstico por tramos. Las cuatro medianas abreviadas >5 ms y el dictamen global aprobado del único piloto no se recalculan ni se ocultan.
