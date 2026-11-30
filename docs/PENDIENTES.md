# Estado de cada elemento (base 24-nov-2026; actualización 30-nov)

> **Control temporal C10 posterior:** [código, pruebas simuladas, despliegue y fuente común](BLOQUE4-C10-CONTROL-TEMPORAL-2026-11-30.md). El lanzador diagnóstico y el vigía consumen fallos de sondas y vigilantes; motivo, evidencia, invalidación y parada se probaron sin tráfico V2. Los componentes están desplegados con respaldo/hash, sin iniciar procesos. Falta identificar la instancia NTP tras la IP virtual, demostrar calidad repetible <0,25 ms, aprobar el preflight efectivo y ejecutar solo una prueba de una hora autorizada. La nueva lectura de calidad fue desfavorable. No se cambió reloj ni se inició la prueba; C10 formal y el piloto permanecen intactos. Las entradas históricas siguientes conservan su fecha y contexto.

> **Actualización V4-a:** el [informe del piloto](BLOQUE4-PILOTO-V4A-RESULTADO-2026-11-30.md)
> y la [matriz B1–B4 vigente](MATRIZ-B1-B4-V4A-2026-11-30.md) sustituyen los
> estados «piloto pendiente» de las filas históricas de esta tabla. El preflight
> efectivo pasó, el cierre completo rc 0 y la deduplicación/paridad 40/40 se
> comprobaron. La auditoría de anclas observadas encontró 106/114 mínimos;
> las 49 h, el análisis de episodios y las campañas A/B siguen pendientes.

> **Revisión posterior (30-nov):** [anclas/C10/capacidad](BLOQUE4-REVISION-POSPILOTO-2026-11-30.md).
> La comparación estática de anclas ya está explicada por caso, pero la actividad
> real del definitivo sigue pendiente. Cuatro bloques abreviados del piloto
> muestran medianas DNS diagnósticas >5 ms aunque su C10 global formal aprobó;
> se propone una prueba temporal dirigida antes de 49 h, sin ejecutarla.
> **srv-dmz requiere más almacenamiento local:** faltan 4,05 GB netos bajo
> máximos por patrón y 11,20 GB bajo máximo global sostenido, con reserva.
> Sensor1 y DC1 caben en ambos escenarios según la lectura publicada.

> **Estado vigente tras ampliación (30-nov):** [preparación y protocolo C10](BLOQUE4-PREPARACION-DIAGNOSTICO-C10-2026-11-30.md).
> Mark amplió el VMDK de srv-dmz de 20 a 36 GiB; `sda3`, LVM y ext4 se
> ampliaron con respaldos y referencia original verificada. Quedaron
> 26 282 557 440 B libres: holgura de 12 171 484 053 B por máximos de patrón
> y 5 024 066 183 B por máximo global. El déficit anterior queda como
> antecedente, no como estado vigente. La prueba dirigida de 60 min sigue sin
> ejecutar: el programa está preparado, pero la cota NTP común mínima observada
> de 0,454 ms excede el objetivo diagnóstico de 0,25 ms. Falta mejorar la
> medición y recibir autorización separada; las 49 h tampoco están autorizadas.

> **Sondas posteriores, estado vigente (30-nov):** la [reevaluación con marcas del kernel](BLOQUE4-NTP-KERNEL-C10-2026-11-30.md) preserva los 17 intentos y el mínimo anterior de 0,454 ms. `10.10.10.1` dio dos tandas condicionales de 0,220943/0,196561 ms, pero otras de 0,305280/0,268010 ms y una con muestras faltantes. El cálculo revisado suma la deriva potencial de los dos relojes. **La puerta temporal no pasa de forma repetible**; antes de ejecutar 60 minutos faltan referencia/medición estable y supervisión de continuidad en todo el intervalo, además de autorización separada. Ningún cambio de criterio o dictamen histórico.

Las filas conservan el hallazgo original. Las actualizaciones de B1–B4 y su procedencia están al final; «comprobado» se limita a la prueba citada, no al piloto ni a las 49 h.

> **Revisión vigente de selección y causa C10:** [informe y matriz](BLOQUE4-C10-SELECCION-SUPERVISION-2026-11-30.md). La selección ahora usa la cota total de dos relojes; al reevaluar 9, 10 y 12–17 no cambió ningún par. La vigilancia entre tandas y el auditor de serie están implementados, con prueba de humo de 8 s; falta conectarlos a la parada de una ejecución autorizada. El extracto del piloto demuestra 1 435 marcas DC1 anteriores al inicio del generador y ΔRTT DC1−Sensor1 mediana −0,392 ms, sin identificar la proporción exacta de reloj/captura. La referencia de 0,25 ms sostenida y C10 por los 14 bloques de 49 h siguen pendientes.

## Estado vigente de las filas que cambió V4-a

| Fila histórica | Estado vigente comprobado | Lo que aún falta |
|---|---|---|
| 7, 23, 25 | Piloto único ejecutado: 10 081,314 s reales de generación, P1–P6 rc 0, 14 bloques y niveles observados. Los multiplicadores y pausas no se cambiaron. | Siete jornadas de 7 h sin ejecutar; ocho de 114 combinaciones no alcanzaron el mínimo de anclas previsto estáticamente, lo que debe revisarse antes de las 49 h. |
| 16, 44, 59, 77 | V4-a midió espacio, tasas, EVE dedicada de inodo estable, 1 315 stats, cero huecos/reinicios; presupuesto **proyectado** 61 323 636 278 B con 15 GB temporales y 4 GB reserva. | Comprobar capacidad actual antes de una captura autorizada y C7/C9/C10/C11/C12/C13 longitudinales durante las 49 h; no se certifican por el piloto. |
| 21, 22, 37 | Extracción integrada de 5 956 ventanas, 28 características trazables, 40/40 idénticas, 156 IP con regla y 2 415 677 copias deduplicadas. | Integridad, orden y paridad del futuro intervalo de 49 h. |
| 38 | C10 del piloto verdadero: 1 435 transacciones DNS, 2 870 pares, mediana absoluta DC1–Sensor1 4,906 ms y NTP inicial/final. | Deriva por cada bloque de 49 h; el hallazgo E3 histórico permanece. |
| 63, 73 | Dictamen `piloto_final` aprobado y cierre V4-a rc 0 en un intento real; se conserva el fallo previo rc127 de la envoltura de medición. Relectura stats hash idéntico; verificador original 3 951,791 s, optimizado después 286,03 s con salida idéntica. | Revisar V4-a antes de autorizar 49 h y medir el cierre de esa futura ejecución. |

Las demás filas permanecen como antecedentes y no se reinterpretan por el resultado del piloto.

**Leyenda:**

- **Comprobado:** hay una prueba o evidencia en el laboratorio.
- **Implementado sin verificar:** el código o el cambio existe, pero no se ha ejercitado en el laboratorio.
- **Pendiente:** falta hacerlo o decidirlo.

Preparar una prueba no es pasarla, y pasarla no cierra una observación de los revisores (ver `MATRIZ-OBSERVACIONES.md`).

## Tabla

| # | Elemento | Estado | Evidencia o lo que falta |
|---|---|---|---|
| 1 | 11 filas del 24-nov: respaldo, causa (añadidas, no modificadas) y exclusión del aprendizaje V1 | Comprobado | ACLARACIONES §2.1–2.2; 11 de 11 excluidas con las funciones del propio programa |
| 2 | Exclusión V1 de las pruebas V2 del 24-nov | Comprobado | Regla `*@05:59/06:25`, con respaldos |
| 3 | Espera exponencial: piso sobre la media | Comprobado | Prueba unitaria; T1 tuvo 18 esperas < 0,05 s |
| 4 | Cifras del 58 % y las 38 IP con fichero y denominador | Comprobado | ACLARACIONES §2.6 (sha256 `bdf6f641…`) |
| 5 | `--history-seconds 230` frente a 10/30/60 s | Comprobado | ACLARACIONES §2.5 |
| 6 | Generador V2: duración, IDs, semillas, programa monotónico, parada, sin reinicio | Comprobado | T1, T2 y 20 pruebas unitarias |
| 7 | Programa V3 de siete jornadas de 7 h y piloto abreviado | Configuración contrastada con Excel; pruebas dirigidas superadas; ejecución definitiva pendiente | `CONTRATO-GENERADOR-49H.md`, `captura-49h.json`, contraste de 15 puntos con Excel, prueba exacta de ventanas y T1/T2 con hashes vigentes (`BLOQUE2-REVISION-2026-11-28.md`). Las siete jornadas de 7 h y el piloto final no se han ejecutado |
| 8 | Zona DNS controlada `cf-v2.lab` y NXDOMAIN real | Comprobado | Preflight; T1: 3 de 3 NXDOMAIN en el registro y en el EVE |
| 9 | Registro por transacción con lo esperado frente a lo observado | Comprobado | T1: 395 transacciones, 0 fallos inesperados |
| 10 | Archivado de PCAP y EVE fuera del anillo, con hashes | Comprobado | T1 y T2: manifiesto e inventario |
| 11 | Proceso que borra el anillo | Comprobado | `cyberflow-limpieza.timer`: `find … -mmin +15 -delete`, cada 5 min |
| 12 | **Espejo sin tramas de tamaño completo** (carga útil al 0,3 %) | **Comprobado (corregido en running-config)** | T7: `mtu 9198` en CORE-STACK `Gi2/0/19` (destino del SPAN) y enlace a 1 Gbit/s. A ≤ 10 MB/s llegan las dos copias completas; en ráfagas a velocidad de línea el destino satura. Falta `write memory` (Mark) **5.ª revisión:** `write memory` hecho; `show startup-config` (solo lectura, 26-nov) tiene `mtu 9198` en Gi2/0/19 |
| 12b | Cambio de distribución de bytes en V1 en sombra al llegar la carga útil completa | Pendiente (decisión de Mark) | Desde el 24-nov ~18:40 UTC; valorar excluir del aprendizaje V1 o pausar sus timers |
| 12c | Carga útil en descargas a velocidad de línea | Comprobado (limitación) | T8: 85,96 % del servidor. La saturación del destino del SPAN con dos copias está en `web_grande`; aceptar, limitar o espejar un sentido es decisión de Mark |
| 13 | Configuración del SPAN (orígenes, destino, VLAN, camino en ESXi) | Comprobado | T6/T7: SPAN 1 de CORE-STACK, Gi1/0/23 y Gi2/0/23 (both) → Gi2/0/19 → vmnic2 → vSwitch2 → PG-CYBERFLOW-SPAN (VLAN 4095); estándar, sin vDS; VLAN 20 y 30 observadas |
| 14 | Discrepancia de `rx_dropped` | Comprobado (26-nov) | ~~T9: 2,74 % frente a 2,90 %~~ (parecido de porcentajes, sustituido). Prueba de 120 s: Δ`rx_dropped` 1 708 = exactamente las tramas SNAP etiquetadas (PVST+/CDP) del PCAP; no es pérdida. `BLOQUE1-CIERRE.md` §5.1 |
| 15 | Truncado del EVE por copytruncate a las 00:00 UTC | Resiliencia dirigida comprobada; continuidad real pendiente | El archivo principal `/var/log/suricata/eve.json` rota a las 00:00 UTC. V2 usa `/var/log/suricata/v2/eve.json`, fuera del glob de logrotate: no se prevé su rotación en piloto ni 49 h. El archivador detecta sustitución/truncado inesperados; exigir cero huecos y stats continuos en cada ejecución. Fila 77 y `BLOQUE4-POLITICA-EVE-2026-11-29.md` |
| 16 | Volumen GB/h con carga sostenida y destino del almacenamiento privado | **Capacidad local preparatoria comprobada; C12 final pendiente** | Sensor1 tiene 117 036 826 624 B libres tras ampliar sda3/LVM/ext4. Supera el presupuesto provisional de 50 GB de captura + 15 GB de trabajo de cierre + 4 GB de reserva por 48,04 GB. Tabla antes/después, log y postcheck publicados; originales conservados. Medir GB/h por nivel y temporales de V4-a, recalcular y comprobar la cota antes de 49 h. `BLOQUE4-AMPLIACION-SENSOR1-2026-11-28.md` |
| 17 | Condición de parada por espacio | Implementado y comprobado en prueba dirigida; ejecución real pendiente | `--libre-minimo-gb 4`; V2-PARADA-ESPACIO con `SIMULAR_LIBRE_GB=2` paró en 4 s y dejó manifiesto incompleto (`INFORME-PILOTO-2026-11-24.md` §6). Espacio real se supervisará en piloto y 49 h |
| 18 | Relojes: desfase entre Clientes y Sensor1 | Comprobado | \|desfase\| ≤ 0,52 ms en T1 y T2 |
| 19 | Reloj de srv-dmz y DC1 frente a Sensor1 | Comprobado (puntual) | T10: srv-dmz −0,15 ms, DC1 +2,7 ms, Clientes −0,23 ms frente a NTP. Falta automatizar la medida antes y después de cada jornada |
| 20 | Eventos TLS | Comprobado (perfiles) | T1: 104 eventos TLS 1.3; T8, con el espejo corregido: 112 TLS 1.3. Queda pendiente por qué desde el bastión salió 0 de 13 (anterior al arreglo; repetir) |
| 21 | Extracción V2: filtro por paquete de las entidades excluidas, deduplicación del espejo, paridad, márgenes, constantes | Implementación y pruebas dirigidas comprobadas; integración V4-a pendiente | B3 y entradas/referencias de VD2–VD6 reproducidas desde clon limpio; integración B1–B3 desplegada en bastión, Sensor1 y Clientes (`e5b5de0`, hashes y respaldos). Falta ejecutar extracción/verificación completa del piloto con sus PCAP/EVE y C11/C11b |
| 22 | Población: inventario de las IP observadas con su regla | Pendiente | Tras el piloto |
| 23 | Piloto integrado de 2 h 48 min | Pendiente (programa y guarda comprobados, no iniciado) | PROTOCOLO §10; auditoría de 14 bloques × seis perfiles × niveles con E1: ≥17 anclas, P6 ON ≥5. Ver `BLOQUE4-GUARDAS-ALMACENAMIENTO-2026-11-28.md`. C7 se medirá en V4-a |
| 24 | Decisión de Mark: acumulador y aprendizaje V1 durante las jornadas | Pendiente | Exclusión por ventana: hecha, incluidas T5–T8, y también excluye todo V1 del 24-nov a las 18:15 al 26-nov a las 00:00 por la deriva del punto 12b; o parar los timers (sudo) |
| 25 | Multiplicadores y periodos activos de B2 | Configuración V3 contrastada con Excel y pruebas dirigidas; ejecución pendiente | Antecedente: propuesta ×1,25/×1,5/×4, no vigente. Contrato congelado: reducido ×1/3, base ×1, aumentado ×2 sobre pausas de interacción de P1–P6; no cambia bytes, respuestas, concurrencia ni la alternancia ON/OFF. `BLOQUE2-REVISION-2026-11-28.md`, T1/T2 y pruebas de medias. Comprobar tasas/transiciones reales en piloto y 49 h; no ajustar por resultados |
| 26 | E1–E3 (18 h tras el congelado), ataques y campañas A/B | Pendiente (fuera de esta preparación) | No iniciados, según lo pedido |
| 27 | Scripts de procesamiento, entrenamiento y evaluación | Pendiente | Se incorporarán después, con su procedencia |
| 28 | Código público de V1 con nombres de otro dominio en `clientes_lab.py` | Pendiente | Anotado; no se ha tocado V1 |
| 29 | Bloque 1 (25-nov): causa de los descartes de Gi2/0/19 en T1/T2 | Comprobado | Transferencias de gestión que cruzan el cortafuegos (vigía `tail -n 2000`), duplicadas por el espejo; B1 reproduce y anula; vigía corregido `cc70836`; E1/E2 con 0 descartes durante la captura. `BLOQUE1-CALIDAD-CAPTURA.md` |
| 30 | Copias faltantes de gestión sin descarte contado | Comprobado el hecho; lugar sin localizar | Con la v2: 42 418 (no 1 843, que venía de la v1): R3 38 328 con +137 descartes, R4 111 con 0. La pérdida es anterior a la VM. Falta `esxcli network nic stats get -n vmnic2` antes y después de una transferencia (ESXi, Mark). `BLOQUE1-CIERRE.md` §5.2 |
| 31 | `rx_dropped` de `ens37` creciente | Comprobado (26-nov) | Igual que la fila 14 (§5.1); retrospectiva en las 6 ejecuciones coherente (SNAP − Δ`rx_dropped` = +344…+425) |
| 32 | Decisión de Mark: política de calidad del espejo (clases, localización, propagación, parada) | **Integrada; las 3 decisiones quedaron sustituidas** (5.ª revisión) | Fracción de exclusión: eliminada como vía para aprobar (POLITICA §1, §6). srv-dmz en las 49 h: referencia obligatoria en cada ejecución (fila 47); queda comprobar espacio y carga en el bloque 4. Sonda: antes del periodo útil, margen 240 s, clave completa (filas 41, 46). `BLOQUE1-REVISION-5` §4 |
| 33 | Decisión de Mark: filtro de VLAN en la sesión SPAN o `qos queue-softmax-multiplier` | **Condicional; no condiciona el dictamen** (5.ª revisión) | El espejo se evalúa tal como está: descartes = `con_descartes` = `no_aprobada` (VD3); VD4/VD6 con 0 descartes. Solo hace falta decidir si las ejecuciones prolongadas muestran descartes del destino. La sesión la comparte otro consumidor |
| 34 | Sondeo fino del contador durante las 49 h | Integrado y comprobado en E3 (30 min); horas sin verificar | `sondeo_span.py` cada 2 s, con reconexión, en `lanzar_v2.sh` (paso 4b) y analizado en `cerrar_v2.sh`; `estado_global` no lee nunca «sin sondeo» como «sin pérdidas». `BLOQUE1-CIERRE.md` §6 |
| 35 | Norma: sin transferencias grandes por el cortafuegos durante una captura | En PROTOCOLO y COMANDOS (26-nov) | 160 Mb/s **no** es un límite seguro: R4 perdió 111 copias de gestión sin descartes contados |
| 36 | `cerrar_v2.sh`: pasos y código de salida | Comprobado (26-nov) | Pasos estructurados en `pasos-analisis.jsonl`; caso correcto (salida 2) y fallo deliberado `CF_FALLO_PASO=extraer` (salida 1) en E1. `BLOQUE1-CIERRE.md` §9 |
| 37 | Deduplicación del extractor: RST idénticos fundidos y copias a más de 5 ms | Corregida, probada y desplegada; paridad integrada V4-a pendiente | Hallazgo E3 original conservado: 16 pares RST y 4 tramas. B3 usa el mismo `deduplicar_v2.py` en extractor y motor (`--deduplicacion v2`), SHA-256 `6ec71ab6…d04b2d` en los tres equipos. Referencias dirigidas publicadas en `evidencias/bloque3/deduplicacion/`; verificar 40/40 y C11b en cierre real |
| 38 | Desfase de DC1 frente a Sensor1 | Evaluación C10 y precedencia corregidas; piloto y deriva prolongada pendientes | E3 histórico: −6,5/−7 ms, conservado. VD2/VD3 fallan con 6,993/7,158 ms; VD4/VD6 cumplen con 4,079/4,678 ms. ≥30 transacciones, primer/último cuarto y mediana absoluta ≤5 ms; en 49 h además por bloque. Un bloque con desfase demostrado >5 ms falla aunque otro carezca de pares; se conservan ambos hallazgos. `BLOQUE4-C10-PRECEDENCIA-REPRODUCCION-2026-11-29.md`; C10 del piloto y 49 h pendiente |
| 39 | Decisión de Mark: política de calidad (vigente frente a propuesta) | Sustituida por la fila 32 (26-nov) | Pérdida comprobada = `no_aprobada` mientras no haya fracción de exclusión fijada. `BLOQUE1-REVISION-2026-11-26.md` §3–4 |
| 40 | DNS de E3 con el PCAP de DC1 | Comprobado y reproducible (26-nov) | 182/182, `pcap_dc1: true`. Antes `reanalisis_bloque1.sh` no pasaba `--pcap` (corregido). Entradas en `evidencias/bloque1/dns-entradas/`; `reproducir_dns.py` da 6/6 idénticos |
| 41 | Eventos DNS sin transacción = sonda del preflight de `v2ctl.py` | Corregido (26-nov, 2.ª revisión) | Ya no basta id 17611 + `portal.`: explicado solo con sonda registrada de la misma ejecución, misma clave (origen, puerto, id, nombre completo) y dentro de su intervalo; 11 pruebas. T1–E3: explicados con registro reconstruido (dictamen `indeterminado`); la consulta de T1 de las 06:25:16 queda **incierta**. `BLOQUE1-REVISION-2-2026-11-26.md` §2 |
| 42 | PCAP de la prueba de `rx_dropped` (120 s) | Comprobado (26-nov, repetida) | r2: Δ`rx_dropped` 1 688 = 1 684 PVST+ + 4 CDP; 29 PCAP archivados (privados) y extracto saneado publicado (`evidencias/bloque1/rx-dropped-r2/`). r1 = evidencia histórica incompleta. REVISION-2 §7 |
| 43 | Localización de la pérdida silenciosa de gestión (switch frente a ESXi) | Localizada en el switch y acotada (3.ª revisión) | Las copias que faltan no salen por Gi2/0/19. El ESXi no explica 17 593 copias, pero las lecturas no simultáneas (diferencias de −302 a +465 por tramo, 174 en total) no descartan una pérdida menor de unos cientos de paquetes por tramo. **Causa interna pendiente** (fila 50). REVISION-2 §9, REVISION-3 §6 |
| 44 | Política de EVE y supervisión prolongada | Política y controles comprobados en solo lectura; ejecución prolongada pendiente | Ver filas 15, 34 y 77. EVE dedicada sin rotación automática; la prueba dirigida ejercita la recuperación, pero crecimiento, espacio, huecos y stats en 49 h no están medidos |
| 40b | 6 consultas DNS por ejecución sin transacción del generador | Sustituida por la fila 41 | Era la sonda del preflight |
| 45 | Preflight completo registrado (comprobaciones locales + sondas DNS/HTTP/HTTPS) | Comprobado en VD2 (26-nov) | `registros/preflight-clientes.jsonl` y `generador/<ID>/preflight.jsonl`. REVISION-2 §3 |
| 46 | Sonda antes del periodo útil, margen 240 s derivado del extractor | Comprobado en VD2 (26-nov) | `iniciar --sondas-previas`; `calidad_sonda` con el extractor real. T1–E3 contaminadas → `no_aprobada`. REVISION-2 §4 |
| 47 | Referencia independiente obligatoria: srv-dmz (tcpdump) y DC1 (PCAP) en cada ejecución | Comprobado en VD2 (26-nov) | Integridad (sha256, `.danado`), descartes, filtro, espacio y carga; `calidad_extremo` en el dictamen. REVISION-2 §6 |
| 48 | Criterio conservador: guardas planificadas frente a exclusiones por incidente, sin porcentaje | Implementado y probado | `estado_global.exclusiones()`; POLITICA §1 y §6 |
| 49 | Lanzador: la captura de srv-dmz retenía la sesión ssh (VD1) | Corregido (c548ecd) | `tests/test_lanzar_fondo.py`; REVISION-2 §11 |
| 50 | Contador interno del switch que confirme la sobresuscripción del destino del SPAN | Pendiente | Solo lectura; no se cambia SPAN ni búferes |
| 51 | Espacio de srv-dmz y DC1 durante la captura de las referencias | Implementado y comprobado en VD4/VD6 (3.ª revisión) | `vigilar_referencias.py`: proceso, progreso y espacio cada 20 s. Con menos de 1 GB libre detiene la referencia y lo declara (`referencia_incompleta` → `indeterminada`). Falso `sin_progreso` en VD4 (reloj desde antes de la generación), corregido en 3e0c73e. **Pendiente:** su comportamiento a lo largo de 49 h (supervisión prolongada) |
| 52 | `cobertura_v2.py` con conexiones persistentes (P2) | Corregido (5d4d51f, 3.ª revisión) | Reparto por posición en el flujo con `bytes_tcp_*` del cliente; 12 pruebas. VD2/VD3/VD4: 416/416 TCP completas, P2 1,00024, 0 E3 por incidente. Extracto saneado de 6 conexiones reproducible en el portátil (0 diferencias). HTTPS: contraste a nivel de bytes TLS, sin código ni cuerpo |
| 53 | El sondeo del SPAN no cubría el margen previo del archivador (30–35 s) | Corregido (80627be) | E3 y VD2 `espejo: indeterminado` por eso. El lanzador espera a que el sondeo cubra ese margen; comprobado en VD3 (0 s indeterminados) |
| 54 | Transferencias de gestión durante una captura | Implementado y comprobado (3.ª revisión) | `transferir.py`: candado `CAPTURA_EN_CURSO` + registro; `transferencias` obligatoria en el dictamen. VD4/VD6: `sin_copias`. Defecto de emparejamiento de la copia externa (VD5 esperaba sin fin, del lado seguro) corregido en 9196712. VD3 sigue `no_aprobada`. **Límite:** solo cubre las copias hechas con la herramienta; el sondeo del SPAN sigue siendo la comprobación independiente |
| 55 | C7 y C9–C13: revisión con evidencia | Implementado (3.ª revisión) | Estaban **pendientes de revisión manual** (`ok: None`), no «sin valor por ser corta» (afirmación corregida). `revisar_criterios.py` + `estado_global`: lo comprobable decide; lo de duración prolongada queda aparte y es obligatorio solo en ≥ 24 h. REVISION-3 §1 |
| 56 | C10: NTP al final de Sensor1 y Clientes | Corregido (5d4d51f) | VD2/VD3 no lo registraban (C10 sin decidir). VD4/VD6 sí |
| 57 | C9: contadores de fin leídos tras las copias del cierre | Corregido (539c48e) | VD4: Δ72 output drops en Gi2/0/19 fuera de la captura (sondeo: 0). Ahora se leen antes de copiar los PCAP de DC1 y srv-dmz; con el sondeo limpio en toda la captura el Δ exterior es informativo |
| 58 | Entradas mínimas y extractos saneados | **Corregido en la 4.ª revisión** | La 3.ª revisión los daba por publicados, pero `.gitignore` excluía `pruebas/`, `capturas/`, PCAP y EVE: solo subieron 15 resúmenes. Ahora: `evidencias/bloque1/entradas-r4/` (texto, con excepciones concretas) y release `bloque1-r4-2026-11-26` (PCAP/EVE filtrados). Ver filas 60–63 |
| 59 | Comprobaciones de duración prolongada (C7 continuidad, C9 contadores, C10 deriva, C11 orden del EVE, C12 volumen 49 h, C13 aislamiento) | Lógica C7/C9/C11/C12/C13 corregida, probada y desplegada; ejecución prolongada pendiente | Antecedente: pendientes incondicionales y texto erróneo sobre rotación V2 a medianoche. La evaluación exige programa/intervalo real de 49 h y evidencia por criterio, sin aprobar por duración; fallo comprobado prevalece sobre falta. La corrección vigente C9/C12 `8c1dc95` está documentada en `BLOQUE4-C9-C12-CORRECCION-2026-11-29.md`; conserva `b29f777` como respaldo y las referencias v2/históricas. C12 sin tiempo/espacio queda indeterminado; C9 0→ausente→3 falla y retiene insuficiencia. C10 mantiene su evaluación por 14 bloques. Falta demostrar los seis criterios en una captura real de 49 h |
| 60 | Extractos PCAP/EVE de VD2–VD6 (Sensor1, srv-dmz, DC1) filtrados al tráfico experimental | Publicados (4.ª revisión) | `captura/extracto_experimento.py`: solo cambian las MAC (seudónimo HMAC, clave privada); tiempos, longitudes, VLAN, cabeceras y carga intactos. Dato añadido: `inicio-captura.json`. Barrido: 0 IP/MAC ajenas |
| 61 | Reproducción del dictamen desde resultados intermedios | **Reproducida desde un clon limpio** (C:\r4, intento 2 con r4; C:\r5, intento 3 con r5) | `reproducir_dictamen.py`: dictamen, estados, motivos, criterios, ocho casos, componente de Suricata de C9 y supervisión frente a la EVE; ausencia o diferencia = NO SATISFACTORIO. El intento 1 falló por rutas largas (registro conservado) |
| 62 | Recálculo de cobertura, extremo, DNS, copias y extracción desde PCAP/EVE | **Reproducido desde un clon limpio** en las cuatro y en P2 (45/45) | `recalcular_desde_capturas.py`. Sin revisión independiente: campos del anillo completo y el análisis de la pérdida de gestión (`entradas-r4/LEEME.md`) |
| 63 | Requisitos del dictamen por tipo de ejecución | Implementado y reproducido; dictamen del piloto pendiente | `estado_global.REQUISITOS`: `verificacion_dirigida`, `piloto_final` y `captura_definitiva`; `lanzar_v2.sh` exige `CF_TIPO_EJECUCION`. La predicción histórica de indeterminación automática por C10/C11 ya no aplica: C10 se calcula de la ejecución y B3 está desplegado. Su resultado real dependerá de V4-a y de la evidencia de ese ID; ausencia/insuficiencia sigue indeterminada |
| 64 | Suricata `capture.kernel_drops` | **Medido** (5.ª revisión): presente, Δ 0 en VD2–VD6 | La afirmación «no medible» era falsa: `stats.log` omite los contadores a 0 (`null-values: no`) y la EVE dedicada `v2/eve.json` los escribe. Suricata 7.0.3, AF_PACKET en ens37, sin reinicios. `suricata_stats.py` + C9; stats originales y procedencia en `evidencias/bloque1/suricata-r5/` |
| 65 | Vigía: reinicio de Suricata ocultaba descartes posteriores | Corregido (88c380d) | Tras un reinicio comparaba con el valor anterior. Ahora invalida el tramo (`reinicio_suricata`) y rehace la base; registra `kernel_drops_estado` (presente/ausente/sin_stats/lectura_fallida) sin convertir ausencias en 0 |
| 66 | Reproducción desde una carpeta vacía en Windows | Comprobada (intentos 2 y 3) | Exige `git clone -c core.longpaths=true` en una ruta corta. Registros en `entradas-r4/` y `suricata-r5/` |
| 67 | Suficiencia temporal de los stats de Suricata | Corregido (6.ª revisión, 2a3478b) | El periodo del archivador debe quedar acotado: una muestra en o antes del inicio y otra en o después del fin, huecos ≤ 16 s y uptime continuo. Si no, `insuficiente` (C9 None), nunca 0. Las muestras salen de la EVE dedicada completa (`suricata_stats.py ventana`, en `cerrar_v2.sh`). Vigía: lectura de más de 20 s = `obsoleta`. VD2–VD6 acotadas, Δ 0 (`suricata-r6/`) |
| 68 | Descartes de Suricata y C7 | Corregido (6.ª revisión) | Un Δ > 0 o un reinicio de Suricata es fallo de C9; C7, que mide el PCAP del anillo, ya no lo decide. Conciliado en PROTOCOLO §10, C9, el vigía y `estado_global`; un incremento tras la última supervisión lo detecta C9 |
| 69 | `dictamen_casos.py`: salida dentro de las pruebas | Corregido (6.ª revisión) | Rechaza, con rutas resueltas y antes de copiar, una salida igual al origen o dentro de él. Tiene pruebas que no crean nada |
| 70 | Valores publicados que deciden el dictamen con traza privada | Documentado (REVISION-6 §4) | Corrige «ninguno decide el dictamen» (REVISION-5 §5, `entradas-r4/LEEME.md`). La comprobación A recalcula el dictamen desde esos valores; no los verifica |
| 71 | Suricata: continuidad sin `uptime` | Corregido (7.ª revisión, f0f10e8) | Una sola muestra sin `uptime` deja la continuidad sin verificar: `insuficiente` (C9 None), nunca `presente`. Vigía: `sin_uptime` no vale como lectura, pero un aumento invalida; un `uptime` que salta también es reinicio |
| 72 | Suricata: pérdida demostrada con evidencia insuficiente | Corregido (7.ª revisión) | Evaluación por intervalos. Un aumento dentro del periodo es fallo aunque falte evidencia (manda sobre la indeterminación). Un aumento solo en un intervalo que cruza un borde queda como `perdida_no_localizada` (C9 None). Pruebas del componente y del dictamen global sobre una copia de VD4 |
| 73 | Paso de stats en `cerrar_v2.sh` | **V4-b técnica superada; V4-a pendiente** | Reintentos solo si falta la muestra posterior; rc 0/3/4/5 registrados sin parar el cierre. V4-b se repitió en Sensor1 desplegado con 2,8 GB/22 051 stats, lectura 15,284 s, paso 16,876 s, RSS 39 452 KiB, cuatro intentos 88,060 s; muestras antes, durante y después con Δdescartes 0, PID estables, sin reinicios (`evidencias/bloque4/preparacion-2026-11-28/`). V4-a sigue pendiente de cierre completo del piloto autorizado |
| 74 | Fallo de la suite de r7 (175 s) sin identificar | **No recuperable**; registro automático desde r8 | Solo se guardó la última línea (`Select -Last 1`, sin cache de pytest). No se atribuye. `tests/conftest.py` escribe ahora en cada pasada la traza completa de cada fallo, todas las pruebas y un resumen (REVISION-8 §1) |
| 75 | Pruebas del sondeo inestables con carga | Corregido (r8) | Causa en las trazas: el plazo de 0,35 s de la prueba de timeout se aplicaba también a la conexión de cada switch falso nuevo, y la ventana fija se agotaba. `sondeo_span.py` 1.1 con `--tiempo-max-conexion-s` (por omisión, el de respuesta); la prueba exige el guion completo y amplía la ventana si no. Antes 1/8 y 3/7 fallidas; después 0/8 y 0/8 con 14 y 42 procesos de carga. La mutación sin reconexión falla |
| 76 | `suricata_stats.py ventana`: 1,04 GB de memoria con 449 MB de EVE | Corregido y desplegado (`268083b`); V4-b técnica superada | El código incremental tiene SHA-256 `dd8384c2…0814d3a` en bastión, Sensor1 y Clientes. Con EVE sintética de 2,8 GB, pico 39 452 KiB y salida con hash esperado; persiste pendiente el cierre completo y el volumen real de la captura definitiva. `BLOQUE4-PREPARACION-2026-11-28.md` |
| 77 | Política de rotación y vigilancia de la EVE V2 | Configuración vigente y ruta consumida comprobadas; crecimiento/continuidad en ejecución pendientes | Suricata escribe `filename: v2/eve.json`; lanzador, vigía y cierre consumen `/var/log/suricata/v2/eve.json`. `logrotate.d/suricata` solo cubre el nivel superior, por lo que V2 no rota automáticamente en piloto ni 49 h con esta configuración; el EVE principal sí. Inodo estable y +124 454 B en 60 s, medición puntual sin tráfico V2; no extrapolar. `BLOQUE4-POLITICA-EVE-2026-11-29.md`, evidencia de solo lectura y controles/aceptación allí descritos |
| 78 | «tcpdump-ring inactivo» (7.ª revisión) | Aclarado (r8) | La unidad no existe (`not-found`), así que `is-active` da `inactive`. El anillo es `ppi-motor-capture` (activo desde el 23-nov, 0 reinicios, 0 descartes). El preflight ya la comprobaba; se añade `sensor1_anillo` (PCAP < 15 s) y `operacion/comprobar_parado.sh` sustituye al guion improvisado |

## Actualización de la integración B1–B3 (27-nov, hora de Lima)

- **Filas 21 y 37, estado al 27-nov:** la deduplicación V2 y el reanálisis del Bloque 3 estaban implementados; sus referencias de VD2, VD3, VD4 y VD6 estaban publicadas en `evidencias/bloque3/deduplicacion/`. En esa fecha seguían pendientes el despliegue del commit integrado y su comprobación dentro del cierre completo. El modo histórico de r4 conserva la deduplicación anterior. **Actualización vigente:** el despliegue B1–B3 se verificó después; solo falta V4-a con datos del piloto (filas 21 y 37).
- **Filas 61, 62 y 66:** el comando vigente de reproducción aplica también B3. El faltante del clon publicado se corrige con 32 entradas y `SHA256SUMS`; la comprobación desde un clon remoto limpio se registra en `BLOQUE1-BLOQUE3-INTEGRACION-2026-11-27.md`. Los extractos filtrados no permiten comprobar de forma independiente el anillo completo privado.
- **Filas 73 y 76:** el intento r8 fallido por RSS (1 686 068 KiB) y la primera corrección B1–B3 se conservan. La repetición desplegada de V4-b con EVE sintética completa de 49 h, 22 051 stats y 2,8 GB aprobó tiempo, memoria, hash y contadores concurrentes (Δdescartes 0). La capacidad local provisional de la fila 16 ya supera 69 GB; no demuestra el volumen real ni un cierre integrado. V4-a y el C12 definitivo siguen siendo requisitos anteriores a las 49 h, según `BLOQUE4-AMPLIACION-SENSOR1-2026-11-28.md`.

## Actualización vigente (29-nov, sin iniciar piloto)

- **Despliegue y reproducción:** el código/referencias C10 vigente `e5b5de0` está desplegado y cotejado en los tres equipos, con respaldos; clon limpio: 365 pruebas y 41 subpruebas, 469 hashes sin diferencias y `GLOBAL SATISFACTORIO`. `BLOQUE4-C10-PRECEDENCIA-REPRODUCCION-2026-11-29.md`. La consulta EVE de esta fecha fue de solo lectura; no cambia el código operativo ni requiere redepliegue.
- **Filas 7, 25:** los factores V3 y las siete jornadas están definidos y contrastados; sus tasas, niveles y transiciones observadas siguen pendientes del piloto y de las 49 h. Los factores de la propuesta anterior quedan como antecedente, no como configuración vigente.
- **Filas 15, 44, 59, 77:** V2 lee su EVE dedicada sin rotación programada. La continuidad y capacidad se decidirán por los registros de cada ejecución. Las frases históricas sobre rotación de V2 a medianoche no describen la configuración actual.

## Preparación posterior del diagnóstico (30-nov; sin prueba dirigida ni 49 h)

La [matriz vigente](MATRIZ-B1-B4-V4A-2026-11-30.md) y el
[protocolo/registro](BLOQUE4-PREPARACION-DIAGNOSTICO-C10-2026-11-30.md)
actualizan R1.2, R1.4, R1.6 y R2.5. El almacenamiento local de srv-dmz es
**preparación comprobada**; el espacio de los tres equipos y el consumo real
deberán revalidarse en un futuro preflight y durante las 49 h. El diagnóstico
C10 por cinco tramos tiene **programa y semillas definidos**, pero su medida
NTP común no pasa la puerta de precisión y la ejecución requiere autorización
separada. El registro de intervalos y conteos del piloto está publicado;
entrenamiento/calibración/desarrollo reales, ataques y A/B siguen pendientes.
El dictamen histórico del piloto no cambió.

## Corrección longitudinal posterior (29-nov; sin piloto ni 49 h)

La fila 59 cambia de estado preparatorio: C7/C9/C11/C12/C13 ya no dejan pendientes incondicionales en una captura completa con evidencia. La prueba sintética de 49 h cubre el caso positivo, evidencia ausente/parcial, fallo observado con otra falta y efecto global; no acredita la ejecución definitiva. El vigía añade aislamiento periódico de solo lectura y el archivador concilia su última pasada EVE en `volumen.jsonl`. Referencias nuevas, pruebas, despliegue y hashes constan en `BLOQUE4-CRITERIOS-PROLONGADOS-2026-11-29.md`; se conservan los intentos fallidos y los originales.
