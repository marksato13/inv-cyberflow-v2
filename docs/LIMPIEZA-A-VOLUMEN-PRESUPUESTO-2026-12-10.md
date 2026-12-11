# Limpieza del grupo A, volumen de datos del bastión y presupuesto de 49 h (v3) — 10/11-dic

Orden de Mark (10-dic): aprobado **solo el grupo A** de la lista fijada en `b51da51`. No se aprobaron el grupo B ni la retirada de los siete conjuntos archivados.
Las 49 h siguen **sin autorización**. No se ha repetido ninguna hora integrada.

Horas en UTC. El 11-dic 00:24 UTC son las 19:24 del 10-dic en Perú.

## 1. Limpieza del grupo A

**Método**
- Se partió de la lista exacta de `b51da51` (`lista-eliminacion-propuesta.tsv`, filas `A`). No se usaron patrones: 42 rutas en el bastión y 44 en Sensor1.
- `limpiar_grupo_a.py` revalida cada ruta en el propio equipo justo antes de borrarla:

| Clase | Qué se revalida |
|---|---|
| `codigo-*` | Cada fichero, sin contar `__pycache__`, tiene el mismo SHA-256 que las huellas del 08-dic. Esas huellas ya eran idénticas a `git archive` del commit, y el commit está en GitHub. Además, `VERSION` coincide con el valor guardado en `versiones-*.tsv`. |
| `.tar` internos | SHA-256 y tamaño iguales a los registrados. |
| Scripts propios | SHA-256 igual a la copia publicada. |
| Carpeta de pruebas | Sin cambios posteriores al 08-dic. |
| Todas | Ningún proceso visible con `cwd`, fichero abierto o línea de órdenes dentro de la ruta. |

**Ejecución**
- Primero se hizo una simulación (`simulacion-*.json`): 86 de 86 rutas revalidadas y 0 excluidas.
- Después se ejecutó el borrado (`registro-*.json`): 86 de 86 rutas eliminadas y ninguna excluida por cambio.

| Equipo | Eliminado | Bytes aparentes | Recuperado (df) | Libre después |
|---|---|---|---|---|
| Bastión, raíz | 40 `codigo-*` y 2 temporales propios | 2,745 GB | **2,835 GB** | 3,78 GB |
| Sensor1 | 40 `codigo-*`, `bateria-vivo.tar`, `fb-complementaria.tar` y 2 temporales propios | 4,729 GB | **4,819 GB** | 136,68 GB |

- Ficheros revalidados: 28 437 por equipo en los `codigo-*`.
- `VERSION` coincidió en 40 de 40 directorios por equipo. Su contenido queda en `versiones-*.tsv`.

**Qué se conserva, sin tocar**
- El `codigo` activo.
- Las excepciones no reconstruibles: `codigo-a5c70ab`, `codigo-antes-v3-20261125` y `codigo-desconocida`.
- Las carpetas `bateria/` y `fb-complementaria/`, de las que los `.tar` eran copia.
- La evidencia única, el CSV activo, los journals, los respaldos EVE y las carpetas de otros proyectos.

Tras el borrado los servicios seguían activos: `ppi-motor`, `ppi-dashboard`, `ppi-motor-capture`, `ppi-publicar-feed-v2`, `ppi-via-rapida@ens37` y `suricata`.

Evidencia: `evidencias/bloque4/limpieza-grupo-a-2026-12-10/`.

## 2. Volumen de datos del bastión (`/srv/cf-datos`)

Las salidas, las copias intermedias y los temporales del supervisor y del lanzador van ahora a `/srv/cf-datos`: sda3, ext4, `LABEL=cf-datos`, 80 GB. Ya no van a la raíz del bastión (19 GB).

**`operacion/volumen_datos.py`, una única fuente para estas comprobaciones**
- `/srv/cf-datos` es un punto de montaje según `/proc/self/mountinfo`, con un dispositivo distinto del de `/`, sistema `ext4` y en `rw`.
- `/dev/disk/by-label/cf-datos` apunta al dispositivo montado.
- Una escritura de prueba con `O_EXCL` y `fsync` se relee idéntica y se borra.
- Hay espacio libre por encima del mínimo: 4000 MB para 49 h tal cual, 600 MB para una hora.
- Si cualquier condición falla: rc 4 y no se crea ni se escribe nada. No hay alternativa.

**Por qué el montaje es obligatorio**
- `fstab` monta el volumen con `nofail`. Si sda3 no montase al arrancar, `/srv/cf-datos` sería una carpeta vacía de la raíz.
- Sin la comprobación de montaje, las salidas volverían a la raíz sin que nadie lo notara.

**Consumidores**

| Fichero | Cambio |
|---|---|
| `lanzar_v2.sh` | `E=$EJ/$ID` con `EJ=…/volumen_datos.py ruta ejecuciones`. Si falla, sale con rc 4 antes de crear nada. `TMPDIR=/srv/cf-datos/tmp`. |
| `cerrar_v2.sh` | Las ejecuciones anteriores al 10-dic se cierran donde están (`~/cyberflow-v2/ejecuciones/<ID>`, que ya existen). Las nuevas, solo en el volumen y tras comprobarlo, con `TMPDIR` en el volumen. |
| `hora_controlador.py` | Antes de `mkdir` exige que el volumen sea conforme y que el directorio del intento esté dentro de él. Si no, sale con rc 4 sin crear nada. Exporta `TMPDIR`, guarda `volumen-datos.json` y detecta `<ID>` en `/srv/cf-datos/ejecuciones`. |
| `preflight_hora.py` | La comprobación `almacenamiento` usa `volumen_datos.comprobar` y además exige que el directorio esté dentro del volumen. Sustituye a `df ~`. |

En `~/cyberflow-v2` quedan solo ficheros de coordinación de bytes: el candado `CAPTURA_EN_CURSO` y `transferencias.jsonl`.

**Pruebas**
- `tests/test_volumen_datos.py`: 11 casos.
  - Conformes: volumen conforme; la subcarpeta se crea solo si todo es conforme; `dentro`.
  - No conformes, todos sin vuelta a la raíz: sin montar (no se escribe nada), `tmpfs`, mismo dispositivo que la raíz, `ro`, etiqueta de otro disco, sin espacio, escritura denegada, subcarpeta desconocida.
- `tests/test_coordinacion_referencias.py` ahora exige el volumen antes del `mkdir` y prohíbe `E=$HOME/…/ejecuciones`.

**Prueba real en el bastión** (11-dic 00:3x UTC)

| Raíz probada | Resultado |
|---|---|
| `/srv/cf-datos` | Conforme: sda3 8:3 frente a la raíz 8:1, etiqueta → `/dev/sda3`, rw, escritura correcta, 79 629 MB libres |
| `/home/gadmin` y `/srv` | No conforme: no son montaje |
| Mínimo imposible | rc 4 |

`bash -n` de los dos guiones: sin errores.

**Despliegue.** El código está en el repo. **No se ha desplegado** en `~/cyberflow-v2/codigo` del bastión: se hará con `desplegar_codigo.sh` junto con la segmentación (§3), cuando Mark lo ordene.

## 3. Lectura incremental (hecha) y segmentación (no integrada)

### Lectura incremental

**Problema.** Con 49 h, `vigilante-vips.jsonl` llega a 1,05 GB (8 813 B por fila y 2 437 filas por hora). Tres sitios lo leían entero, varias veces por segundo:
- `hora_integrada.decidir`, cada 0,1 s desde +116;
- `hora_integrada.comprobar`;
- `ejecutar_supervision_c10.vigilantes_sanos`, en cada `sanos()`.

El cierre de la serie también lo cargaba completo.

**Cambios**

| Fichero | Cambio |
|---|---|
| `validar_reloj_vips.py` | `validar` pasa a un acumulador (`_Identidad`) con el mismo resultado. Las 27 pruebas de `test_acotada_r3.py` y `test_ntp_dos_vip.py` dan lo mismo con el original y con el nuevo. Esta parte la propuso OpenCode; la verifiqué yo. |
| `hora_integrada.py` | `SerieVips` / `serie_vips()`: un lector por proceso y por fichero. Solo lee las filas nuevas terminadas en salto de línea y conserva el estado acumulado, la última fila y el número de filas; nunca una lista de filas. |
| `ejecutar_supervision_c10.ultima_linea` | Lee desde el final del fichero. |

`SerieVips` mantiene la misma semántica que la lectura íntegra:
- Si el fichero se sustituye o se trunca, o la última fila ya consumida no coincide, se relee desde el principio.
- Una fila ilegible falla en esa llamada y en todas las siguientes.
- Un fragmento final sin salto es una escritura en curso.

`decidir`, `comprobar` y el cierre de la serie (`serie-identidad.json`) usan este lector.

`observacion_intervalos.comprobar_archivo` (sensor y dc1) ya era incremental y no cambia.

**Pruebas.** `tests/test_lectura_incremental.py`:
- 6 series aleatorias escritas a trozos (también a mitad de fila), con huecos, retrocesos, reinicios de ntpd, filas ajenas, no-objeto y errores de consulta. En cada paso el dictamen es idéntico a `validar(lineas_completas(...))` para tres ventanas.
- Fila ilegible.
- Fichero sustituido y truncado.
- `ultima_linea` comparada con la implementación original en 7 contenidos: vacío, sin salto, con BOM, filas de 30 KB y 200 KB, y fila parcial.
- Coste por llamada: menos de 50 ms y menos de 512 KB, sin crecer con el tamaño.

Batería completa: **650 superadas y 12 omitidas.**

**Ensayo en el bastión** (`bench-vips-49h.json`): fila real del 06-dic repetida a 21,5 MB/h. Se generó en `/srv/cf-datos/tmp` y se borró después.

| Tamaño | Lectura íntegra (antes) | Incremental: primera pasada | Incremental: cada llamada |
|---|---|---|---|
| 1 h (21 MB) | 0,24 s, RSS 90 MB | 0,16 s, 18 MB | 0,17 ms |
| 4 h (86 MB) | 0,90 s, RSS 304 MB | 0,62 s, 18 MB | 0,17 ms |
| 8 h (172 MB) | 1,81 s, RSS 591 MB | 1,25 s, 18 MB | 0,17 ms |
| 49 h (1,05 GB) | no se ensayó: unos 3,6 GB de RSS por extrapolación, y el bastión tiene 2 GB | 7,6 s, **19 MB** | **0,16 ms** |

Antes, una lectura íntegra de 49 h repetida cada 0,1 s era inviable. Ahora la memoria es constante y cada llamada cuesta 0,16 ms.

### Segmentación por horas en `.gz`: NO integrada (decisión pendiente)

**Por qué no está hecha**
- Se encargó primero a Codex y luego a OpenCode, y los dos se quedaron sin créditos o sin uso a mitad del trabajo.
- OpenCode dejó un escritor parcial, sin revisar, en la rama local `orq/serie-segmentada-49h-oc` (`operacion/serie_segmentada.py`): segmentos horarios **sin comprimir** y sin integrar en el supervisor.
- Integrarlo cambia el formato que leen cuatro consumidores del contrato validado (ACOTADA-R3 / hora_integrada_v1). No se puede probar en el laboratorio sin una hora integrada, y no está autorizada.

**Por qué no bloquea el espacio.** Con `/srv/cf-datos`, la salida tal cual de 49 h en el bastión es de 3,1 a 3,3 GB frente a 79,6 GB libres: queda el 96 % del libre de partida. Segmentar ya solo serviría para comprimir.

**Propuesta, de menor riesgo.** Comprimir al cerrar: `gzip` de los `vigilante-*.jsonl` terminados, con un manifiesto SHA-256 del contenido en claro y del `.gz`, verificar la descompresión y solo entonces borrar el original. No toca la escritura en vivo. Queda a la espera de la decisión de Mark.
## 4. Medición del cierre

Se repitió el análisis de cierre (paso 5 de `cerrar_v2.sh`, los 10 pasos con los mismos argumentos) sobre una **copia** de `V2-HORA-INT-20261207T232800Z` en Sensor1:
- carpeta nueva, borrada al terminar;
- capturas originales solo en lectura;
- `nice` 19 e `ionice` clase 3, y muestreo de disco cada segundo.

Script: `evidencias/bloque4/medicion-cierre-2026-12-10/medir_cierre.sh`. Resumen: `cierre-resumen.json`.

**Resultados**
- Los 10 pasos dieron rc 0.
- Las salidas comparadas son **idénticas** (SHA-256) a las del cierre original: `fronteras.json`, `cobertura.csv`, `ventanas_meta.csv` y `calidad-copias-espejo.json`.
- Duración total: 800 s. Los pasos largos son `extraer` (345 s) y `verificar` (299 s).
- RSS máximo: 226 MB en `calidad_extremo`. El límite de `cerrar_v2.sh` es `ulimit -v` de 4 GB.
- Las herramientas leen los `.pcap.gz` en streaming: no descomprimen a disco.

| Concepto | Bytes |
|---|---|
| Entradas copiadas (generador y registros) | 98,1 MB, ya contadas en «pruebas» |
| Salidas del análisis | 9,7 MB |
| Pico de la carpeta de trabajo por encima de sus salidas finales | 7,7 MB |
| Pico de `/tmp` sobre el inicio | 3,7 MB |
| **Temporales del cierre por hora de captura** | **11,4 MB** |

**Presupuesto.** La cota anterior suponía descomprimirlo todo: 20,4, 36,5 y 56,1 GB en 49 h. Se sustituye por 11,4 MB/h × 49 h × factor de carga × margen 2, que da **1,1, 2,0 y 3,1 GB**.

**Límites de la medición**
- Es la carga de una hora. No se ha medido si la memoria de `verificar` o `calidad_extremo` crece con 49 h de capturas: si crece de forma lineal, se acercaría al `ulimit -v` de 4 GB. Queda como riesgo.
- La duración, extrapolada de forma lineal, sería de unas 11 h de cierre con `nice`.

**Fallo propio.** Al recoger la evidencia, la copia de `muestras.jsonl`, `pasos.jsonl` y `time-*.txt` falló (una expansión `{…}` que `scp` no resuelve en el remoto), y el mismo comando borró la carpeta de trabajo. Esos tres ficheros crudos **se perdieron**. Se conserva el resumen completo que el script calculó a partir de ellos (picos, RSS, rc, duraciones y la comparación de igualdad).

## 5. Revisión de la tasa del CSV de V1 (`multilayer-v3.csv`)

`tasa_csv.py` lee `multilayer-v3.csv` en streaming, en Sensor1 y solo en lectura, y suma bytes y filas por hora de `window_end_utc`. Se publican solo agregados por hora (`tasa-csv-20261211.json`); ninguna fila.
- Datos: 1 429 horas, del 2026-09-27 al 2026-12-11. 0 filas ilegibles.

| Periodo | Media MB/h | Mediana | p95 | Máximo | Filas/h |
|---|---|---|---|---|---|
| Todo | 2,67 | 2,52 | 4,67 | 5,49 | 6 176 |
| Últimos 30 días | 3,90 | 3,92 | 5,04 | 5,49 | 9 022 |
| Últimos 7 días | 3,42 | 3,50 | 3,69 | 4,36 | 7 915 |
| Hora integrada del 07-dic | 4,25 | — | — | 4,36 | 9 850 |

Además, `stat` el 11-dic 00:24–00:32 UTC en reposo: 3,35 MB/h.

**Conclusión.** Las tasas del presupuesto se mantienen: 4,36 (media), 6,54 (p95) y 8,72 (pico) MB/h. Las tres están por encima de todo lo observado en 1 429 h (máximo 5,49). El CSV de 49 h queda entre 0,21 y 0,43 GB y no condiciona el presupuesto. El CSV y su servicio no se tocaron.

## 6. Temporales perdidos por los reinicios del 09/10-dic: consecuencias

Los reinicios vaciaron `/tmp` en el bastión y en Sensor1 antes de archivarlos. Se revisó, uno a uno, qué se perdió y qué consecuencia tiene:

| Perdido | ¿Era único? | Consecuencia |
|---|---|---|
| `cf-piloto-v4a-extracto-v2.tgz`, en los dos equipos | No | Es el activo publicado en la release `piloto-v4a-2026-11-29`: 262 438 406 B, SHA-256 `76cde7d1…5b58` (comprobado hoy con `gh`). Ninguna. |
| `cf-piloto-v4a-extracto.tgz` (v1) | Sí, como fichero | Lo sustituyó la v2 y no se cita en ningún dictamen vigente. Se puede regenerar: los originales siguen en Sensor1 (`capturas/V2-PILOTO-20261129T204311Z` 373,7 MB y `pruebas/…` 192,9 MB). Sin efecto en resultados. |
| `cf-piloto-stats-relectura.jsonl` | Sí, como fichero | Su resumen (`stats-relectura.json`) y su tiempo están publicados en `evidencias/bloque4/piloto-integrado-2026-11-29/`. Se puede regenerar con `medir-stats-piloto.py`, porque la EVE v2 de Sensor1 empieza el 2026-11-25 y cubre el piloto. |
| `cf-piloto-stats-ventana.jsonl` (bastión) | No | Publicado como `operacion/suricata-stats-ventana.jsonl` (11,9 MB). |
| `cf-verificador-tecnico-piloto/` | Sí, como carpeta | Salida del verificador. Su resultado está publicado (`verificador-tecnico/verificador-salida.txt`) y se puede regenerar con `medir-verificador-tecnico.sh` desde las capturas. |
| `cf-piloto-resumen` (bastión) | Probablemente no | Resumen intermedio. Los resúmenes publicados del piloto lo cubren; no se citaba en ningún documento. |
| `codigo-*.tar.gz` (bastión) | No | Reconstruibles con `git archive`. |

**Conclusión.** No se perdió evidencia única de ningún resultado publicado. Se perdió la posibilidad de comprobar byte a byte los ficheros intermedios de `/tmp`: si hiciera falta, se regeneran desde los originales que siguen en Sensor1.

**Lección aplicada.** Desde §2, los temporales del supervisor y del lanzador van a `/srv/cf-datos/tmp`, que no se vacía al arrancar. Lo que sirva de evidencia no debe quedarse en `/tmp`.

## 7. Presupuesto de 49 h (v3)

Script: `evidencias/bloque4/medicion-cierre-2026-12-10/presupuesto_v3.py`. Resultado: `presupuesto-49h-v3.json`.

**Base**
- v1 (08-dic) más v2 (10-dic).
- Temporales del cierre medidos (§4) en lugar de la cota.
- Libre de partida medido el 11-dic hacia las 01:10 UTC, tras la limpieza del grupo A.
- El bastión escribe en `/srv/cf-datos`.

**Definición de reserva**, explícita: cabe si **necesidad ≤ 0,8 × libre de partida** del volumen donde se escribe. Es decir, al terminar las 49 h debe quedar al menos el **20 % del espacio que estaba libre al empezar**. **No** es el 20 % del tamaño total del disco. Ese otro criterio se calcula aparte, solo como referencia, y también se cumple.

| Equipo y volumen | Escenario | Necesidad 49 h | Libre de partida | Queda tras 49 h (% del libre) | Cabe con reserva | Referencia: ≥ 20 % del total |
|---|---|---|---|---|---|---|
| Sensor1 `/` (207,95 GB) | media | 17,3 GB | 136,66 GB | 119,3 GB (87,3 %) | sí | sí (mínimo 41,6) |
| Sensor1 | p95 | 29,2 GB | 136,66 GB | 107,5 GB (78,6 %) | sí | sí |
| Sensor1 | pico | 43,5 GB | 136,66 GB | 93,2 GB (68,2 %) | sí | sí |
| Bastión `/srv/cf-datos` (83,95 GB) | media / p95 / pico | 3,1 / 3,2 / 3,3 GB | 79,63 GB | unos 76,4 GB (96 %) | sí | sí (mínimo 16,8) |

**Partes de Sensor1 en el escenario pico (GB)**

| Parte | GB |
|---|---|
| Capturas `.pcap.gz` | 22,84 |
| Crecimiento de la EVE v2 | 2,20 |
| Copia de la EVE en capturas | 2,47 |
| Pruebas: registros | 9,16 |
| Pruebas: resto | 2,22 |
| Temporales del cierre (medido) | 3,06 |
| `multilayer-v3.csv` | 0,43 |
| Registros de V1 con logrotate | 0,80 |
| Journal | 0,30 |

**Cambio respecto a v2.** La necesidad en el escenario pico baja de 96,5 a 43,5 GB, porque los temporales del cierre pasan de 56,1 a 3,1 GB. Además hay 4,8 GB más libres por el grupo A.

**Bastión.** Todo cabe en `/srv/cf-datos`. La raíz (3,78 GB libres) solo conserva el código y los ficheros de coordinación.

**Sin cambios respecto a v1.** DC1, Clientes y srv-dmz no estaban en el encargo.

## 8. Pendientes

| # | Pendiente | De quién |
|---|---|---|
| 1 | Decidir la segmentación: integrar el escritor por horas (requiere probarlo en una hora integrada) o comprimir al cerrar (§3, recomendado). | Mark |
| 2 | Desplegar en el laboratorio el código de §2 y §3 con `desplegar_codigo.sh`. Hoy está solo en el repo. | Orden de Mark; lo ejecuto yo |
| 3 | `sudo systemctl daemon-reload` en el bastión: aviso pendiente desde la ampliación del disco. | Mark (sudo) |
| 4 | Riesgo de memoria del cierre con 49 h (`verificar` y `calidad_extremo`): solo se puede medir con capturas largas. | Abierto |
| 5 | Grupo B (7,43 GB de duplicados en el bastión) y retirada de los 7 conjuntos archivados: **no aprobados**; siguen en su sitio. | Mark |
| 6 | Segunda copia independiente, si algún día se quieren retirar los conjuntos archivados. | Mark |
| 7 | Las 49 h siguen sin autorización. No se ha repetido ninguna hora integrada. | Mark |
