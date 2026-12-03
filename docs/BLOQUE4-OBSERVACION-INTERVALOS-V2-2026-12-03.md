# Observación por intervalos v2: implementación offline, 3-dic-2026

Estado: implementada y probada en el repositorio; **no desplegada ni medida en el laboratorio**. Este registro es de desarrollo offline, no un registro previo de una futura ejecución. Conserva los protocolos históricos, C10 y todos los dictámenes anteriores. La autorización actual no incluye nuevas tandas ni horas.

## Contrato y estados

Selección explícita `--regla observacion_intervalos_v2`; se conservan `historica_025`, `prospectiva_v1` y el vigilante `historica`, con sus valores predeterminados. El modo nuevo requiere `CF_ADQUIRENTE_RELOJ=nativo` en el orquestador y `--adquirente nativo` en el vigilante. Sin biblioteca/adquisición explícita, falla; no hay fallback Python.

El motor [observacion_intervalos.py](../operacion/observacion_intervalos.py) conserva cada triple entero `RAW_antes, REALTIME, RAW_despues` en ns; no reconstruye extremos ausentes ni resta sobrecargas. B=RAW_despues−RAW_antes. B>50000 ns sigue siendo `lectura_insuficiente_50us`. Para dos filas originales consecutivas: L=a_j−b_i, U=b_j−a_i, W=w_j−w_i; residual [W−U,W−L]. Se comprueba el intervalo de desviación media con productos enteros, sin redondear para aprobar. No son intervalos de confianza ni cotas físicas del reloj.

| Condición | Estado y efecto |
| --- | --- |
| Triple íntegro, B≤50000 ns | Lectura válida; aún necesita comparación y cobertura. |
| B>50000 ns, comparación entrante íntegramente dentro de ±100 ppm y U≤1,2 s | Conserva insuficiencia estricta de lectura, índices y dependencias. `pendiente` hasta la siguiente muestra ordinaria. |
| Ambas aristas compatibles | `observacion_completa_con_incidencias` al cubrir todo el intervalo; jamás «sin lecturas insuficientes». |
| Intervalo que cruza ±100 ppm | `insuficiente`, parada. No escoger el extremo favorable. |
| Intervalo enteramente fuera de ±100 ppm o REALTIME no creciente con RAW creciente | `fallo`, parada; exceso operativo/no monotonía observada, **no atribución automática de salto físico**. |
| Triple ilegible, hueco >1,2 s, RAW no creciente, cambio de host, extremo ausente, cierre ausente | Insuficiencia o fallo de identidad; nunca conformidad. No conectar sobre la ausencia. |
| Fallo junto con insuficiencia | Prevalece fallo y se conservan ambos motivos. |

`comparacion_entrante`, `lecturas_insuficientes`, `dependencias`, `resuelve_siguiente_de` e índices identifican los dos lados de cada lectura lenta. «Resuelve» significa que se obtuvo la comparación, no que sea satisfactoria: su estado se conserva. Incidencias consecutivas no se sustituyen por mínimos ni se descartan. Primera lectura lenta no permite completar su arista anterior. Al extremo final solo se permite una siguiente muestra ordinaria; si queda una dependencia pendiente, el cierre es insuficiente. El resumen terminal es obligatorio en los cierres; el auditor reproduce también todos los estados intermedios. Metadatos falsificados, datos posteriores al cierre, truncado o sustitución observados invalidan la evidencia.

## Propagación y plazos

Vigilante → auditor incremental → supervisor/controlador → Vigía conservan estados estructurados. La sonda mantiene ocho muestras, respuesta/TX/RX reales y sus límites previos; no se relajan sus insuficiencias. En v2 el dictamen de continuidad de las tandas se clasifica desde campos numéricos, no por palabras de un mensaje. La auditoría histórica de 0,25 ms se conserva por separado.

Mientras una arista está pendiente, `ok` del controlador solo permite **seguir observando** dentro del plazo, con `permiso=solo_observar` y `conforme_observacional=false`. No autoriza iniciar generación en el preflight. El preflight exige las tres tandas completas, identidad, cobertura y demás condiciones. Las insuficiencias persistentes nunca se borran por una muestra posterior.

Plazos existentes: muestreo 1 s, máximo de arista 1,2 s, frescura recibida 3 s, tolerancia de marca futura 2 s, tanda 40 s. El vigilante usa además plazo monotónico y registra vencimiento; supervisor consulta durante espera (≤0,5 s) y durante sonda v2 (≤0,2 s). Vigía conserva su periodo operativo de 10 s y las operaciones SSH con timeout 20 s. **1,2 s no es una garantía de parada física remota**: hay planificación, transporte y tiempo de comando. Las pruebas con reloj/ejecutor simulado verifican decisiones y orden de parada, no esa latencia real. La futura validación debe registrar primera detección, petición, confirmación y tráfico residual. Si no se confirma parada, el estado permanece no verificado y se usa el procedimiento de intervención existente.

Se añade un margen de vigilancia de cierre hasta `hasta+36 s` solo en v2: la comprobación final de identidad espera `hasta+34 s`; el anterior +32 terminaba antes. No amplía generación ni relaja los límites. Una muestra final lenta puede necesitar la siguiente muestra ordinaria, ya limitada por el vigilante. El intervalo exigido por la serie sigue cubriendo hasta +32.

El consumidor [anotar_observacion_dns.py](../operacion/anotar_observacion_dns.py) vincula todas las transacciones DNS a sus aristas, por marcas originales **del mismo host**, sin corregir tiempos. Conserva ID, entidad disponible, perfil y bloque observado; marcas/cobertura ausentes quedan indeterminadas y no se eliminan filas. No convierte esa asociación en simultaneidad física. Es un producto diagnóstico adicional, no entrada que cambie C10. El preparador causal sigue indeterminado sin cotas justificadas, aun con observación completa.

## Pruebas y recursos offline

[Suite final](../evidencias/bloque4/observacion-intervalos-v2-2026-12-03/suite-cierre-publico.txt): **479 passed, 12 skipped, 68 subtests passed**, véase duración en el registro final. Las 12 omitidas corresponden al entorno Windows; no se presentan como integración Linux real. 30 pruebas nuevas cubren extremos 50000/50001 ns, ±100 ppm, 1,2 s, lecturas consecutivas/aisladas, ambigüedad, ausencia, error, proceso muerto, truncado, escritura, plazos, fallo junto a insuficiencia, propagación, cierre y consumidor DNS. Los comandos operativos de orquestación se ejecutan con procesos/SSH simulados, no con el laboratorio. Se conservan también las pasadas anteriores y sus salidas completas.

[Resultados y hashes de las 16 series](../evidencias/bloque4/observacion-intervalos-v2-2026-12-03/resultados-sinteticos.json). Cada caso tiene Sensor1 y DC1 sintéticos. La variante de fallo conserva deliberadamente el resto de la secuencia para probar el auditor: **no simula autorización de seguir capturando tras un fallo real**.

| Secuencia sintética | Lecturas ambos hosts | MB archivos | Evaluación/escritura s | Replay s | Sensor / DC1 |
| --- | ---: | ---: | ---: | ---: | --- |
| 1h-fallo | 7202 | 5.55 | 0.111 | 0.240 | fallo / observacion_completa_con_incidencias |
| 1h-hueco | 7201 | 5.58 | 0.113 | 0.277 | observacion_completa_con_incidencias / insuficiente |
| 1h-lentas | 7202 | 5.55 | 0.115 | 0.228 | observacion_completa_con_incidencias / observacion_completa_con_incidencias |
| 1h-limpio | 7202 | 5.55 | 0.084 | 0.182 | observacion_completa / observacion_completa |
| 49h-fallo | 352802 | 278.03 | 7.910 | 16.469 | fallo / observacion_completa_con_incidencias |
| 49h-hueco | 352801 | 279.44 | 5.830 | 12.488 | observacion_completa_con_incidencias / insuficiente |
| 49h-lentas | 352802 | 278.03 | 5.253 | 12.415 | observacion_completa_con_incidencias / observacion_completa_con_incidencias |
| 49h-limpio | 352802 | 277.39 | 5.128 | 12.988 | observacion_completa / observacion_completa |

Total 1 135 121 028 bytes conservados localmente; se publican generador, hashes y resultados para reproducirlos sin archivos privados. Máximo pico de memoria del proceso 23 695 360 bytes (~22,6 MiB) en este equipo Windows/Python 3.14. Se mide `PeakWorkingSetSize` en bytes mediante [GetProcessMemoryInfo](https://learn.microsoft.com/en-us/windows/win32/api/psapi/ns-psapi-process_memory_counters); es pico acumulado del proceso, incluye intérprete, no delta de fase ni memoria de hijos. En Linux el script usa `getrusage(SELF)` con conversión KiB→bytes. CPU con `process_time`; pared con `perf_counter`; escritura incluye serialización/hash, replay incluye lectura/evaluación. No incluye fsync, captura, SSH, ABI Linux ni carga del hipervisor. La consulta incremental sin novedades se mide aparte, sin releer todo el archivo. Motor/lector usan estado acotado; el consumidor DNS de cierre construye un índice en memoria y no queda certificado para el volumen definitivo.

Estos tiempos son observaciones técnicas, no nuevos umbrales de aprobación. La secuencia 49 h tiene 176401 posiciones por host (salvo hueco intencional); no se esperaron 49 h reales. El orquestador de diagnóstico sigue limitado a una hora; la preparación del lanzador de 49 h continúa pendiente.

## Compatibilidad y límites

[Compatibilidad histórica](../evidencias/bloque4/observacion-intervalos-v2-2026-12-03/compatibilidad-historica.json): `revisar_criterios.py`, sonda y ambos programas conservan exactamente su contenido Git. C10 permanece ≤5 ms, con la misma población, suficiencia y precedencia. La [reproducción anterior](../evidencias/bloque4/observacion-intervalos-v2-2026-12-03/reproduccion-historica.txt) mantiene no_aprobada, generación 0 y atribución indeterminada. No se versionan dictámenes nuevos de ejecuciones históricas.

El lector detecta truncados/sustituciones observados; no promete detectar en tiempo real una modificación anterior en el mismo inode seguida de append que ocurra entre consultas. El cierre reproduce el archivo completo y conserva hashes. No existe garantía contra saltos y retornos entre muestras ni atribución causal. Cotas físicas desconocidas siguen null.

## Plan real propuesto, no ejecutado ni desplegado

Recomiendo **comprobación técnica acotada de 600 s sin generadores + tres tandas frescas + una hora integrada**, cada etapa con parada al primer fallo/insuficiencia y sin repetición automática. Una hora adicional en vacío no demostraría estabilidad con carga ni de 49 h; añadirla ahora alargaría una observación del mismo tipo sin cubrir el riesgo principal. Los 600 s permiten verificar ABI nativa en ambos hosts, persistencia, llegada periódica, reloj de planificación, cierre y costes Linux; las tres tandas y la hora integrada cubren transporte NTP, identidad y carga concurrente. Es una propuesta para aprobación posterior, no una garantía de viabilidad ni autorización heredada para ejecutar ahora.

1. Antes de desplegar: revisar este informe. Después de autorizar, respaldar coordinadamente bastión/Sensor1/DC1 y manifiestos, comprobar hashes/ABI y dependencias; preservar C10, biblioteca/sonda revisadas y modo histórico para reversión. V2 parado, sin cambiar relojes, prioridades o recursos. No encender Clientes para la fase sin generadores.
2. Registrar **antes de medir** ID único, commit, hashes por equipo, modo, parámetros fijos, intervalo UTC efectivo y plan. Separar ese registro de muestras/manifiestos posteriores. Cotas causales no justificadas null.
3. Para cada vigilante, iniciar antes de DESDE y ejecutar `python3 vigilar_reloj_c10.py --hasta-epoch HASTA ARCHIVO --adquirente nativo --regla observacion_intervalos_v2 --desde-epoch DESDE`, con HASTA−DESDE=600 (sintaxis contrastada mediante `--help` offline). Conservar también stderr, recibos del bastión, uso de CPU/memoria fuera del bracket y los cierres. Auditoría independiente de ambos archivos; cualquier ausencia impide aprobar. No inyectar saltos físicos en el laboratorio.
4. Tras revisión/autorización del plan, las tres tandas usarían `CF_ADQUIRENTE_RELOJ=nativo python3 operacion/ejecutar_tres_tandas_ntp.py DIRECTORIO_NUEVO --t0 T0 --modo vip_mismo_reloj --regla observacion_intervalos_v2`. Exigir ocho muestras por host/tanda, identidad y CARP estables, TX/RX y adquisición nativa íntegros, observación completa (con incidencias explícitas si corresponde), eventos e instantáneas; ninguna dependencia pendiente. 0,25 ms se informa históricamente, no se convierte en puerta v2.
5. Hora integrada: preflight efectivo completo, exclusión V1, PCAP/EVE/referencias, espacio y programa revisado; supervisor con `--regla observacion_intervalos_v2 --modo vip_mismo_reloj --referencia 10.10.60.1` y fechas preregistradas. Cierre independiente: captura, comparación, C10 y causalidad. Ejecutar el consumidor DNS con control, calidad DNS, programa, lanzamiento y ambos vigilantes; publicar todas las filas, motivos, intervalos y hashes. Registrar también latencia real de parada si ocurre un aborto; si no ocurre, esa latencia no queda medida.
6. Reversión delimitada ante defecto: detener V2 y restaurar únicamente archivos respaldados de esta entrega, verificar hashes; conservar la ejecución fallida bajo su protocolo original. Nunca cambiar modo/umbrales durante una ejecución ni recalificar el intento anterior.

Aceptación real: mismos límites/estados documentados, extremos y cierre íntegros, identidad constante, sin faltas obligatorias ni fallo, dependencias resueltas y evidencia reproducible. Las lecturas lentas no se ocultan. Ninguna aceptación certifica continuidad física, causalidad, cumplimiento C10 o requisitos longitudinales de 49 h. Los originales privados anteriores permanecen intactos; no se necesitan para reproducir las pruebas sintéticas publicadas. No se consultó de nuevo el laboratorio: no se afirma una comprobación reciente de parada ni un cambio en el estado de Clientes/V1.
