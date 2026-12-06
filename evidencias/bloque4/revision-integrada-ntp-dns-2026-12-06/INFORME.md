# Revisión integrada NTP y DNS, para revisión

No adoptada ni desplegada. No se repite la hora ni se inician 49 h. El ID V2-ARRANQUE-D60-20261206T031336Z, sus originales y su dictamen no_aprobada quedan intactos. Base publicada: 0cacb9d86fa8a1e5fec319ce9960157d4318e5ce. Esta entrega sustituye para revisión el contrato sintético aislado; no modifica retrospectivamente esa propuesta ni sus resultados.

## Requisitos separados y trazabilidad

| Ámbito | Requisito y decisión | Observación o fuente que lo sustenta |
|---|---|---|
| Integridad de captura | PCAP/referencias/EVE íntegros, cobertura, pérdida, huecos, reinicios, almacenamiento y exclusión V1; generador/archivador y cierre con sus manifiestos. Se mantienen guardas y controles existentes. NTP incierto no equivale por sí solo a captura perdida. | Revisión pospiloto, §§2–3 y aceptación; preparación §programa; solicitud actual del revisor, puntos 1 y 3. |
| C10 formal | NTP inicial/final de los cuatro equipos, DNS comprobado con referencia independiente, ≥30 transacciones y cobertura de cuartos, mediana absoluta aparente ≤5 ms; para 49 h se exige en cada uno de 14 bloques de 3,5 h. No corrige PCAP restando un offset estimado. | Atribución prospectiva §1; revisar_criterios.py y sus regresiones vigentes; solicitud actual, puntos 1 y 3. |
| Observación temporal | Conservar exactamente ocho posiciones programadas por equipo/tanda, bytes NTP y marcas asociadas, triples/brackets y comparaciones; verificar protocolo, orden, fuente común, procesos y cobertura. Incertidumbre de adquisición puede conservarse como observación íntegra sin cota física. | Control temporal 30-nov para integridad de ocho; solicitud actual, puntos 3 y 4. Cambio prospectivo explícito respecto del veto de adquisición insuficiente de v2, no reinterpretación de históricos. |
| Atribución causal física | Necesita cotas justificadas de marcado, variación relativa durante consulta/transporte, relación RAW/WALL y contribución del servidor/camino. Sin ellas no se calcula intervalo físico ni causa. | Atribución prospectiva §2 y solicitud actual, puntos 1 y 3; crítica previa a trasladar 100 ppm. |
| Resolución exploratoria | <0,25 ms surgió para intentar discriminar el desplazamiento observado de ~0,7 ms; no es C10 ni requisito universal para conservar captura/observaciones. | Preparación diagnóstica, párrafo «objetivo <0,25 ms»; solicitud actual, punto 2. |

Fuentes: [revisión pospiloto](../../../docs/BLOQUE4-REVISION-POSPILOTO-2026-11-30.md), [preparación](../../../docs/BLOQUE4-PREPARACION-DIAGNOSTICO-C10-2026-11-30.md), [control temporal](../../../docs/BLOQUE4-C10-CONTROL-TEMPORAL-2026-11-30.md), [atribución](../../../docs/BLOQUE4-ATRIBUCION-C10-PROSPECTIVA-2026-12-02.md). «Solicitud actual» identifica los puntos numerados del encargo de revisión del 6-dic-2026, no una observación histórica inventada del revisor.

## Retirada de la puerta de ocho pares <0,25 ms

La propuesta anterior extendía sin fundamento suficiente el objetivo exploratorio a cada uno de ocho emparejamientos por índice. Se retira como requisito de la versión integrada. No tiene una derivación metrológica ni estadística que lo haga necesario para completar captura o C10. Tampoco se reduce el denominador ni se elige el par más favorable para aprobar.

Se conservan ocho consultas programadas e íntegras por equipo. Es una decisión de completitud y comparabilidad con el plan existente, no una confianza estadística garantizada. Todos los pares observados dentro de la separación histórica de 20 ms se informan; su número y anchura algebraica no son puertas de integridad. Sin cotas físicas se publica intervalo_fisico_ns=null e incertidumbre=no_acotada_fisicamente. Los extremos de las diferencias NTP son diferencias algebraicas observadas, NO intervalos certificados de offset.

## Procedimiento mínimo suficiente propuesto

Mantener programa de 3600 s, seis perfiles, semillas/configuración propias de una futura ejecución, márgenes 150 s antes/120 s después y guarda E1=230 s; cinco tramos de 720 s para informar tendencia, sin convertirlos en bloques formales de 49 h. Preflight efectivo de captura y fuentes, tres tandas frescas de ocho consultas cada 4 s, seguidas de tandas cada 60 s durante la hora, incluido extremo final. No cambiar plazos: inicio del supervisor <3 s; procesos de sonda 40 s; cobertura, controles de progreso y cierre de vigilantes existentes.

El nuevo nombre explícito es diagnostico_adquisicion_v3. Nunca es el valor por defecto. Usa el vigilante observacion_intervalos_v2 sin cambiar sus reglas ni límites. La sonda conserva y valida petición/respuesta, origen/puerto, versión/modo, LI/stratum/KoD, originate, marcas servidor/kernel, asociación del paquete TX, flags de truncamiento y orden/retardo. Guarda las ocho consultas aun si alguna falla. Un bracket amplio con datos íntegros no se descarta: se conserva el residual y la incertidumbre física desconocida se propaga como no acotada. No se agrega 100 ppm ni 1000 ppm como supuesto físico de la sonda.

Rechazo: pérdida o ilegibilidad, protocolo inválido, asociación TX ausente, orden imposible, denominador incompleto/duplicado, identidad no acreditada/cambio, exceso operativo demostrado de la comparación interna, proceso muerto, vigilancia insuficiente o plazo vencido. La decisión de conservar el veto por exceso operativo demostrado de 50 µs mantiene la política previa de detección; no lo renombra salto físico. Las comparaciones entre consultas se conservan con sus intervalos RAW/residuales; el vigilante continuo conserva su puerta propia de observación. No hay reintentos de consulta para buscar aprobación ni cambio de límites.

El supervisor ejecuta realmente inicialización→tres tandas→serie/preflight→61 tandas de hora→serie final→fin.json. Control temporal relee y recalcula las tandas del modo nuevo; el vigía consume el resultado e invalida/ordena parar si falla. Los preparadores de continuidad/manifiesto reconocen el nuevo modo, pero el generador de anclas físicas rechaza intervalos ausentes. El cierre formal y C10 permanecen separados y sin cambios de umbral. Completar adquisición puede coexistir con atribución indeterminada; no implica dictamen global aprobado.

Esto es suficiente para intentar completar una hora de **captura y observación diagnóstica**, no para garantizar que no ocurra un fallo ni para certificar la causa del desfase. Adoptar este alcance exige revisión; esta entrega no activa el modo ni autoriza una ejecución.

## Cotas externas: cuáles, cómo obtenerlas y límites mientras falten

| Cota | Obtención que requeriría justificación independiente | Lo que no puede concluirse sin ella |
|---|---|---|
| Error/posición de TX_SCHED y RX_SOFTWARE, asociación y timestamp de captura | Caracterización con referencia de tiempo trazable y puntos hardware/captura comunes; resolución y errores de drivers, colas y reloj documentados. No basta RTT mínimo ni una muestra favorable. | Offset físico absoluto y separación de latencia de marcado frente a camino. |
| Variación relativa servidor–cliente durante cada consulta | Disciplina/configuración y medición de reloj contra referencia común trazable, límites de slew/steps y deriva con cobertura del intervalo; alcance y excepciones declarados. | Combinar desigualdades en instantes distintos en un intervalo físico finito. |
| Variación hasta el ancla y entre anclas/equipos | Misma caracterización con cobertura temporal de ambos equipos y servidor; límite justificado de transporte, no interpolación por conveniencia. | Restar offsets de consultas no simultáneas y trasladar una atribución a cada DNS. |
| Conversión RAW/WALL y continuidad física | Relación de tasas y discontinuidades sustentada por configuración/metrología independiente; los brackets solo encierran la lectura, no prueban una tasa máxima. | Convertir anchura RAW a error WALL certificado o demostrar ausencia física de saltos. |
| Camino y marcado por separado | Marcas hardware en puntos definidos/calibrados o instrumentación que acote ambos componentes. | Separar camino de marcado, aun con offset relativo acotado. |

No se afirma que esas cotas estén disponibles. Sus valores permanecen desconocidos/null; no se rellenan con fixtures sintéticos. No se necesitan para calcular el C10 aparente con sus evidencias formales, pero sí para una atribución física acotada. Identidad de daemon/CARP y concordancia observacional no las sustituyen.

## Verificación y alcance real

[test_diagnostico_integrado.py](../../../tests/test_diagnostico_integrado.py) usa sonda, auditor, supervisor, serie, controlador y vigía reales. Solo sustituye sockets/adquisición, reloj, procesos y consultas remotas; recorre 64 tandas con 8 consultas por equipo, incertidumbre, errores y pérdida de evidencia. Verifica parada por el vigía, dictamen global no aprobado ante fallo y rechazo de anclas físicas sin cota. Las regresiones de C10 y cierre formal verifican sus reglas existentes; no se ejecuta el orquestador remoto de cierre ni un generador real.

La comprobación de paquetes y sus límites están en [DNS.md](DNS.md). [REPRODUCCION.md](REPRODUCCION.md) y [INDICE.md](INDICE.md) fijan entradas y comandos. Los resultados son offline; no demuestran latencias reales de parada ni calibración física del laboratorio.
