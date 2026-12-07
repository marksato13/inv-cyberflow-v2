# Comprobación ACOTADA-R3-20261207: aprobada

Mark autorizó dos cosas después de ACOTADA-R2:

- corregir la coordinación del supervisor;
- realizar **una** comprobación nueva de ≤240 s, con identidad y permiso nuevos.

Se ejecutó una sola vez y **aprobó**. No hubo reintentos ni perfiles, no se continuó a otra hora y las 49 h no
se iniciaron.

ACOTADA-R2 y su dictamen («no aprobada», `tanda_no_conforme`) se conservan sin cambios en
[`comprobacion-acotada-r2-2026-12-07`](../comprobacion-acotada-r2-2026-12-07/). Sus candados (el histórico y el r2)
siguen consumidos: no se borraron ni se rearmaron.

## Qué se corrigió (commit 9ee15e0)

| Carrera | Antes | Ahora |
|---|---|---|
| Auditoría NTP en +164 | Se auditaba en cuanto t ≥ 164, aunque la última lectura de identidad VIP fuera de +162,157. En R2 eso dio `identidad_no_acreditada`. | `decidir_tanda`: desde +164 la auditoría queda **pendiente** solo si todo lo observado es conforme y únicamente falta la lectura que cubre +164. Deciden de inmediato: un cambio de MASTER o de daemon, una lectura inválida, un hueco, una fila corrupta, un NTP no apto o un fallo simultáneo. Decidir en +168 (FIN_TANDA) o después es fallo. Todo queda en `auditoria-espera.json`. |
| Cierre: vigilantes frente a la espera del supervisor (+204) | Los vigilantes terminaban en +203. El de VIP podía salir hasta ~+205,2, pasada la espera del supervisor. Ningún cierre en vivo lo había alcanzado todavía. | Los vigilantes terminan en +201; la observación sigue exigiendo cubrir +8..+200. El vigilante de VIP ya no duerme más allá de su plazo. |
| Última línea de un vigilante | Una fila a medio escribir se tomaba por ilegible. | Se usa la última fila completa. Sin ninguna fila completa, sigue siendo ilegible. |

**Identidad nueva:**
- auxiliar `cf-captura-acotada-r3` (sha `779f712a…`), con estado `/var/lib/cyberflow-acotada-captura-r3`;
- lo instaló Mark como root con `instalar_acotada_r3_sensor.py` (sha `bda4943b…`), que verifica que el auxiliar r2,
  su regla y su candado consumido siguen intactos;
- fuentes NTP renovadas con respaldo nuevo: Sensor 10.10.60.46/32 y DC1 10.10.10.46/32. Las de R2 se revirtieron
  conservando su respaldo.

**Los criterios no cambian:** captura +8..+200, NTP +48..+160, DNS +48..+172, tanda hasta +168, cierre hasta
+210 y máximo de 240 s. Tampoco cambian C10 ni el lanzador (`b778ab42…`, el mismo de R2).

**Pruebas antes del despliegue** (`tests/test_acotada_r3.py`):
- regresiones de lectura posterior válida, llegada fuera de plazo, ausencia, cambio de MASTER o daemon, archivo
  incompleto y fallo simultáneo;
- simulación del supervisor completo con la cadencia real de R2 y los extremos del cierre: vigilantes en +203,99 y
  en +204,01, cierre hasta +209,9 y pasado de +210, parada pasada de 240 s, y el plazo antiguo de +203.

Resultado: 571 passed y 12 skipped en Windows; 60 pruebas OK en el bastión con Python 3.13.5.

Latencia medida del cierre real: scp de 7 ficheros en ≤1,06 s y 4 consultas ssh en ≤1,23 s.

## Resultado

| | |
|---|---|
| T0 | 2026-12-07 21:42:27 UTC |
| Preflight | rc 0, sin pendientes; supervisor invocado en T0−40,0 s tras revalidar |
| NTP | 8/8 válidas por equipo; pfSense vio 8 consultas y 8 respuestas por fuente, solo desde 10.10.60.46 (`vmx3.60`) y 10.10.10.46 (`vmx3.10`) |
| Espera de identidad | pendiente en +164,047 (76 lecturas; la 76.ª en +161,927); apta en +164,178 (la 77.ª en +164,073) |
| Auditoría NTP | `integra_sin_cota_fisica`, sin insuficiencias; identidad VIP `valido` (pfSense-A MASTER y pfSense-B BACKUP, sin cambios) |
| Anclas DNS | 32/32 correctas, de +48 a +172, emparejadas en ambas referencias |
| Captura Sensor1 | completa de +8,0 a +200,158: 128 tramas (2 tramos VLAN por ancla), 0 descartes, log = PCAP |
| Captura DC1 | completa de +8,0 a +200,074: 64 tramas, 0 descartes |
| Vigilantes | Sensor1: `observacion_completa`, 201 lecturas hasta +201,202. DC1: `observacion_completa`, 202 lecturas hasta +201,653. |
| C10 | ok, sin evidencia faltante. \|desfase aparente\| mediano de las anclas: 0,371 ms (32). DC1–Sensor1: 0,268 ms (64 pares). Umbral de ambos: ≤5 ms. |
| Cierre | ok: 32 anclas, sin errores de cobertura, sin ambiguos |
| Duración | 204,70 s de pared y monotónica, por debajo de 240 |
| Parada | coordinada ok; después `comprobar_parado`: parado, 0 fallos, V1 activo. Candados r3 y r2 consumidos. |

## Límites

- Es **una** comprobación de 240 s. No dice nada sobre la deriva durante las 49 h: C10 la marca en
  `requiere_duracion_prolongada`.
- La auditoría NTP acredita la integridad de las 8+8 consultas y la identidad de las VIP, pero **no** una cota
  física (`estado_tanda: cota_fisica_no_acreditada`, `incertidumbre: no_acotada_fisicamente`).
- Los desfases DNS de C10 son desfase aparente: reloj más latencia. No se resta ningún offset.

## Qué se publica

- **`lanzamiento/`:** copias de los originales.
  - Los directorios personales se sustituyen por `/home/ROL`.
  - `procedencia.json` da el sha original de cada fichero y el tratamiento aplicado.
  - `lanzamiento/ejecucion/` contiene los intermedios y la salida de C10.
- **`vigilante-vips-proyeccion.jsonl`:** omite `raw` y `stderr` (salida completa de ifconfig y sockstat de
  pfSense). Conserva lo que usa el validador.
- **`proyeccion-capturas.json` y `anclas-proyeccion.jsonl`:**
  - una fila por trama, con VLAN, 5-tupla, TTL, ID y sha de la carga;
  - anclas sin bytes DNS, con el sha de la consulta y de la respuesta.
- **Privados**, porque las respuestas DNS llevan la SOA de la zona interna: los PCAP (incluida la copia del cierre),
  `anclas.jsonl`, `dns.jsonl`, el `vigilante-vips.jsonl` completo y los `previa-*.json`. Su sha256 está en
  `originales-privados-sha256.json`.

## Reproducción

Desde la raíz de un clon limpio, con Python 3.10 o superior y la biblioteca estándar:

```
python evidencias/bloque4/comprobacion-acotada-r3-2026-12-07/reproducir.py
```

Primero verifica `SHA256SUMS`. Después recalcula `resumen.json` con el código real y lo compara byte a byte. Debe
imprimir `{"hashes_ok": true, "malos": [], "resumen_identico": true}`.

**Recalculado públicamente:**
- las dos decisiones de la espera con `decidir_tanda`;
- la auditoría NTP, idéntica a la publicada;
- el cierre de los vigilantes, idéntico;
- C10 con `revisar_criterios.c10` sobre los intermedios publicados, idéntico;
- los conteos, los intervalos, el emparejamiento y las duraciones.

**Con los originales privados:**
`reproducir.py --originales <privado/lanzamiento> --verificar` regenera las proyecciones y vuelve a ejecutar
`cierre_acotada.evaluar` desde los PCAP. Resultado: proyecciones idénticas, y `c10.json`,
`calidad-contraste-dns.json` y `cobertura.json` idénticos.

**Cotejado y no recalculable sin acceso:** el estado administrativo de los equipos y la parada verificada.

No se continúa a otra hora ni a las 49 h. La siguiente decisión es de Mark.
