# Revisión posterior a V4-a: anclas, C10 y capacidad

**Alcance.** Análisis en solo lectura del único piloto `V2-PILOTO-20261129T204311Z`, su [extracto saneado publicado](https://github.com/marksato13/inv-cyberflow-v2/releases/tag/piloto-v4a-2026-11-29), programas congelados y medidas actuales de capacidad. El dictamen histórico `piloto_final: aprobado` y sus criterios permanecen íntegros. No se ejecutó tráfico, piloto adicional ni captura de 49 h. Los programas conservan SHA-256 `21bf149d…03245` (piloto) y `3fc7b033…016652c` (49 h).

## 1. Posiciones posibles frente a filas y actividad

`programas/auditar_anclas.py` enumera **posiciones posibles** cada 10 s para diez fases del reloj. Cuenta E1 de 230 s y los cruces de nivel, pero no sabe cuándo habrá tráfico. `extraer_v2.py` incorpora una IP al aparecer su primera observación, emite **filas de ceros durante pausas** y corta sus filas después de la última observación de esa IP. Corrijo así la frase anterior «solo emite filas con actividad»: era imprecisa. `ventanas_meta.csv` registra las filas reales, E1, cruce, paquete/evento y transacción. Las pausas programadas son inactividad legítima y **no excluyen**. Esta distinción explica que haya ventanas útiles sin paquetes ni transacciones y que falten filas al inicio o al final. Ninguna ventana se inventó para esta auditoría.

La [auditoría estructurada](../evidencias/bloque4/piloto-integrado-2026-11-29/auditoria-anclas-pospiloto.json) reproduce **8** combinaciones bajo el mínimo de posiciones estáticas y **7** sin transacción en ventana útil: son **14** combinaciones distintas porque J7-B2/P6 reducido está en ambos grupos. `E1` es el número de filas emitidas que se excluyeron por guarda; «útiles» elimina exclusiones y cruces de nivel; «tx útil» cuenta filas útiles con al menos una transacción.

| Combinación bajo mínimo | Posibles → emitidas / E1 / útiles / tx útil | Explicación comprobada |
|---|---:|---|
| J1-B1/P3 base | 49 → 46 / 0 / 46 / 6 | La primera transacción P3 comenzó en t=257,275 s y la primera fila fue t=265,404 s; las tres posiciones iniciales posteriores a E1 no tenían observación previa de P3. Hubo 12 transacciones en el bloque. |
| J7-B2/P1 reducido | 30 → 52 / 23 / 28 / 4 | N017 aporta 13 útiles; N019 aporta 15. Tras la última transacción en t=10 051,992 s, las filas cesan en t=10 055,408 s y faltan dos posiciones finales. |
| J7-B2/P2 base | 17 → 13 / 0 / 12 / 5 | Una fila cruza nivel; 34 transacciones ocurrieron en N018, pero la última en t=9 844,297 s. La última fila es t=9 845,405 s, antes de acabar el nivel en 9 900 s. |
| J7-B2/P2 reducido | 30 → 36 / 23 / 13 / 1 | Las 13 útiles son de N017. N019 no tiene transacciones ni filas: la última actividad P2 fue en N018. De las 19 transacciones de N017, tres ventanas con transacción quedaron bajo E1. |
| J7-B2/P3 reducido | 30 → 41 / 23 / 17 / 1 | N017 aporta 13 útiles y N019 solo cuatro. En N019 hubo dos transacciones alrededor de t=9 940,97 s y la última fila terminó t=9 945,404 s. Una fila cruza nivel. |
| J7-B2/P5 reducido | 30 → 40 / 23 / 16 / 3 | N017 aporta 13 útiles y N019 tres. Las dos transacciones finales fueron en t=9 930,33 s; la última fila acabó t=9 935,403 s. Una fila cruza nivel. |
| J7-B2/P6 base | 17 → 6 / 0 / 5 / 3 | Las 14 transacciones N018 terminaron en t=9 770,571 s; última fila t=9 775,402 s, mientras el nivel continúa hasta 9 900 s. Las cinco posiciones ON útiles **sí** cumplen el mínimo ON de esta combinación. |
| J7-B2/P6 reducido | 30 → 36 / 23 / 13 / 0 | N017 tiene ocho transacciones, la última t=9 576,402 s dentro de E1; las trece filas útiles son posteriores y no contienen transacción. En N019 no hay filas ni transacciones: al iniciar el ON en t=9 900 s, la espera de 93,630 s se cortó a los 60 s; siguieron 120 s OFF hasta el fin. Solo **1 ON útil frente a 6 posibles**. |

| Combinación sin tx útil | Filas útiles / tx iniciadas en combinación | Por qué no hay transacción en ellas |
|---|---:|---|
| J2-B2/P3 base | 49 / 8 | Las ocho comenzaron t=2 221,539–2 362,470 s, dentro de E1 del bloque (fin de guarda t=2 390 s). Las 49 filas posteriores son de ceros. |
| J6-B1/P2 reducido | 30 / 2 | Ambas comenzaron t≈7 252,32 s dentro de E1; N012 no inició ninguna. Hay actividad de paquetes residual, pero ninguna transacción en ventana útil. |
| J6-B1/P3 base | 17 / 0 | N011 (7 560–7 740 s) cae en la pausa larga de P3: transacción previa t=7 189,666 s y siguiente t=8 620,239 s. Las 17 filas son de ceros. |
| J6-B1/P3 reducido | 30 / 0 | N010 y N012 quedan en el mismo intervalo sin transacciones P3; E1 excluye 23 filas emitidas del arranque de bloque. Las 30 útiles son de ceros. |
| J6-B2/P3 base | 17 / 0 | N013 (8 280–8 460 s) también precede a la siguiente transacción P3, t=8 620,239 s; 17 filas de ceros. |
| J7-B2/P3 base | 17 / 0 | N018 (9 720–9 900 s) está entre la última P3 de N017 (t=9 459,237 s) y la siguiente de N019 (t=9 940,972 s); 17 filas de ceros. |
| J7-B2/P6 reducido | 13 / 8 | Las ocho de N017 ocurren antes de que E1 deje ventanas útiles con transacción; N019 queda sin actividad por la espera ON recortada y OFF final, como arriba. |

**Relevancia para 49 h.** La [auditoría estática del programa definitivo](../evidencias/bloque4/piloto-integrado-2026-11-29/auditoria-anclas-49h-estatica.json) tiene 114 combinaciones y mínimo 51 posiciones posibles, P6 ON mínimo 18; los casos largos arriba crecen a 1 055–1 237 posiciones y J7-B2 reducido a 1 180. Sin embargo, J7-B2 base conserva tres fases cortas de 180 s y solo 51 posiciones posibles. Las pausas P3 y la actividad final P2/P6 pueden producir filas de ceros o truncar el final también en la ejecución larga. La auditoría estática demuestra **oportunidad temporal**, no ventanas emitidas ni transacciones observadas. Se verificarán con `ventanas_meta.csv` y registros del generador en la futura captura; no se declaran cubiertas de antemano.

## 2. C10 por los 14 bloques abreviados

El [recálculo estructurado](../evidencias/bloque4/piloto-integrado-2026-11-29/c10-bloques-piloto.json) usa los mismos 1 435 intercambios DNS comprobados/2 870 pares válidos del evaluador, PCAP independiente de DC1, el intervalo de captura y `t0` real. Agrupa por instante de **consulta DC1** en `[t0+inicio_s, t0+fin_s)` y toma la mediana de valores absolutos de consulta y respuesta juntas, igual que la rama por bloque de `desfase_dc1_ejecucion()`. No hubo pares inválidos. Todos los bloques tienen ≥30 transacciones y consultas en su primer y último cuarto. Un [contraste independiente con la rama larga del evaluador](../evidencias/bloque4/piloto-integrado-2026-11-29/c10-comparacion-evaluador.json), activada **solo en memoria**, coincidió en los 14 bloques sin escribir el dictamen original.

| Bloque | Transacciones | Mediana absoluta DC1–Sensor1 (ms) | Diagnóstico respecto de 5 ms |
|---|---:|---:|---|
| J1-B1 | 111 | **5,298** | Por encima |
| J1-B2 | 92 | **5,199** | Por encima |
| J2-B1 | 152 | **5,134** | Por encima |
| J2-B2 | 158 | **5,038** | Por encima |
| J3-B1 | 135 | 4,982 | Dentro |
| J3-B2 | 142 | 4,962 | Dentro |
| J4-B1 | 115 | 4,944 | Dentro |
| J4-B2 | 129 | 4,948 | Dentro |
| J5-B1 | 93 | 4,932 | Dentro |
| J5-B2 | 99 | 4,877 | Dentro |
| J6-B1 | 53 | 4,764 | Dentro |
| J6-B2 | 40 | 4,749 | Dentro |
| J7-B1 | 52 | 4,655 | Dentro |
| J7-B2 | 64 | 4,596 | Dentro |

La mediana global del **piloto** sigue siendo **4,906 ms**, C10 verdadero bajo el criterio aplicable a `piloto_final`; ninguna fila ni dictamen original se cambió. Entre J1-B1 y J7-B2 las medianas de consulta firmada pasan de −5,022 a −4,331 ms, y las de respuesta de −5,390 a −4,676 ms: se desplazan **+0,691 y +0,715 ms**. La separación respuesta menos consulta cambia solo de −0,369 a −0,345 ms. Esto apunta a un componente compartido por ambas mediciones, sin identificar si es reloj o camino de captura.

El [contraste de relojes conservados](../evidencias/bloque4/piloto-integrado-2026-11-29/c10-variacion-relojes.json) registra Sensor1 sincronizado con `10.10.60.1`, offset informado de −189 µs al inicio y −36 µs al fin; DC1 sincronizado con `a.ntp.br`, hora del sistema 1 139,179 µs lenta al inicio y 978,034 µs lenta al fin. Los cambios informados por cada herramienta son 153 y 161 µs, respectivamente. Son métricas de implementaciones distintas y **dos instantáneas no simultáneas**: no se pueden restar para obtener un desfase relativo de los PCAP ni describen la trayectoria entre extremos. Tampoco establecen una causa de los ~0,7 ms observados. El desfase C10 es **aparente** e incorpora reloj y latencia de los puntos de captura; no se corrige restando un offset supuesto. Hace falta medir ambos componentes durante una prueba dirigida.

En **49 h** el criterio vigente exige, por cada uno de los 14 bloques de 3,5 h, ≥30 transacciones DNS comprobadas, cobertura del primer y último cuarto, NTP inicial/final y mediana absoluta DC1–Sensor1 ≤5 ms. El evaluador conserva tanto un fallo demostrado como cualquier insuficiencia. Los cuatro bloques abreviados por encima de 5 ms **no invalidan retrospectivamente** el piloto, pero muestran un riesgo real de fallo por bloque si se reprodujera la misma condición temporal. Un promedio global conforme no bastará para la captura definitiva.

## 3. Capacidad por equipo y sensibilidad

La [lectura de solo lectura](../evidencias/bloque4/piloto-integrado-2026-11-29/capacidad-equipos-pospiloto.txt) de `2026-11-30T05:26:39Z` midió **113 867 849 728 B libres en Sensor1**, **10 061 393 920 B en srv-dmz** y **35 033 346 048 B en DC1**. En srv-dmz solo hay un volumen de datos local montado en `/`; no apareció otro disco de datos. Los originales del piloto se conservaron. La [sensibilidad reproducible](../evidencias/bloque4/piloto-integrado-2026-11-29/sensibilidad-presupuesto-revisada.json) cuenta bytes por minuto UTC: Sensor1 desde `volumen.jsonl`; srv-dmz desde el PCAP saneado que conserva marcas y longitudes del original; DC1 suma PCAP y JSONL. Cada fuente concilia con su tamaño. En DC1 el total final **1 520 916 B** supera por **203 B** la última lectura del vigía (1 520 713 B): son exactamente la línea JSONL `evento: fin`, de 203 B, escrita al cerrar. Se incluye en la cota y no es pérdida. Máximos observados: PCAP Sensor1 **15 433 999 B/min**, EVE **326 660 B/min**, srv-dmz **5 504 090 B/min**, DC1 **19 969 B/min**.

| Equipo y escenario de 49 h | Requerido con margen y reserva | Libre medido | Holgura |
|---|---:|---:|---:|
| Sensor1, proyección previa por P95/media y patrones | 61 323 636 278 B | 113 867 849 728 B | +52 544 213 450 B |
| Sensor1, **máximo de cada patrón** sostenido | 78 492 850 069 B | 113 867 849 728 B | +35 374 999 659 B |
| Sensor1, **máximo global** sostenido | 98 728 847 279 B | 113 867 849 728 B | +15 139 002 449 B |
| srv-dmz, máximo de cada patrón sostenido | **14 111 073 387 B** | 10 061 393 920 B | **−4 049 679 467 B** |
| srv-dmz, máximo global sostenido | **21 258 491 257 B** | 10 061 393 920 B | **−11 197 097 337 B** |
| DC1, máximo global sostenido | 1 073 498 402 B | 35 033 346 048 B | +33 959 847 646 B |

Se incluyen los **2 940 minutos** efectivos y 270 s de márgenes, 25 % de variación y reservas. Sensor1 añade fuente y copia EVE, PCAP sin comprimir, copias de referencias, registros, **15 GB de temporales del cierre** y **4 GB de reserva**; srv-dmz y DC1 conservan al menos **1 GB de reserva local**. Repetir el minuto máximo 49 h es una prueba de sensibilidad deliberadamente severa, no una estimación de tráfico medio. Aun con el máximo ponderado por patrón, **srv-dmz no cabe**. Antes de autorizar 49 h se necesita almacenamiento **local**: al menos 11,20 GB netos adicionales para superar el caso global con la reserva actual; se recomienda ampliar su disco en **16 GiB** y verificar `df`, LVM/ext4, hash de la referencia conservada y nueva holgura. No se propone transferir la referencia por el cortafuegos durante la captura. La capacidad de los tres equipos debe volver a medirse en el preflight del intervalo real.

La [relectura final de solo lectura](../evidencias/bloque4/piloto-integrado-2026-11-29/capacidad-revalidacion-final.txt) a las 05:46:32 UTC confirmó 113 856 626 688 B libres en Sensor1, 10 061 316 096 B en srv-dmz y 35 034 664 960 B en DC1. Frente al máximo global sostenido, las holguras serían +15 127 779 409 B, **−11 197 175 161 B** y +33 961 166 558 B, respectivamente. La conclusión no cambió; la EVE fuente conservó inodo `1966371`.

El cálculo inicial `sensibilidad-presupuesto.json` (solo máximo global) se conserva. La revisión `sensibilidad-presupuesto-revisada.json` añadió máximos **por patrón**, que ya muestran el déficit de srv-dmz, sin reemplazar ni reescribir el primer resultado.

## Conclusión y siguiente prueba dirigida propuesta

Quedaron demostrados el dictamen formal aprobado del piloto, las 14 medianas diagnósticas C10, la causa de las discrepancias de anclas entre **posiciones posibles** y **filas/actividad reales**, y la falta de capacidad local de srv-dmz bajo los máximos observados. La corrección inmediata es **documental** para la explicación del extractor; no se detectó una razón para cambiar sus criterios o cargas. Antes de decidir las 49 h hacen falta la ampliación local de srv-dmz y una medición temporal que separe reloj y camino de captura. La cobertura de anclas y transacciones de las 49 h se comprobará en esa ejecución: el cálculo estático no la certifica.

**Prueba dirigida propuesta, aún sin ejecutar:** 60 min de tráfico legítimo representativo de los seis perfiles, con ID propio y programa técnico derivado de las primeras condiciones del definitivo, sin repetir los 14 bloques del piloto ni alterar `captura-49h.json`. Incluiría los márgenes y guardas vigentes, PCAP Sensor1 y DC1, referencia srv-dmz, stats y sondeo SPAN. Se dividiría en cinco tramos contiguos de 12 min para observar el descenso inicial. Cada minuto se guardarían los estados `timesyncd`/`chrony` **y una estimación de ambos relojes frente a la misma referencia NTP alcanzable, con RTT e incertidumbre**; la disponibilidad de esa consulta se comprobaría antes del tráfico, sin cambiar la sincronización configurada. Así se contrastaría la serie de offset relativo con las medianas de consulta y respuesta; si la incertidumbre impide separar reloj de camino de captura, la causa seguirá indeterminada.

**Aceptación de esta prueba técnica:** ≥30 DNS comprobadas con pares y cobertura de primer/último cuarto en cada tramo, mediana absoluta ≤5 ms en cada tramo y en total, cero descartes/huecos/reinicios, y estimación común de reloj con incertidumbre documentada menor de 0,25 ms para poder interpretar el desplazamiento de ~0,7 ms. La exigencia por tramo es una puerta **diagnóstica**, no un cambio del C10 formal de 49 h, que continúa por bloque de 3,5 h. Si falla o queda indeterminada, conservar el intento, localizar la causa y plantear la corrección antes de otra ejecución con nuevo ID. Superarla no certifica los 14 bloques futuros; C10 se volverá a medir por bloque durante las 49 h. Esta propuesta **requiere revisión y autorización** antes de generar tráfico y antes debe resolverse la capacidad local de srv-dmz.

## Actualización posterior, sin modificar esta revisión histórica

La [preparación documentada](BLOQUE4-PREPARACION-DIAGNOSTICO-C10-2026-11-30.md)
registra la ampliación ya instalada de srv-dmz a 36 GiB, la integridad de su
referencia y holgura positiva bajo ambas sensibilidades. Publica además el
programa de 60 min, el registro por intervalos/entidad y un preflight NTP
común que **no alcanza todavía** la resolución diagnóstica de 0,25 ms. Las
carencias de espacio de la tabla anterior son la lectura previa conservada.
El piloto, su dictamen y el programa de 49 h permanecen intactos. No se
ejecutó la prueba dirigida ni las 49 h.
