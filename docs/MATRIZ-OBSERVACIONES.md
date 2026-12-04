# Matriz: cambios de V2 frente a las observaciones de los revisores

> **Estado vigente tras V4-a:** ver la [matriz B1–B4 del piloto](MATRIZ-B1-B4-V4A-2026-11-30.md)
> y la actualización al final de esta página. Las filas originales conservan
> sus estados históricos y códigos R1.x/R2.x; ninguna observación completa se
> declara atendida solo por el piloto.

Los identificadores siguen el orden de los puntos de `comment-review-481.docx`: el revisor 1 tiene 7 y el revisor 2 tiene 5. Coinciden con la hoja «Revisores» del plan.

**Ninguna observación queda cerrada con esta preparación.** Una observación solo se cierra cuando la prueba nueva se ejecuta, se analiza y se responde en la carta.

| Observación | Cambio o artefacto de V2 | Estado |
|---|---|---|
| **R1.1** Evaluación independiente; cronología de α, detector y reglas | Particiones fijadas antes de capturar (24/9/9, en los programas); congelado antes de E1–E3 (PROTOCOLO §2 y §9) | Diseño hecho; captura pendiente |
| **R1.2** Conciliar totales, exclusiones y clases de entidades | Recuento de las 45 IP de V1 con fichero y denominador (ACLARACIONES §2.6); población V2 = seis perfiles con inventario y reglas; fuga de `--excluir` demostrada y filtro por paquete previsto (PROTOCOLO §7) | Parcial: falta la extracción V2. Exclusiones separadas en guardas planificadas e incidentes, sin porcentaje (`BLOQUE1-POLITICA-CALIDAD.md` §6). Las 23 ventanas E3 de P2 eran un defecto de la cobertura en conexiones persistentes, corregido: 0 E3 por incidente en VD4 (REVISION-3 §2) |
| **R1.3** Etiquetas independientes de los episodios | Registro por transacción del tráfico legítimo, con identificadores (base para etiquetar desde los registros, no desde el detector) | Solo la parte legítima; ataques pendientes |
| **R1.4** Mismos plazos; durante y después | UTC + reloj monotónico, márgenes del archivador y desfases medidos (PROTOCOLO §6 y §8) | Preparado |
| **R1.5** FPR sin redondeo e incertidumbre | Bloques de 3 h con semillas como unidad de remuestreo posible | Pendiente (análisis) |
| **R1.6** Reproducibilidad: esquema, entorno, parámetros, scripts | Repositorio V2: programas con sha256, semillas, procedencia por fichero, manifiestos, comandos exactos; hallazgo del espejo que afecta a la reconstrucción | Parcial: espejo corregido (PENDIENTES #12). Bloque 1 con copias, extremo y DNS reproducibles desde una descarga limpia del repositorio y del release (`BLOQUE1-REVISION-2-2026-11-26.md` §1 y §10); PCAP de DC1 y extracto de rx_dropped publicados; pérdida de gestión localizada en el switch y acotada por la precisión de las lecturas, con la causa interna pendiente (§9; REVISION-3 §6). 3.ª revisión: las entradas de VD2–VD4 reproducían en el portátil, pero **no llegaron a publicarse**, porque `.gitignore` las excluía (corregido en la 4.ª). 4.ª revisión (`BLOQUE1-REVISION-4-2026-11-26.md`): entradas de texto de VD2, VD3, VD4 y VD6 en `entradas-r4/` y PCAP/EVE de Sensor1, srv-dmz y DC1 filtrados al tráfico experimental en la release `bloque1-r4-2026-11-26`, con manifiesto SHA-256. Se reproducen **desde un clon limpio** (intentos 2 y 3 en `C:\r4` y `C:\r5`; el 1.º falló por rutas largas en Windows y se conserva): (A) el dictamen desde los resultados intermedios, con criterios y los ocho casos, y (B) cobertura, extremo, DNS, copias y extracción desde los PCAP/EVE, y P2 45/45. Sin revisión independiente: los campos del anillo completo y la pérdida de gestión. Requisitos del dictamen por tipo de ejecución (`verificacion_dirigida` / `piloto_final` / `captura_definitiva`); VD6 aprobada solo como verificación dirigida. 5.ª revisión (`BLOQUE1-REVISION-5-2026-11-26.md`): Suricata `kernel_drops` sí se mide (EVE dedicada; `stats.log` omite los ceros), con stats originales y procedencia publicadas en `suricata-r5/`; matriz final del Bloque 1 (§5). 6.ª revisión (`BLOQUE1-REVISION-6-2026-11-26.md`): el Δ de Suricata exige un periodo acotado por muestras de la EVE completa (`suricata-r6/`), C9 de Suricata ya no depende de C7, se documenta qué valores publicados deciden el dictamen con traza privada (no verificados de forma independiente) y las dependencias de las pruebas (pytest); los cuatro dictámenes reproducen sin cambios desde `C:\r6`. 7.ª revisión (`BLOQUE1-REVISION-7-2026-11-26.md`): Suricata por intervalos (la pérdida atribuible al periodo es fallo aunque falte evidencia; la no localizada queda sin decidir), continuidad exige `uptime`, paso de cierre comprobado en pruebas y en Sensor1; dictámenes sin cambios desde `C:\r7`. Sin cerrar: T1–E3 `no_aprobada` con el criterio nuevo; deduplicación, relojes, rotación y supervisión prolongada (bloques 3–4) |
| **R1.7** Definir la transacción fallida por perfil | Clases `ok` / `error_intencional` / `variacion_servidor` / `fallo_inesperado`, con lo esperado frente a lo observado; continuidad ≠ ausencia de errores ≠ éxito (ACLARACIONES §2.4) | Implementado y comprobado en T1 y T2. Los eventos DNS sin transacción son sondas del preflight, ahora registradas e identificadas por ejecución, clave completa e instante; las sondas se hacen antes del periodo útil (margen 240 s) y el preflight se registra aparte de la generación (`BLOQUE1-REVISION-2-2026-11-26.md` §2–§4). La consulta de T1 de las 06:25:16 queda incierta |
| **R2.1** Aporte del IF en datos intactos | Captura nueva y desarrollo separado | Pendiente |
| **R2.2** Todos los episodios como denominador | Reglas de interrupción y repetición fijadas antes de capturar (PROTOCOLO §8) | Reglas fijadas; episodios pendientes |
| **R2.3** Controles con la respuesta desactivada | Motor V1 en sombra comprobado; aislamiento de V1 | Pendiente (campaña B) |
| **R2.4** Posicionamiento frente a [11] y [26] | — | Pendiente (manuscrito) |
| **R2.5** Variación por perfil y periodo, carga legítima, deriva | Siete jornadas con patrones distintos (habitual, énfasis, pulsos, reducida), con fase y bloque en cada transacción | Diseño hecho; captura pendiente |
| **ED.3** Publicar el código | Este repositorio público; capturas privadas con hashes | En curso |

## Actualización de preparación B1–B4 (28-nov-2026)

La tabla anterior conserva el historial de las revisiones, incluidas sus cifras antiguas de 42 h, 24/9/9 y bloques de 3 h. La **configuración vigente** es la de 49 h, 28/10,5/10,5 y bloques de 3,5 h. En esta tabla «definido» describe el contrato, «prueba superada» una comprobación ejecutada y «pendiente» una verificación aún no hecha. Ninguna observación completa se declara atendida solo por esta preparación.

| Código y requisito relacionado | Configuración definida | Prueba superada y evidencia | Verificación pendiente / estado de la observación |
|---|---|---|---|
| R1.1: evaluación independiente y cronología | 14 bloques de 3,5 h, 28/10,5/10,5 h; congelado antes de las 18 h E1–E3; contrato B2 §7–§8 | Calendario y semillas contrastados con el Excel en `evidencias/bloque2/contraste-excel-programa.json`; prueba exacta de ventanas y resiembra en `pruebas-dirigidas-*` | No hay captura de 49 h, congelado ni evaluación nueva. **Parcial** |
| R1.2: población, exclusiones y totales | Seis IP, filtro por paquete, inventario y reglas de exclusión (`PROTOCOLO` §7, `BLOQUE1-POLITICA-CALIDAD`) | T1/T2 y VD2–VD6 dirigidos; reproducción integrada B1–B3 desde clon limpio en `evidencias/bloque1/rendimiento-b1-b3/` | Inventario y cadena de conteos de la captura definitiva; campos dependientes del anillo privado. **Parcial** |
| R1.3: etiquetas independientes | IDs de transacción y metadatos separados del detector (`CONTRATO-GENERADOR-49H` §9) | T1/T2: 682 intercambios auditados con programa y destino, `evidencias/bloque2/auditoria-t1-t2.json` | Etiquetas de episodios de ataque y auditoría independiente; aún no hay campañas. **Parcial** |
| R1.4: plazos durante y después | UTC y monotónico, márgenes de captura y cierre (`PROTOCOLO` §6, §8) | R8 comprobó el paso; B1–B3 y V4-b desplegada midieron EVE sintética de 49 h: 16,876 s, cuatro intentos 88,060 s, RSS 39 460 KiB, sin descartes concurrentes (`evidencias/bloque4/preparacion-2026-11-28/`) | Cierre completo V4-a, reloj de DC1 y plazos en piloto/49 h reales. **Parcial** |
| R1.5: FPR e incertidumbre | Bloques de 3,5 h como unidades temporales; evaluación E1–E3 separada | La duración/partición está validada en el programa (`evidencias/bloque2/contraste-excel-programa.json`) | FPR sin redondeo, intervalo de incertidumbre y decisión de remuestreo con datos nuevos. **Pendiente** |
| R1.6: reproducibilidad | Contrato, programas y semillas versionados; B3 y stats integrados; README con comandos | Clon limpio `da9c62a`: dictamen, paquetes, extracción y P2; Excel y T1/T2 en `evidencias/bloque2/`. `268083b` desplegado con respaldo y hash en tres equipos y DC1; V4-b sintética con manifiesto y salida verificables (`evidencias/bloque4/preparacion-2026-11-28/`) | Cierre completo V4-a, datos definitivos y reproducción de su evaluación; capacidad de almacenamiento. **Parcial** |
| R1.7: transacción fallida por perfil | `ok`, error intencional, variación histórica V1, fallo inesperado; v3 no sortea 500 (`PROTOCOLO` §5) | T1/T2: 84 y 598 `ok`, destinos/códigos/cuerpos validados (`auditoria-t1-t2.json`); servidor V3 probado (`pruebas-dirigidas-*`) | Comportamiento bajo piloto/carga larga y conciliación completa servidor/DC1. **Parcial** |
| R2.1: aporte del IF en datos intactos | Captura y desarrollo nuevos separados (`PROTOCOLO` §2) | Solo preparación de entradas y extractor reproducibles B1–B3 | Entrenamiento y ablación con datos nuevos. **Pendiente** |
| R2.2: todos los episodios en denominador | Reglas de interrupción y registro antes de capturar (`PROTOCOLO` §8) | T1/T2 y fallos de pruebas preparatorias conservados; `evidencias/bloque2/` y B1 R8 | Episodios de ataques, interrupciones y análisis del denominador. **Pendiente** |
| R2.3: controles sin respuesta | Aislamiento V1 y campaña B previstos | Solo comprobaciones de aislamiento/preflight de B1 | Campaña B y control con respuesta desactivada. **Pendiente** |
| R2.4: posicionamiento frente a [11] y [26] | No depende del calendario de captura | Ninguna prueba de esta preparación lo verifica | Redacción/comparación del manuscrito. **Pendiente** |
| R2.5: variación por perfil, periodo, carga y deriva | P1–P6, J1–J7, niveles reducido/base/aumentado, semillas por bloque (`CONTRATO-GENERADOR-49H`) | Excel/programa y ventanas exactas; T1/T2 con seis perfiles y tres niveles (`evidencias/bloque2/`); programa de 176 400 s validado en Clientes desplegado (`evidencias/bloque4/preparacion-2026-11-28/validacion-programa-desplegado.txt`) | Siete jornadas reales, piloto integrado, tasas por nivel, almacenamiento, deriva y estratos observados; no inferir variabilidad prolongada desde pruebas cortas. **Parcial** |

La preparación B4 se detalla en `BLOQUE4-PREPARACION-2026-11-28.md`. En R1.2 y R1.3 siguen pendientes los datos definitivos y las etiquetas de ataques; en R1.5 la inferencia estadística; en R1.7 el comportamiento de las transacciones bajo carga larga. R2.1–R2.4 siguen pendientes de campaña o manuscrito. La prueba sintética V4-b demuestra rendimiento y contadores concurrentes del paso de stats, no esos requisitos. El cierre V4-a y la capacidad para 49 h son condiciones preparatorias abiertas. Ningún código R1.x ni R2.x se marca atendido por esta revisión.

### Actualización B2/B4: interacción piloto–extractor, tiempo y almacenamiento

La tabla siguiente precisa el estado de las observaciones; conserva el alcance histórico de las filas anteriores. Detalle y entradas: `BLOQUE4-GUARDAS-ALMACENAMIENTO-2026-11-28.md` y `evidencias/bloque4/piloto-guardas-2026-11-28/`.

| Código | Configuración definida | Prueba y evidencia | Verificación pendiente / estado |
|---|---|---|---|
| R1.1 | Bloques definitivos, particiones y semillas intactos; piloto integrado 14 × 720 s | Contraste Excel B2; SHA de `captura-49h.json` intacto; auditoría E1 114/114 combinaciones | Congelado y evaluación de la nueva captura; **parcial** |
| R1.2 | Seis IP, metadatos por bloque y exclusión E1 de 230 s | Piloto anterior 0 anclas, nuevo ≥17 por combinación; `test_piloto_extraccion.py` 14/14 con generador | Conteos y exclusiones sobre PCAP/EVE reales; **parcial** |
| R1.3 | Etiquetas de transacción externas al detector | T1/T2 y perfiles P1–P6; B2 `auditoria-t1-t2.json` | Episodios de ataque y etiquetas finales; **parcial** |
| R1.4 | UTC/monotónico, cierre y C10 definidos | V4-b cuatro intentos detallados; dos medidas cruzadas DC1−Sensor1 −3,866/−3,965 ms | V4-a, medición al inicio/fin y deriva de 49 h; **parcial** |
| R1.5 | Particiones definitivas intactas | Excel y hash de 49 h; sin datos nuevos | FPR, incertidumbre y remuestreo; **pendiente** |
| R1.6 | Programas y auditoría reproducibles; disco y sistema raíz local ampliados a 180/176,95 GiB | JSON histórico y nuevo, pruebas 14/14, V4-b, hash de captura intacto; `c56d751` desplegado; log, tablas y postcheck de Sensor1: 117,04 GB libres y `parado: si` (`BLOQUE4-AMPLIACION-SENSOR1-2026-11-28.md`) | C12 real en V4-a, datos definitivos y reproducción de su evaluación; **parcial** |
| R1.7 | Respuestas y clases de P1–P6 definidas | T1/T2, pruebas de generador y servidor, auditoría de anclas por nivel | Tráfico real integrado y carga larga; **parcial** |
| R2.1 | Datos intactos y desarrollo separado | Extractor reproducible, sin entrenamiento nuevo | Captura, entrenamiento y ablación; **pendiente** |
| R2.2 | Reglas de episodios e interrupciones definidas | Se conservan fallos previos, cuatro intentos técnicos y el piloto histórico inválido para E1 | Episodios de ataque y denominador final; **pendiente** |
| R2.3 | Control sin respuesta previsto | Aislamiento/preflight histórico B1 | Campaña B; **pendiente** |
| R2.4 | Comparación [11]/[26] prevista | Esta preparación no la verifica | Manuscrito; **pendiente** |
| R2.5 | Siete patrones, P1–P6, niveles y pulsos con anclas utilizables | T1/T2 y auditoría E1 por 114 combinaciones; piloto no iniciado | Variación, carga, deriva y tasas observadas en piloto/49 h; **parcial** |

### Consolidación B1–B4 y corrección C10

La matriz única `MATRIZ-UNICA-B1-B4-2026-11-28.md` cruza cada requisito preparatorio con evidencia, versión desplegada, resultado, pendiente y condición de cierre, manteniendo los códigos R1.x/R2.x. Separa lo que corresponde comprobar antes del piloto, durante el piloto V4-a y durante las 49 h. La reevaluación C10 de VD2–VD6 está en `evidencias/bloque4/c10-2026-11-28/`: los desfases históricos VD2/VD3 fallan, VD4/VD6 cumplen; el hallazgo E3 original permanece. R1.4, R1.6 y R2.5 siguen **parciales** hasta medir la ejecución del piloto y la deriva prolongada. Ninguna observación completa se declara atendida por el cambio de código.

**Revisión C10 del 29-nov:** `BLOQUE4-C10-PRECEDENCIA-REPRODUCCION-2026-11-29.md` y las referencias vigentes publicadas corrigen la precedencia «fallo demostrado + otro bloque insuficiente» y recuperan la reproducción predeterminada sin alterar las referencias históricas. El preflight de solo lectura pasó 17/18 comprobaciones; la regla `*@` para el intervalo real se instalará antes del preflight de arranque, solo con el piloto autorizado. R1.4, R1.6 y R2.5 siguen **parciales**: faltan V4-a, C10 propio del piloto, volumen real y deriva de 49 h.

**Política EVE y cierre preparatorio del 29-nov:** `BLOQUE4-POLITICA-EVE-2026-11-29.md` y `evidencias/bloque4/eve-politica-2026-11-29/` fijan qué salida usa V2 y comprueban que la rotación diaria solo cubre el EVE principal. R1.4 y R1.6 tienen configuración y controles comprobados, pero **siguen parciales** hasta los registros de continuidad, huecos y stats del piloto y de las 49 h. R2.5 sigue **parcial** hasta V4-a, tasas/pico y cota medida. R1.2, R1.3, R1.7 y R2.1 conservan las pruebas dirigidas; las condiciones integradas de captura y extracción siguen pendientes. El preflight aprobado del intervalo efectivo es condición anterior a cualquier tráfico; la consulta hipotética 17/18 no la satisface. Ningún código R1.x/R2.x cambia a «atendido» por esta auditoría de solo lectura.

**Lógica prolongada, preparación técnica (29-nov):** `BLOQUE4-CRITERIOS-PROLONGADOS-2026-11-29.md` define la evidencia, cobertura y precedencia de C7/C9/C11/C12/C13; casos sintéticos positivos, ausentes, parciales y fallidos, suite y nuevas referencias se publican sin reemplazar las anteriores. Para R1.2/R1.6/R2.5 la **lógica está probada**, pero falta observar los 14 bloques reales y el presupuesto medido. Para R1.4 se conserva C10 y falta V4-a/deriva real. Para R2.1 falta paridad del cierre integrado. Para R1.1/R2.3 el aislamiento periódico tiene prueba técnica, pero falta ejecutarlo en piloto/49 h. Todas esas observaciones siguen **parciales**.

El primer despliegue `586ce96` quedó respaldado y conserva sus registros: clon limpio 374 pruebas/46 subpruebas, 473 hashes y reproducción satisfactoria. La corrección posterior de entrada parcial quedó publicada y desplegada como **`b29f777`** en los tres equipos, con un segundo respaldo y nueve hashes coincidentes por equipo; su clon limpio pasó 375 pruebas/46 subpruebas, 473 hashes y reproducción satisfactoria. La consulta puntual de aislamiento dio cuatro ceros y V2 quedó detenido. Estos resultados son **preparación comprobada**, no evidencia del piloto ni de las 49 h. R1.1, R1.2, R1.4, R1.6, R2.1, R2.3 y R2.5 siguen parciales en su componente longitudinal o integrado. Se mantiene como puerta el preflight aprobado del intervalo efectivo antes de generar tráfico.

**Corrección C9/C12 posterior:** `BLOQUE4-C9-C12-CORRECCION-2026-11-29.md` y la matriz única actualizan R1.2/R1.6/R2.5. La versión operativa `8c1dc95` está desplegada en los tres equipos con respaldo `codigo-b29f777-c9c12-20261129` y hashes iguales. C12 exige cobertura temporal y espacio medido estructurados; C9 detecta aumentos separados por lectura ausente y conserva la insuficiencia. Clon limpio: 379 pruebas/50 subpruebas, reproducción satisfactoria, 473 hashes. El primer intento fallido del sondeo se conserva y su causa está corregida en el switch falso sin debilitar aserciones. Estas observaciones siguen **parciales** hasta V4-a, piloto y 49 h reales; `parado: si` final, preflight efectivo obligatorio antes de tráfico.

## Actualización V4-a (30-nov-2026)

La [matriz única posterior al piloto](MATRIZ-B1-B4-V4A-2026-11-30.md) conserva
los códigos R1.x/R2.x de las filas de abajo. V4-a y la reproducción pública
del piloto se comprobaron; las observaciones que exigen continuidad de 49 h,
inferencia, comparación A/B o evidencia por jornada siguen **parciales o
pendientes**. La auditoría adicional de anclas obtuvo 106/114 mínimos
observados frente a 114/114 posiciones posibles en el programa; se documenta
como límite de representatividad, sin convertir la observación en atendida.

## Revisión posterior del piloto (30-nov-2026)

La [auditoría por caso](BLOQUE4-REVISION-POSPILOTO-2026-11-30.md) actualiza la
correspondencia: **R1.2/R1.6/R2.5** tienen extracción y cobertura del piloto
comprobadas, pero actividad por condición y continuidad de 49 h pendientes;
**R1.4/R1.6/R2.5** conservan C10 global del piloto aprobado, con cuatro
bloques abreviados diagnósticos >5 ms y causa temporal aún no aislada;
**R1.6/R2.5** tienen presupuesto de Sensor1/DC1 con sensibilidad, pero
**srv-dmz no cumple** la capacidad local bajo máximos observados. La prueba
dirigida temporal está propuesta, no ejecutada. Ninguna de estas observaciones
completas queda declarada atendida por esta revisión.

## Preparación posterior a V4-a (30-nov-2026)

La [preparación C10 y ampliación local](BLOQUE4-PREPARACION-DIAGNOSTICO-C10-2026-11-30.md)
actualiza los estados, conservando las filas históricas anteriores:

| Código | Preparación comprobada y evidencia | Verificación pendiente |
|---|---|---|
| R1.2 | Registro del piloto con intervalos y conteos por entidad, perfil, bloque, exclusión y partición; 5 956 filas y 4 743 tx correctas. | Conteos reales de entrenamiento/calibración/desarrollo en 49 h. **Parcial**. |
| R1.4 | C10 global formal del piloto aprobado, 14 medianas diagnósticas preservadas; programa dirigido de 60 min y semillas congelados. | Referencia temporal común con incertidumbre <0,25 ms, prueba autorizada y después C10 por cada bloque de 3,5 h. **Parcial**. |
| R1.6 | Registro reproducible del piloto, hashes de referencia original de srv-dmz antes/después de ampliar 20→36 GiB y respaldos privados; holgura de capacidad bajo ambos máximos. | Preflight efectivo futuro, evidencia longitudinal, publicación saneada de la captura definitiva. **Parcial**. |
| R2.5 | Presupuesto del piloto con sensibilidad y ampliación local verificada; quedan 26 282 557 440 B libres en srv-dmz. | Rendimiento/cobertura real 49 h y análisis de ataques/campañas; la prueba C10 no está ejecutada. **Parcial**. |

**Medición NTP posterior:** la [auditoría de 17 intentos](BLOQUE4-NTP-KERNEL-C10-2026-11-30.md) afecta R1.4, R1.6 y R2.5. Las marcas del kernel permiten dos tandas condicionales <0,25 ms, pero otras dos válidas superan el objetivo y otra tiene muestras faltantes. La puerta de la prueba dirigida sigue abierta; C10 de 49 h sigue pendiente. No se cambia el estado **parcial** de ninguna observación.

La [revisión de selección y componentes](BLOQUE4-C10-SELECCION-SUPERVISION-2026-11-30.md) corrige la puntuación de pares, reevalúa sin cambiar los originales e implementa vigilancia local y auditoría de serie. Para **R1.4/R1.6/R2.5**, quedan demostradas una discrepancia de relojes/marcas frente al generador y una diferencia de recorrido/marcado; no se conoce la división exacta de C10 ni se alcanza la incertidumbre de 0,25 ms sostenida. La [integración posterior](BLOQUE4-C10-CONTROL-TEMPORAL-2026-11-30.md) conecta alertas/fallos a invalidación y parada, con cinco inyecciones de fallo sin tráfico, despliegue cotejado y respaldos. La [inspección directa](BLOQUE4-ORIGEN-NTP-Y-PRUEBAS-2026-12-01.md) identifica `PFSENSE-B` y el mismo daemon/reloj en ambas VIP; la fuente cambió de ascendente y no califica todavía. Faltan corrección/estabilidad, preflight y una hora autorizada; después, C10 por bloques de 49 h. Siguen **parciales**.

**Actualización HA 1-dic 06:44 UTC:** el [retorno observado de PFSENSE-A](BLOQUE4-HA-RETORNO-A-2026-12-01.md) afecta R1.4/R1.6/R2.5. Todas las VIP están MASTER en A y BACKUP en B, con pfsync `syncok=1` y sin conmutación provocada. El acceso, DNS requerido y espejo se comprobaron, con rutas DMZ→VLAN10/20 bloqueadas por política. `ntpd` de A sirve ambas VIP; B sin peer en BACKUP y Sensor1 con offsets de decenas de ms no permiten cerrar precisión C10. Pendientes la corrección del origen NTP de B, la cota común sostenida, la hora autorizada y los 14 bloques formales. Los estados siguen **parciales**; piloto y criterio histórico intactos.

**Preparación HA/NTP 1-dic ~14:35 UTC:** el [análisis posterior](BLOQUE4-HA-NTP-PREPARACION-2026-12-01.md) y su [evidencia saneada](../evidencias/bloque4/ha-ntp-preparacion-2026-12-01/) actualizan R1.4/R1.6/R2.5 sin cerrarlas. **Hechos:** pfSense 2.9.0 ignora el `<disabled/>` residual de la VIP WAN en su ruta de configuración CARP; la VIP sigue MASTER/BACKUP. La NAT Hybrid incluye al `ntpd` local de B y lo traduce a la VIP en BACKUP; consultas desde la IP física reciben respuesta. A estaba sincronizado pero su dispersión raíz varió de 8 a 25 ms; Sensor1 mostraba una muestra de ajuste antigua y DC1 seguía eligiendo `a.ntp.br`. La vigilancia técnica corta no detectó saltos, pero una tanda nueva excedió la incertidumbre diagnóstica de 0,25 ms. **Hipótesis pendiente:** el retorno de las consultas del daemon de B llega al MASTER A; falta correlación completa de paquetes. **Pendientes:** corregir y comprobar B de manera controlada, calificar una fuente común y la cota sostenida, ejecutar solo si se autoriza la hora dirigida y después medir C10 formal por 14 bloques de 49 h. La dispersión raíz no sustituye ni la incertidumbre de sonda ni el límite formal de 5 ms; el piloto y sus marcas permanecen intactos. Los XML completos y sondas crudas son privados, por lo que la revisión pública de esas conclusiones depende de derivados y hashes.

**Corrección NAT NTP 1-dic ~18:06 UTC:** la [aplicación y verificación](BLOQUE4-NAT-NTP-CORRECCION-2026-12-01.md) actualiza **R1.4/R1.6/R2.5**, todavía parciales. Se aplicaron dos excepciones /32 UDP/123 persistentes a Interface Address, propagadas normalmente A→B; la NAT amplia de clientes, Hybrid y la VIP WAN no cambiaron. B obtuvo 21 pares NTP solicitud/respuesta correlacionados por campos de transacción en su IP física, estados PF correspondientes y peer seleccionado. Esto **cierra la corrección de transporte de B**, no su calidad temporal: tras STEP automático la dispersión raíz seguía ~71 ms. Los fragmentos del código pfSense y las muestras mínimas de tres tandas anteriores quedaron públicos; la tanda de 0,260 ms mantiene el fallo de la puerta diagnóstica. No se cambió fuente de Sensor1/DC1 ni el C10 ≤5 ms; faltan fuente común y estabilidad, prueba de una hora autorizada y 14 bloques formales. Los XML y PCAP binarios son privados; hashes y derivados no sustituyen su auditoría independiente completa. A MASTER/B BACKUP, V1 activo y V2 detenido al cierre.

**Control adicional 1-dic 18:16 UTC:** [A/B, NTP y parada](../evidencias/bloque4/nat-ntp-2026-12-01/control-cierre-saneado.json) mantienen R1.4/R1.6/R2.5 **parciales**. B siguió con peer, pero `rootdisp=21,716 ms` y offset `−14,135 ms`: la variación posterior no permite declarar estable la referencia. Un clon limpio del commit `7948547` verificó 22 hashes y reprodujo las tres auditorías publicables. No se inició una prueba longitudinal ni cambió el dictamen histórico.

### Actualización temporal B4 del 1-dic-2026

R1.4, R1.6 y R2.5 siguen **parciales**. La [matriz única vigente](MATRIZ-B1-B4-V4A-2026-11-30.md) enlaza las 72 muestras NTP preregistradas, el dictamen de calidad frente a upstream de A/B, los logs continuos y el origen Ansible de DC1 preparado pero no aplicado. El intento de marcador duplicado se conserva: falló en fixture y se corrigió antes de cualquier ejecución en DC1. No se han demostrado aún fuente común seleccionada por ambos clientes, tres tandas vigiladas de 0,25 ms, comportamiento de la hora dirigida ni C10 formal en las 49 h. El piloto y su dictamen no se modifican.


## 3-dic: cadena incremental y aborto previo a la hora

R1.4/R1.6/R2.5: [evidencia y reproduccion](../evidencias/bloque4/sonda-incremental-2026-12-03/README.md). Preparacion comprobada: conservacion incremental NTP, 449 pruebas/65 subcasos aprobados (12 omitidas Windows), despliegue coordinado y ABI nativa Sensor1/DC1. Tres tandas frescas aptas y preflight laboratorio efectivo aprobado. Alerta posterior Sensor1, bracket 61394 ns >50000 ns: lectura insuficiente, no salto fisico demostrado. Control temporal bloquea arranque; V2-D60-20261203T140809Z no_aprobada, generacion 0 s, cinco sondas previas separadas. V2 detenido, Clientes encendida sin generadores, V1 activo. B1/B2/B3 conservan lo ya verificado; B4 no acredita hora, C10 ni cierre completo. Cotas causales null/atribucion indeterminada. No se cierran observaciones completas ni requisitos de 49 h. Condicion de continuacion: revisar la insuficiencia y nueva autorizacion, sin repetir automaticamente ni cambiar limites. Originales privados y dictamen anterior intactos.


## 3-dic: revisión de viabilidad del control local, sin nueva ejecución

R1.4/R1.6/R2.5: [propuesta prospectiva](BLOQUE4-VIABILIDAD-LECTURAS-2026-12-03.md) y [análisis offline reproducible](../evidencias/bloque4/viabilidad-lecturas-2026-12-03/resultado.json). Origen de 50 µs rastreado a afc4de0 (residual de sonda) y 9ba7c7c (bracket del vigilante); sin derivación documentada desde C10. Nativo no acredita todas las lecturas ≤50 µs durante 1 h/49 h; lectura 61394 ns permanece insuficiente bajo protocolo vigente, intento no_aprobada intacto. Propuesta de comparación observacional por intervalos conserva muestras y separa calidad, cobertura e integridad; pendiente de aprobación, implementación y validación, sin despliegue. Cotas causales desconocidas siguen null; no se inventa continuidad entre anclas. B1–B3 conservados; B4 bloqueado para nueva hora/49 h. No se cierra una observación completa por esta propuesta.


## 3-dic: implementación offline autorizada de observacion_intervalos_v2

Corte posterior a la propuesta, sin sustituir antecedentes. [Protocolo y evidencia](BLOQUE4-OBSERVACION-INTERVALOS-V2-2026-12-03.md). Implementación autorizada y terminada offline; **no desplegada**. V2 no se inició ni se efectuaron consultas/mediciones nuevas al laboratorio.

| Requisito / revisores | Evidencia | Versión operativa | Resultado | Pendiente / condición de cierre |
| --- | --- | --- | --- | --- |
| B1–B3, originales y C10; R1.4/R1.6/R2.5 | compatibilidad-historica.json y reproducción anterior enlazadas en informe | Despliegue histórico conservado; sin sincronizar v2 | C10 y programas intactos; no_aprobada anterior conservado | Evidencia longitudinal y cierre siguen pendientes; no se reevalúan retrospectivamente |
| B4: lectura, aristas y propagación; R1.4/R1.6 | Suite final 479 +68 subcasos, 12 omitidas Windows; estados completos y consumidor DNS | Implementación nueva solo repositorio | Pruebas offline superadas; ninguna ausencia certifica conformidad | Antes de desplegar: revisión. Luego respaldo, hashes, ABI y dependencias reales |
| B4: escala; R1.6/R2.5 | 16 archivos sintéticos de 1 h/49 h, hashes y replay reproducibles | Sin ejecución real | Semántica/recursos medidos en desarrollo; no continuidad física garantizada | Validar scheduling/IO/SSH Linux y carga integrada. No acredita 49 h ni consumo de captura/cierre |
| B4: validación real; R1.4/R1.6/R2.5 | Plan propuesto 600 s sin generadores +3 tandas frescas +hora integrada | Pendiente de autorización posterior | Preparación definida, no prueba superada | Revisar plan, autorizar despliegue/medición; parada al primer fallo o insuficiencia, sin repeticiones automáticas |
| B4: causalidad e investigación; R1.4/R2.5 | Compatibilidad etiquetada observacional; cotas desconocidas null; asociación DNS por marcas originales | C10 formal ≤5 ms intacto | Atribución no demostrada; simulación separada del conjunto de investigación | Cotas fundadas y evidencia real para atribución; 49 h/ataques no autorizados |

R1.4, R1.6 y R2.5 permanecen **parciales**. Ninguna observación completa queda cerrada por implementar/desplegar un modo ni por simular 49 h. Estado de parada del laboratorio: se conserva el último comprobado; no se afirma una nueva verificación remota en esta entrega.


## 4-dic: despliegue v2 detenido en precondición de hash

R1.4/R1.6/R2.5 siguen parciales. [OBS-V2-20261204-R1](../evidencias/bloque4/observacion-v2-real-2026-12-04/README.md): parada inicial/final comprobadas, V1 activo y Clientes encendida sin generadores. Hash de Vigía en Sensor1 coincide con versión histórica 1ee111c, distinta del manifiesto previo esperado; secuencia detenida antes de respaldos nuevos e instalación, sin sobrescribir código. DC1 aún no inspeccionado en esta fase. 600 s, tres tandas y hora no iniciados; generación 0 s. No se infiere defecto histórico del controlador del bastión. Pendiente: conciliar manifiesto por función/equipo, respaldar/desplegar y validar bajo nuevo ID tras revisar la detención. B1–B3 y C10 intactos; ninguna evidencia longitudinal nueva, 49 h no autorizadas.


## 4-dic: conciliación completa, 600 s aprobados y aborto inicial posterior

[Informe y evidencias](../evidencias/bloque4/conciliacion-v2-2026-12-04/README.md), [inventario de 72 entradas](../evidencias/bloque4/conciliacion-v2-2026-12-04/INVENTARIO.md). R1.4/R1.6/R2.5 siguen **parciales**.

| Requisito | Preparación comprobada | Versión / evidencia | Pendiente / condición de cierre |
| --- | --- | --- | --- |
| B1–B3 y C10 / históricos | Conservados, no reevaluados | Código formal y originales intactos; manifiesto R1 preservado | Cierre integrado y requisitos longitudinales no acreditados |
| B4 despliegue por función | 24 archivos por equipo inspeccionados, procedencia conocida, respaldos verificados, 25 instalaciones con hashes objetivo | Manifiesto por equipo de conciliación R2; código b7a6ecb / referencia 22fd761; no usar VERSION global antiguo como versión de todos los archivos | Instalación completa; copia histórica Vigía Sensor1 documentada fuera de función |
| B4 adquisición/vigilante | 600 s evaluados, 616 lecturas/host, cero lentas/incidencias, ambos cierres reproducidos | OBS-V2-600-20261204-R2; máximo bracket 426 ns Sensor1 y 521 ns DC1; recursos publicados | Solo funcionamiento inicial: no hora/49 h ni continuidad física garantizada |
| B4 supervisor operativo | Programa y preflight laboratorio correctos; aborto conservado con una lectura/host | OBS-V2-HORA-20261204T063352Z; comparaciones_ausentes en transición inicial; cero tandas/generación | Defecto de arranque reproducido: primera lectura íntegra debe permanecer pendiente sin aprobar; corrección/regresiones pendientes antes de otro intento |
| B4 parada y fuentes permanentes | V2 parado, pgrep temporal rc=1 sin errores, V1 activo; Clientes encendida sin generadores | parada-final-original.json; exclusión V1 con respaldo conservada | No nuevas mediciones automáticas; C10 y atribución causal no evaluados, 49 h no autorizadas |

No se confunde la aprobación de 600 s con preparación integrada terminada. No se repitió la medición ni se alteraron límites o dictámenes históricos.
