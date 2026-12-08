# HORA-INT-20261207: hora diagnóstica integrada única (V2-HORA-INT-20261207T232800Z)

**Dictamen: hora NO APROBADA.** La generación, la captura y el cierre completo salieron conformes.
Las 24 tandas NTP salieron APTO, C10 se cumplió y las 60 anclas DNS se comprobaron. El supervisor
integrado, sin embargo, no completó su último paso preregistrado, la auditoría de eventos CARP/ntpd
en los `system.log` de los pfSense. El motivo registrado es `logs_a_system_giro_no_trazable`. Por la
regla fijada antes de ejecutar, la hora queda detenida. Se conserva todo, no se repite y no se inician
las 49 h. La atribución física queda **indeterminada**: no hay cotas físicas, sino solo compatibilidad
observacional.

- Código: commit `1ed312a`, rama `codex/revision-ntp-dns-20261206`. Hashes por equipo en `procedencia.json`.
- Programa: `programas/diagnostico-c10-60m.json` (sha256 `3b33964d…`), con 6 perfiles × 5 tramos de 720 s y semillas por perfil.
- Calendario prospectivo (`calendario_hora`, regla `diagnostico_adquisicion_v3`):
  - P = 23:20:00Z. Tandas cada 180 s, con 8 consultas a +0…+112 s (paso 16 s). Decisión de identidad en [+116, +124].
  - 3 tandas previas: P, P+180 y P+360.
  - Generación D = P+1080 = 23:38:00Z; H = D+3600 = 00:38:00Z; 21 tandas en la hora.
  - Vigilantes hasta H+157. 60 anclas DNS a D+30…D+3570.
  - Verificación offline: `calendario-verificacion.json`.

## Resultado

| Comprobación | Resultado |
|---|---|
| Preflight efectivo (13 requisitos) | aprobado; tráfico solo tras `preflight-aprobado.json` |
| Tandas NTP (3 previas + 21) | 24/24 APTO; decisión entre +116,02 y +118,31 s; sin RATE ni pérdidas |
| Vigilantes Sensor1/DC1 [P, H+156] | `observacion_completa`, 5252 lecturas cada uno |
| Serie de identidad VIP | `valido`, 2437 lecturas, sin cambio de ntpd/CARP |
| Generación | completa; 1632 transacciones conciliadas `correcto` (P1 216, P2 589, P3 38, P4 487, P5 62, P6 240); 30/30 celdas perfil×tramo con tráfico |
| Cierre (`cerrar_v2.sh`, una vez) | todos los pasos rc 0; global `aprobada` (alcance de verificación corta) |
| 28 características | esquema ok, sin futuro, paridad con el motor (40 filas, 0 diferencias), 2142 ventanas uno a uno |
| C1–C8, C11b; C7, C9–C13 | todos ok |
| C10 formal | ok; mediana \|desfase\| 0,676 ms (1632 tx); DC1–Sensor1 0,417 ms (510 tx DNS, 1020 pares) |
| C10 auxiliar, 60 anclas desde 10.10.20.20 | ok; 60/60; DC1–Sensor1 0,447 ms; PCAP DC1 íntegro; 0 ambiguas (medida preregistrada, no sustituye C10) |
| Recursos | RSS máx. análisis 201 MB; extracción 5 min 47 s; verificación 4 min 59 s; 0,409 GB/h; bastión 909 MB libres; Sensor1 103 GB |
| **Auditoría de eventos pfSense** | **no completada**: `logs_a_system_giro_no_trazable` |

## Incidencia que detiene la hora

`ejecutar_tres_tandas_ntp.leer_eventos` admite como mucho una rotación de `/var/log/system.log`
entre el marcador de inicio y el de fin. Sigue el inode de inicio solo en `system.log.0`. En los
dos pfSense, `syslogd` registra unas 20 000 líneas `sendto: Host is down` por hora, de un destino
de syslog remoto caído. Eso provoca que newsyslog rote el fichero al superar 500 KB, cada unos
20 minutos. Durante la hora, pfSense A rotó 4 veces y pfSense B 3 veces. La regla no puede seguir
el inode inicial y falla de forma cerrada.

Esta es una limitación del diseño de la auditoría frente a una hora completa. Las ventanas de 240 s
y la fase previa (unos 8 min) no la ponen a prueba. No es un fallo de NTP ni de la identidad.

**Reconstrucción complementaria, no dictaminal** (`incidencia-rotacion-pfsense.json`): se
concatenaron los `system.log.N` rotados, en solo lectura, sobre la ventana [P, H+156]. En
pfSense A hubo 28 470 líneas y en B 26 789. Fuera del spam, de newsyslog y de las sesiones SSH del
propio bastión, solo hay 2 líneas por equipo, de pfBlockerNG cron a las 19:00 locales.
Coincidencias con `carp|ntpd|clock.*step`: **0** en ambos. `ntpd.log` no rotó. Esta reconstrucción
no cambia el dictamen, porque no es el método preregistrado.

Otras observaciones:
- 3 transacciones de P4 empiezan en 00:38:00–00:38:03Z, después de D+3600. El generador arrancó a
  las 23:38:04Z y su hora termina a las 00:38:04Z. Por eso aparecen como `P4/fuera` en el conteo por
  tramo relativo a D.
- Las 8 constantes a cero de las 28 características son esperables en tráfico legítimo base.

## Publicación y reproducción

- `lanzamiento/`: los ficheros del supervisor y del controlador (bastión).
  - Los vigilantes van en `.gz`.
  - La identidad VIP va proyectada con `validar_reloj_vips.interpretar` y el SHA-256 de cada lectura cruda, sin la salida de ifconfig/ps.
  - Las anclas van sin el DNS en hexadecimal, solo con su SHA-256.
- `prueba/`: el cierre de Sensor1, sin PCAP. Los ficheros de más de 400 KB van en `.gz`. Incluye `SHA256SUMS-sensor1`, verificado en Sensor1 y sobre la copia privada.
- `originales-privados-sha256.json`: el SHA-256 de cada original privado. Incluye los PCAP, el DNS en hexadecimal y las ventanas de `system.log`.
- Para reproducir, desde la raíz del clon:

  ```
  python evidencias/bloque4/hora-integrada-2026-12-07/reproducir.py
  ```

  Verifica `SHA256SUMS` y recalcula `resumen.json` con el código real de `operacion/`: las 24
  decisiones con las lecturas existentes en cada instante, las auditorías, los vigilantes, la
  identidad, las rotaciones, los perfiles×tramos, las 28 características y C10.

Parada final: `parada-final.txt`.
