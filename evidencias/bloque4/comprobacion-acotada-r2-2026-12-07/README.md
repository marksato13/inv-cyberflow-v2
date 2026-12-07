# Comprobación ACOTADA-R2-20261207: no aprobada (lanzamiento 2)

Mark autorizó dos cosas: el despliegue del candidato corregido con una identidad de captura nueva, y
**una** comprobación de ≤240 s. Después autorizó **un** relanzamiento, al no haberse abierto el
primer intento. No hubo perfiles, ni continuación a otra hora, ni 49 h.

| | Lanzamiento 1 | Lanzamiento 2 |
|---|---|---|
| T0 (UTC) | 20:00:39 | 20:42:12 |
| Preflight | conforme, sin pendientes | conforme, sin pendientes |
| Invocación del supervisor | T0−102,8 s (fuera de [T0−60, T0−5]) | T0−40,0 s, tras revalidar precondiciones |
| Intento abierto | **no** (`t0_sin_margen_fijado` antes de `intento.lock`) | sí |
| Tráfico enviado | ninguno (pfSense: 0 paquetes NTP) | 8+8 NTP, 30 anclas DNS |
| Resultado | no iniciado | **NO APROBADA**: `tanda_no_conforme` en T0+164,1 |
| Duración | — | 165,44 s (pared y monotónica), por debajo de 240 |
| Parada | sin procesos | coordinada ok en los 4 equipos; verificada después |

## Despliegue y versiones

- **Candidato:** `0d8649e8249e5c55b85b761b552e7f5cc377e5e3`, es decir 1c866f4 más una identidad de captura nueva.
  - El auxiliar `cf-captura-acotada-r2` (sha `de8da6b8…`) usa su propio estado,
    `/var/lib/cyberflow-acotada-captura-r2`. Es el mismo comando de captura, con `--immediate-mode`.
  - El auxiliar histórico (`f85700f4…`), su regla y su candado consumido no se tocaron. Siguen
    respondiendo `intento_ya_consumido`.
  - El plan fija el sha del auxiliar y el preflight compara con él el binario instalado.
- **Directorio de despliegue:** `revisiones/ACOTADA-R2-20261207`, nuevo, en el bastión, Sensor1, DC1
  y Clientes. Los ficheros salen de los blobs del commit y se verifican por hash.
- **Binario nativo:** `c973bec4…` en los cuatro equipos. Es una copia verificada del directorio anterior;
  `adquirir_reloj.c` no cambia desde 61206da. ABI y lectura correctos con glibc 2.39 y 2.41.
- **Root en Sensor1:** lo ejecutó Mark con `operacion/instalar_acotada_r2_sensor.py` (sha `2701cae8…`).
  - Instaló el auxiliar y la regla 0440 `m4rk ALL=(root) NOPASSWD: /usr/local/sbin/cf-captura-acotada-r2`.
  - Renovó la fuente 10.10.60.46/32: revirtió la anterior, conservando su respaldo, y aplicó la nueva
    con DAD de 3 sondas y 0 respuestas.
- **DC1:** el relevo renovó la fuente 10.10.10.46/32 de la misma forma (sudo de DC1 sin contraseña).
- **Lanzador corregido:** `operacion/lanzador_acotada.py` (commit 2dc632d, sha `b778ab42…`).
  - Espera hasta T0−40 y revalida con `comprobacion_acotada.precondiciones` antes de invocar.
  - Si se pierde la ventana, registra «no iniciada» sin mover T0.
  - Pruebas offline contra el supervisor real: llamada anticipada, ventana válida, llamada tardía,
    preflight caducado y bucle. Pasan 13 en Windows y en el bastión (Python 3.13.5). El supervisor no cambió.
- **Suite completa del candidato:** 544 passed, 12 skipped, 118 subpruebas.

## Lanzamiento 2: qué se midió

- **NTP:** 8 de 8 consultas válidas por equipo (`integra_sin_cota_fisica`, sin motivos de rechazo).
- **pfSense:** el servidor NTP vio 8 consultas de cliente y 8 respuestas por fuente, solo desde 10.10.60.46
  (`vmx3.60`) y 10.10.10.46 (`vmx3.10`). El servidor recibió el NTP desde las fuentes previstas.
- **Anclas DNS:** 30 de 32, todas `ok`, desde +48 hasta +164. Las de +168 y +172 no llegaron, porque la
  parada se ordenó en +164,1.
- **Capturas:** íntegras, con 0 descartes y el contador del log igual al PCAP. Son **parciales**, de +8 a ~+165.
  - Sensor1: 120 tramas. Cada ancla aparece en VLAN 20 y en VLAN 10.
  - DC1: 60 tramas.
  - Las 30 anclas quedan emparejadas en ambas referencias por 5-tupla, ID y sha de la carga.
- **Desfase diagnóstico** entre la primera trama capturada y el despacho del cliente. **No es C10**:
  mezcla relojes de distintos equipos.
  - Sensor1: 0,367 a 0,876 ms, mediana 0,528.
  - DC1: 0,666 a 1,384 ms, mediana 0,946.
- **Clientes:** el drop-in horario se mantuvo (sha `56536b66…`, NTP 10.10.20.1). Los relojes de inicio
  están en `precondiciones.json`.

## Por qué no aprobó

La auditoría NTP (`diagnostico_ntp.auditar`) dio `indeterminado`, con `fallos: []` y una sola
insuficiencia: `identidad_no_acreditada`. La identidad de las VIP (`validar_reloj_vips.validar`) exige
lecturas que cubran [T0+48, T0+164].

- **Lecturas:** 76 de 76 correctas, con un hueco máximo de 2,19 s. pfSense-A fue MASTER y pfSense-B
  BACKUP todo el tiempo, sin reinicios ni cambios de ntpd.
- **Primera lectura:** T0+0,47.
- **Última lectura:** T0+162,157.
- **Auditoría:** el supervisor la lanzó en cuanto t ≥ 164 s, en T0+164,126. La siguiente lectura
  (periodo de 2 s) llegaba después.

Sin ninguna lectura en o después de T0+164, el validador marca «cobertura de identidad incompleta».
Revalidando hasta la última lectura real el resultado sería `valido`, pero **no se sustituye el dictamen**.

**Hallazgo:** es una carrera de temporización entre el disparo de la auditoría del supervisor y la cadencia
del vigilante de VIP. No hay evidencia de fallo de reloj, NTP, RATE ni captura. No se ha corregido ni
repetido.

## C10

**No calculado.** El cierre operativo (`cierre_acotada.cerrar`) no se alcanzó. Además exige las 32
anclas y la captura completa [+8, +200], y aquí hay 30 y una captura parcial. No se usan ceros,
sustituciones ni valores sintéticos. `auditoria.json` dice `c10_formal: no_evaluado_ni_modificado`.

## Qué se publica

- **`lanzamiento-1/` y `lanzamiento-2/`:** copias de los originales.
  - Los directorios personales se sustituyen por `/home/ROL`.
  - `procedencia.json` da el sha original de cada fichero y el tratamiento aplicado.
  - `lanzador-defectuoso.py` es el lanzador del intento 1, tal cual.
- **`vigilante-vips-proyeccion.jsonl`:** omite `raw` y `stderr` (la salida completa de ifconfig y
  sockstat de pfSense). Conserva lo que usa el validador, y con él se reproduce su resultado.
- **Recalculable públicamente:** `proyeccion-capturas.json`, una fila por trama con VLAN, 5-tupla, TTL,
  ID DNS, flags y sha de la carga.
- **Recalculable públicamente:** `anclas-proyeccion.jsonl`, las anclas sin bytes DNS y con el sha de la
  consulta y de la respuesta.
- **Privados**, porque las respuestas DNS llevan la SOA de la zona interna: los PCAP, `anclas.jsonl`,
  `dns.jsonl`, el `vigilante-vips.jsonl` completo y los `previa-*.json`, que incluyen la configuración NAT
  y la de ntpd. Su sha256 está en `originales-privados-sha256.json`.

## Reproducción

Desde la raíz de un clon limpio, con Python 3.10 o superior y la biblioteca estándar:

```
python evidencias/bloque4/comprobacion-acotada-r2-2026-12-07/reproducir.py
```

Primero verifica `SHA256SUMS`. Después recalcula `resumen.json` y lo compara byte a byte. Por último
imprime `{"hashes_ok": true, "malos": [], "resumen_identico": true}`.

**Recalculado:**
- la ventana del lanzamiento 1;
- la auditoría NTP completa con el código real, idéntica a la publicada;
- la identidad de las VIP;
- los conteos de NTP, pfSense, capturas y anclas;
- las duraciones;
- el emparejamiento.

**Cotejado y no recalculable sin acceso:**
- el estado administrativo de los equipos;
- la parada verificada;
- el contenido de los PCAP. Para este último: `reproducir.py --originales <privado> --verificar`
  regenera las proyecciones y comprueba que son idénticas.

## Qué falta antes de otra comprobación (no iniciada)

1. Corregir el supervisor para que espere una lectura de identidad en o después de T0+164 antes de
   auditar, sin ampliar el plazo de 240 s, y probarlo offline.
2. Pedir una autorización nueva, con una identidad de captura nueva: el candado r2 está consumido y se
   conserva.

No se continúa a otra hora ni a las 49 h.
