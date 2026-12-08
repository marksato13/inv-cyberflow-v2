# Bloque 4 — Corrección de la auditoría CARP/ntpd para 49 h (8-dic-2026)

**La hora HORA-INT-20261207 (`V2-HORA-INT-20261207T232800Z`) conserva su dictamen integrado: `no_aprobada`.**
Falló la auditoría final de eventos (`logs_a_system_giro_no_trazable`). El cierre de datos fue conforme:
C1–C13, 1 632 transacciones y 28 características con paridad.
Evidencia histórica, sin cambios: [`hora-integrada-2026-12-07`](../evidencias/bloque4/hora-integrada-2026-12-07/README.md).
Este documento recoge la corrección y una verificación **complementaria y posterior**.
No se repitió ninguna hora ni se iniciaron las 49 h.

Evidencia y reproducción: [`correccion-auditoria-eventos-2026-12-08`](../evidencias/bloque4/correccion-auditoria-eventos-2026-12-08/README.md).

## 1. Corrección: `auditoria_eventos_v2`

**Qué fallaba.** Las dos auditorías anteriores no seguían más de una rotación de newsyslog:

- `ejecutar_tres_tandas_ntp.leer_eventos` tomaba un marcador (inode y tamaño) al empezar y otro al acabar, y admitía como mucho una rotación.
- Solo miraba `system.log.0`.

Con el syslog remoto caído (punto 4), `system.log` rota cada ~20 min. En la hora rotó 4 veces en A y 3 en B. newsyslog conserva 7 ficheros de 500 KB sin comprimir, unas 2,3 h de retención.

**Qué hace ahora** [`operacion/auditoria_eventos_pf.py`](../operacion/auditoria_eventos_pf.py):

- **Vigilante incremental.** Consulta A y B cada 60 s; con 60 s caben ≥ 6 rotaciones entre consultas antes de perder un fichero. Sigue la cadena completa `base`, `base.0` … `base.6` (también `.gz`, `.bz2` y `.xz`):
  - los ficheros sin comprimir, por inode;
  - los comprimidos, por SHA de cabeza y cola.
- **Lectura remota coherente.** Cada lectura comprueba el inode antes y después (`stat` + `tail -c` + `head -c`).
- **Consultas transaccionales.** Si un fichero rota en medio de la consulta, el estado se restaura y la consulta se reintenta.
- **Conservación incremental.** Cada tramo leído se guarda como un miembro gzip en `tramos.gz`. `tramos.jsonl` registra de cada tramo su SHA-256, fichero, inode, rango de bytes, nº de líneas y primera y última marca de tiempo.
- **Estado atómico.** `estado.json` se escribe de forma atómica.
- **`verificar_almacen`.** Recalcula cada SHA y comprueba la continuidad:
  - dentro de un mismo inode, cada tramo empieza donde acabó el anterior (`desde = hasta`);
  - en un cambio de inode, el tramo anterior llegó al fin del fichero y el nuevo empieza en 0.
- **Incidencias fatales.**

  | Incidencia | Cuándo se marca |
  |---|---|
  | truncado | el fichero mide menos que lo ya leído |
  | sustituido | cambia la cola ya leída con el mismo inode |
  | pérdida | un rotado salió de la retención antes de leerse |
  | desorden entre ficheros | marca de tiempo > 60 s hacia atrás |
  | línea excesiva | línea de más de 64 KB |
  | cadena incoherente | índices no contiguos |
  | lectura incoherente | lectura que no cuadra con el listado |

- **Una ausencia nunca es «cero eventos».** El dictamen es `sin_eventos` solo si se cumplen las cuatro condiciones:
  - la continuidad no tiene ninguna incidencia fatal;
  - el vigilante empezó antes de `desde`;
  - el límite inicial no es posterior a `desde`;
  - hubo una consulta posterior a `hasta` + 2 s.

  Si falta cualquiera, el dictamen es `indeterminado`, con `eventos = None`.
- **Registros ausentes.** `dictamen_dir` exige los 4 registros: `system.log` y `ntpd.log` de A y B. Si falta alguno, el resultado es `indeterminado`.

**Integración en el supervisor** [`operacion/hora_integrada.py`](../operacion/hora_integrada.py):

- **Arranque.** El vigilante arranca con los demás. La hora no empieza hasta que las 4 cadenas tienen fijado su límite inicial.
- **Cierre del preflight.** El supervisor pide una consulta inmediata (fichero `consultar`) y dictamina [inicio, fin del preflight].
- **Cierre de la hora.** Espera a que el vigilante termine con rc 0, tras su consulta final posterior a `vigilancia_hasta`, y dictamina [fin del preflight, `vigilancia_hasta`].
- **Fallos.** Detienen la ejecución:
  - `indeterminado`;
  - `con_eventos`;
  - falta de la consulta posterior;
  - muerte del vigilante.

  Las funciones antiguas de `ejecutar_tres_tandas_ntp` no cambian y siguen reproduciendo la hora histórica.

## 2. Validación offline (49 h, eventos deliberados)

El simulador [`operacion/simulador_newsyslog.py`](../operacion/simulador_newsyslog.py) reproduce lo observado en el laboratorio:

- rfc3164 en UTC−5;
- unas 21 650 líneas/h de `sendto` y unas 5 100 de sshd;
- newsyslog cada minuto, 500 KB y 7 ficheros;
- sin compresión, o con `.gz` o `.bz2`.

Pruebas: [`tests/test_auditoria_eventos_pf.py`](../tests/test_auditoria_eventos_pf.py), 20 casos. Resultados de la prueba de 49 h:

| Medida | Valor |
|---|---|
| Rotaciones seguidas | 175 |
| Líneas leídas | 1 313 397 |
| Bytes leídos | 93,0 MB |
| Consultas | 2 943 |
| Eventos CARP/ntpd inyectados | 60, algunos en el mismo segundo de una rotación y otros 1 s antes |
| Eventos detectados | **60/60**, con su marca exacta |
| Pico de memoria por consulta (tracemalloc) | **1,03 MB** |
| Almacén al cabo de 49 h | **4,41 MB** de tramos + 1,05 MB de índice + 11 KB de estado |
| RSS del proceso de pruebas en Sensor1 | 50 MB |

Casos límite cubiertos:

- **Rotaciones entre consultas.** Se siguen 6 y 7; con 8 se marca `pérdida` y `indeterminado`.
- **Fallos.** Truncamiento, sustitución con el mismo inode, rotado borrado, sustitución de un rotado, carrera entre listado y lectura, evento partido entre consultas y almacén manipulado.
- **Límites del dictamen.** Vigilancia tardía, falta de consulta final y evento fuera de ventana.
- **Bucle `vigilar()` completo.** Con dos pfSense simulados a través de las órdenes ssh reales: consulta a demanda, consulta final sin esperar el periodo y registro esperado ausente ⇒ `indeterminado`.

Las pruebas pasan en tres plataformas:

| Plataforma | Resultado |
|---|---|
| Portátil, Windows, Python 3.13 | 20 + 4 + 27 pruebas |
| Bastión, Python 3.13.5 | 24 en 124 s |
| Sensor1, Python 3.12.3 | 24 en 144 s |

## 3. Reanálisis complementario de la hora (no cambia el dictamen)

**Copia de los brutos.** El 2026-12-08 hacia las 01:54Z se copiaron en solo lectura todos los `system.log*` y `ntpd.log*` de A y B. Los inodes del listado anterior y del posterior a la copia eran idénticos. La cadena de la hora seguía dentro de la retención. Solo se publican los SHA-256 de los brutos.

**Estado inicial.** Se partió de los marcadores históricos `inicio` y `hora-inicio`. Contenían inode y tamaño, pero no hash. La identidad inicial se demostró así:

- el inode sigue presente en la cadena;
- el tamaño actual es ≥ al del marcador;
- en el desplazamiento del marcador hay un salto de línea exacto;
- las marcas de tiempo a ambos lados son coherentes.

**Resultado.** A partir de ahí `auditoria_eventos_v2` siguió la cadena completa hasta la copia:

| Registro | Rotaciones seguidas | Problemas del almacén | [P, H+156] | [D, H+156] |
|---|---|---|---|---|
| A `system.log` | 5 | 0 | `sin_eventos` | `sin_eventos` |
| B `system.log` | 6 (5 desde `hora-inicio`) | 0 | `sin_eventos` | `sin_eventos` |
| A/B `ntpd.log` | 0 | 0 | `sin_eventos` | `sin_eventos` |

`ntpd.log` no se escribió durante la hora: A no cambia desde el 1-dic y B tampoco. El marcador final histórico (`hora-fin`) es coherente con la cadena.

**Ventana filtrada.** La ventana guardada a las 20:14 locales coincide byte a byte con la que sale de la copia de las 20:54:

- A: `09f5bda0…`, 28 470 líneas;
- B: `8b22a9b8…`, 26 789 líneas.

**Lectura.** Con los registros disponibles, la hora no tuvo eventos CARP/ntpd y la cobertura es continua.

**Límites.**

- Es una verificación **posterior**: la hora no la tenía en el momento del dictamen.
- La identidad inicial se apoya en el inode, no en un hash del contenido.

**El dictamen histórico sigue siendo `no_aprobada`.**

## 4. Syslog remoto caído

**Estado de los pfSense** (solo lectura, A y B):

- `<remoteserver>10.10.60.10</remoteserver>` habilitado, con la línea `*.* @10.10.60.10` en `/var/etc/syslog.d/pfSense.conf`.
- 10.10.60.10 es **VM-WAZUH**, el SIEM de otro proyecto (inventario GLPI «Área de Gestión de TI»), y está apagada. El ARP de ambos pfSense muestra `(incomplete) … expired`.
- Cada mensaje produce `syslogd: sendto: Host is down` en el propio `system.log`, unas **21 650 líneas/h**. A eso se suman unas 5 100 líneas/h de sshd de nuestro propio sondeo. El resultado es una rotación cada ~20 min.

**Corrección delimitada.** Solo se presenta; no se aplica: es decisión de Mark y se hace desde la GUI de pfSense.

1. En A, en *Status › System Logs › Settings*, desmarcar *Send log messages to remote syslog server*, o vaciar el servidor 10.10.60.10. Guardar. B lo recibe por la sincronización de configuración; si no, se repite en B.
2. El registro local queda **íntegro**: no se desactiva ningún registro ni se toca newsyslog. No se enciende Wazuh ni se apunta ningún otro equipo de ese proyecto.
3. Comprobación posterior, solo lectura:
   - el ritmo de `sendto: Host is down` baja a 0 líneas/h;
   - el intervalo entre rotaciones pasa de ~20 min a ~50 min, porque queda el sshd propio.
4. Opcional y fuera del alcance mínimo: un colector syslog propio de CyberFlow, por ejemplo en el bastión. Necesita sudo de Mark y, por ser UDP, sería solo complementario.

Aunque se corrija el syslog, newsyslog seguirá rotando durante 49 h. Por eso la corrección del punto 1 es necesaria en cualquier caso.

## 5. Las tres transacciones P4 y el vínculo temporal

**Qué pasó.**

- El calendario fijó D = 23:38:00Z. El generador arrancó en t0_real = D + 3,69–3,86 s según el perfil, con una dispersión entre perfiles de 0,175 s.
- Las 3 transacciones P4 de las 00:38:00–00:38:03Z empezaron en **t = 3 599,5–3 599,8 s** del reloj del propio generador. Están dentro de su hora (< 3 600 s).
- El pipeline ya usa t0_real:
  - `metadatos_v2.arranques` toma el evento `inicio` de cada perfil;
  - C10 toma `real.generador_inicio_epoch`.
- Solo el contador `perfil_tramo` del `reproducir.py` publicado de la hora usaba D. Por eso salía «P4/fuera: 3». **Con t0_real están en P4/T5** y no queda ninguna transacción fuera de tramo.
- El fichero histórico no se modifica. La conciliación está en `vinculo-temporal-hora.json`, junto a los dos conteos.

**Las 55 ventanas «fuera».** Todas excluidas por E5, y ninguna es de la población útil:

- 54 de P1 con cierre entre 23:29:10 y 23:38:00Z, es decir, antes del arranque del generador (t de −534 s a −4 s); 19 de ellas además con E1 `arranque`;
- 1 de P4 con cierre a las 00:38:10Z (t = 3 606,3 s), la que contiene esas 3 transacciones finales.

**Regla fijada para la captura definitiva: `vinculo_temporal_v1`** ([`operacion/vinculo_temporal.py`](../operacion/vinculo_temporal.py), con pruebas):

1. **Calendario.** D es «no antes de». Cada perfil fija su t = 0 con su propio evento `inicio`.
2. **Guardas de arranque.**
   - 0 ≤ t0_real − D ≤ 30 s;
   - la dispersión entre perfiles es ≤ 2 s.
3. **Asignación a tramos.** Tramos C10, bloques y jornadas de las 49 h se asignan **siempre** respecto a t0_real del perfil. También los contadores de publicación.
4. **Fin del programa.** Ninguna transacción empieza en t ≥ `duracion_s`, aunque puede terminar después (`tras_fin_programa`). Las ventanas que cierran después de t0_real + `duracion_s` quedan fuera (E5).
5. **Guarda de captura.** El último paquete archivado debe ser ≥ fin real del generador + 110 s. En la hora fueron +130,5 s.

## 6. Presupuesto de 49 h por equipo

El cálculo está en [`calcular_presupuesto_49h.py`](../evidencias/bloque4/correccion-auditoria-eventos-2026-12-08/calcular_presupuesto_49h.py) y su salida en `presupuesto-49h.json`. Hay tres escenarios de carga, porque la hora fue toda de nivel `base` y el programa de 49 h tiene niveles más altos:

| Escenario | Bruto (GB/h) |
|---|---|
| Media de la hora | 0,417 |
| p95 por minuto, sostenido | 0,746 |
| Pico por minuto, sostenido | 1,145 |

En disco, el PCAP se guarda `.gz` al 40,7 %.

| Equipo | Libre / RAM disponible | 49 h (media / p95 / pico) | Veredicto |
|---|---|---|---|
| **Sensor1** | 110,7 GB / 6,6 GB, 4 vCPU | 35,8 / 62,6 / 95,0 GB | Cabe con reserva ≥ 20 % en media y p95. En pico queda 15,7 GB, menos de la reserva. El pico incluye una **cota no medida** de temporales del cierre (49 × bruto/h). Además, el EVE v2 ya ocupa 1,97 GB y crece sin rotación, 5,5 MB/h en reposo. |
| **Bastión** | **0,95 GB** / 1,37 GB, 2 vCPU, swap ya en 0,51 GB | **Tal cual: 3,1–3,3 GB → no cabe.** Con segmentos `.gz` por hora: 0,26–0,38 GB → cabe. | Los vigilantes escriben 34,2 MB/h sin comprimir en 2 copias. `vigilante-vips.jsonl` se lee **entero** en cada comprobación: a las 49 h serían ~1,05 GB en memoria, lo que no es viable. El auditor de eventos añade unos 11 MB y 1 MB por consulta. |
| DC1 | 34,6 GB / 1,5 GB | 0,34–0,92 GB | Cabe |
| Clientes | 4,6 GB / 1,6 GB | 0,11–0,31 GB | Cabe |
| srv-dmz | 26,2 GB / 1,6 GB, 1 vCPU | 2,6–7,2 GB | Cabe |

Antes de las 49 h hay que resolver dos cosas, ninguna aplicada:

**a) Bastión.**

- Segmentar y comprimir por hora las salidas de los vigilantes.
- Hacer incrementales las lecturas de `vigilante-vips.jsonl` en `hora_integrada` y en el supervisor de 49 h, con desplazamiento guardado en vez de `read_text`.
- Eliminar la segunda copia.
- Liberar espacio. En el home hay ~7,5 GB de campañas antiguas: `cf-e4` 5,0 GB, `cf-vivo-20261112` 2,1 GB, `cf-b4` 0,7 GB… Archivarlas o moverlas es decisión de Mark.

**b) Sensor1.**

- Medir el pico de disco y de RSS del cierre. Se puede hacer offline, re-ejecutando el cierre sobre la hora con muestreo de `df`/RSS, sin tráfico.
- Fijar la rotación o el tope del EVE v2.

## 7. Matriz B1–B4

Se actualizó en [`MATRIZ-B1-B4-V4A-2026-11-30.md`](MATRIZ-B1-B4-V4A-2026-11-30.md), sección «Corte 8-dic».

## ¿Hace falta una comprobación real adicional?

**Sí, una corta, pasiva y sin tráfico V2.** Consistiría en ejecutar solo `auditoria_eventos_pf.py --dir … --hasta-epoch now+3600` desde el bastión contra A y B, durante ≥ 2 rotaciones reales (unos 45–60 min con el syslog como está).

Cubriría lo que la simulación no puede demostrar:

- el `stat -f` y el `tail -c` / `head -c` reales de FreeBSD a través de ssh;
- el comportamiento real de newsyslog, incluida la ventana entre el renombrado y la creación del nuevo fichero;
- la carrera de inodes con escritura real;
- la carga ssh de una consulta por minuto en ambos pfSense;
- la latencia de consulta frente al periodo de 60 s;
- que `verificar_almacen` y `dictamen_dir` den `sin_eventos` con cobertura sobre un periodo real.

No genera tráfico V2 ni toca daemons, NTP ni configuración. Solo lee `/var/log` por ssh, como el sondeo actual.

Requiere la autorización de Mark. No sustituye a una hora integrada: esta, cuando se autorice, debe usar ya `auditoria_eventos_v2`.
