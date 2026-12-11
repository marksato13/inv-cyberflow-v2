> **Cierre actualizado:** ensayo offline conforme; candidato `43c2745` desplegado y verificado en cuatro equipos. Véase [CIERRE-FINAL.md](CIERRE-FINAL.md). Los apartados de preparación inferiores conservan el estado anterior.

# Preparación de cierre y recursos — corte 10-dic (Lima) / 11-dic-2026 (UTC)

**Preparación en curso; candidato `43c27453ef9f2efee50cdc2e20a11007cbabc051` publicado y sin desplegar. Las 49 h no están autorizadas.**
Se conservan la hora `V2-HORA-INT-20261207T232800Z` y su dictamen `no_aprobada`, C10,
los originales privados y todos los intentos de preparación anteriores. No se ha
iniciado otra hora integrada, NTP ni perfiles como parte de este trabajo.

## Hallazgos y correcciones

La medición `/home/m4rk/medir-cierre-v2-20261211` terminó, pero `TERMINADO` no
acreditaba conformidad. La fase A ejecutó diez pasos con rc=0 y la escala ×1
cuatro; en ×2, ×4 y ×8 el replicador chocó con nombres de PCAP. El guion continuó
con entradas parciales y `calidad_extremo` devolvió rc=1 en las tres escalas.
No se usan esas escalas para aprobar capacidad ni para reducir la cota de disco.
La primera medición del cierre, anterior a esta, conserva su condición de
**medición con evidencia incompleta**.

El arnés corregido detecta colisiones antes de escribir, rechaza EVE inválida,
propaga los códigos de salida y conserva `estado-final.json`; solo crea
`TERMINADO` al llegar al final sin fallo. El planificador recorre ambas referencias
y EVE antes de fijar el desfase. El intervalo fuente mide 4.312,722296 s: repetir
cada 3.600 s superponía las entradas. El nuevo desfase es **7.200 s**, común a
PCAP Sensor1, referencia de extremo y EVE. Es una transformación sintética
de marcas de adquisición para medir recursos: no son nuevas horas de investigación
ni una reproducción de mecanismos físicos o relojes.

La compresión al cierre conserva la escritura en vivo. Registra SHA-256 y tamaños
del original y del gzip, líneas y verificación de descompresión; conserva el
original ante fallo. Se corrigió además `zlib.error`, observado en Python 3.13 de
Linux, y se verifica de nuevo el gzip al encontrar un manifiesto previo. Una
carpeta vacía no cuenta como verificación. El lector de series recorre el gzip
por líneas en lugar de descomprimir todo a un segundo bloque de memoria.

## Validación realizada

- Suite Windows: 659 pruebas aprobadas, 13 omitidas, 141 subpruebas; cuatro
  fallos de preparación/ejecución por `GIT_CONFIG_VALUE_0` vacío en subprocess.
  Esas cuatro pasaron al transmitir **las mismas opciones Git** por su formato
  de parámetros citado. No se modificó la configuración global de Git.
- Tras la corrección de zlib: 14 pruebas de compresión aprobadas y una omitida
  en Windows; las **15 aprobadas en Linux Python 3.13 y Sensor1 Python 3.12.3** (incluye detección de archivo abierto).
- Replicador: cuatro regresiones aprobadas en Windows, bastión y Sensor1.
  Incluyen colisión previa a escritura, copia íntegra, EVE inválida y desfase común.
- Cadena bash en Linux: sintaxis válida; una entrada ausente termina con rc=1,
  deja estado parcial y no crea `TERMINADO`.
- Compresión de copias históricas: 30.544.574 bytes de entrada; verificación de
  los tres comprimidos conforme, duración 1,3 s, seis muestras; pico VmRSS
  22.404 KiB y VmPeak 32.532 KiB. El `ulimit -v` efectivo por paso es
  **4.000.000 KiB de espacio virtual**, no RSS. Los picos muestreados no son una
  garantía de ausencia de picos entre muestras.

Los resultados originales de las pruebas fallidas se conservan. El resumen pytest
de la pasada con Git averiado contiene `commit` vacío y `arbol_con_cambios=false`:
esos dos metadatos **no describen** el checkout real y no se usan como prueba de
procedencia. Los hashes del candidato se publican por separado.

## Medición corregida en curso

ID `CIERRE-OFFLINE-R2-20261211`, iniciada a **2026-12-11 04:23:47 UTC**.
Plan, aceptación, herramientas y límite de 14.400 s quedaron registrados antes
de lanzar. El límite pertenece exclusivamente a este ensayo offline, no modifica
plazos de captura ni del supervisor. No hay reintentos automáticos.

Se usan copias verificadas de capturas, registros y código `078d3bf`; se conserva
el código aislado aunque cambie el despliegue. Los temporales van a la carpeta
del ensayo. A corresponde a investigación histórica; B ×1/×2/×4/×8 es sintética.
El guion no transfiere ni borra conjuntos históricos. La transferencia posterior
de evidencias y cualquier retirada de datos son operaciones separadas.

**No hay todavía dictamen final de esta medición.** Su resultado no se sustituye
por estimaciones ni por el del intento anterior.

## Auditor pasivo y EVE

La comprobación pasiva conservó 66 consultas por registro, sin incidencias de
continuidad ni errores de almacén en el cotejo privado. `system.log` de A tuvo
**una rotación**, B dos; los `ntpd.log` no rotaron. Por tanto no acredita dos
rotaciones en cada referencia. El código de salida final del proceso no quedó
conservado: el rc=255 del seguimiento SSH no se presenta como rc del auditor.

La orden conservada fijaba `hasta=1796956002` mediante `ahora+3900`. Para el
intervalo de lanzamiento **inferido**, el auditor devuelve `indeterminado` por
inicio posterior al extremo solicitado; los límites iniciales de `system.log`
también son posteriores. No se recorta retrospectivamente esa ventana para
aprobar. La proyección publicada permite recalcular estas decisiones; los hashes
y la continuidad del contenido de los tramos solo se cotejaron contra originales
privados, que no se publican.

EVE V2: mismo inodo 1966371; entre las dos fotos creció de 2.109.370.541 a
2.133.231.080 bytes, unos 8,04 MB/h en ese intervalo en reposo. El CSV V1 creció
a unos 3,47 MB/h. La foto inicial no es JSON válido (`journal:2.2G` sin comillas);
se conserva y solo se recuperan sus campos numéricos explícitos, sin inventar
journal. La regla `/etc/logrotate.d/suricata` cubre `suricata/*.json` y `*.log`,
pero no `suricata/v2/eve.json`. No se cambió la rotación ni se reinició Suricata.

## Presupuesto y despliegue

El presupuesto v4 usa **4,25 MB/h** para el CSV bajo carga y factores de carga
0,746/0,417 y 1,145/0,417: 7,60 y 11,67 MB/h aproximadamente. Los nombres heredados
`p95_sostenido` y `pico_sostenido` son escenarios; no nuevos cuantiles del CSV.
Incluye coexistencia de original+gzip, crecimiento EVE, provisiones heredadas de
servicios y reserva del 20 % del espacio libre inicial. Conserva la cota antigua
de temporales; no la rebaja con mediciones incompletas.

Las necesidades estimadas son 36,63/63,78/96,65 GB en Sensor1 y
3,41/3,46/3,53 GB en el volumen de datos del bastión. Caben **bajo las hipótesis**;
ni las provisiones de servicios ni la razón de compresión observada son cotas
universales. La aceptación operativa sigue pendiente.

Bastión, Sensor1 y Clientes informan `078d3bf`. DC1 responde y conserva el
registrador con SHA-256 `f4d17e4d01b5d81344785192c3c5632184a77d9b56a1a37d742a21f450c4c116`.
`/srv/cf-datos` está montado en `/dev/sda3`; su unidad muestra
`LoadState=loaded`, `ActiveState=active`, **`NeedDaemonReload=no`**. No se observa
ya la intervención pendiente de daemon-reload. No se atribuye su resolución a
una acción realizada en esta continuación.

## Candidato fijado y preparación de despliegue

El candidato de código es `43c27453ef9f2efee50cdc2e20a11007cbabc051`, en la rama
`codex/revision-ntp-dns-20261206`; no se ha modificado `main`.
Desde un clon limpio remoto se verificaron todos los hashes publicados, la decisión
proyectada del auditor y el presupuesto. Pasaron cuatro pruebas del arnés y
18 regresiones, con una omisión exclusiva de Linux. Véase `verificacion-clon.json`.

El paquete de fuentes contiene 168 archivos y SHA-256
`6664a05b018ac1d422b07ca40a417bc985420ca68f07b44e9cf49c5bed043b6b`.
Se preparó aislado en bastión, Sensor1, Clientes y DC1: en cada uno compilan
136 módulos Python y se valida sintaxis de 16 scripts shell. Las siete pruebas
sintéticas del instalador y la comprobación de hashes iniciales pasan en los
cuatro equipos. Python real: 3.13.5 en bastión/DC1; 3.12.3 en Sensor1/Clientes.
**Esto es preparación aislada, no instalación en `codigo/`.**

El inventario muestra diferencias por archivo aunque varios `VERSION` digan
`078d3bf`; esa etiqueta nominal no se usa como identidad completa del despliegue.
Se publican hashes anterior/candidato por equipo. La instalación propuesta hace
respaldo y reemplazo por archivo, con reversión probada, sin sustituir todo el
directorio ni perder `libcf_reloj.so`. Las bibliotecas de Sensor1 y DC1 conservan
SHA-256 `c973bec4bcaaec56a7124c90df714f6253d7d0350835e75d255dbfe49b60259f`, con
símbolo ABI presente y fuente C idéntica al candidato. No se hizo ninguna consulta
NTP para comprobarlo. Los permisos de instalación previstos son 0644/0755 según
el carácter ejecutable, sin heredar el permiso de grupo del contenedor tar.
El registrador externo de DC1 ya coincide con el candidato y no requiere cambio.

## Lista única de pendientes

1. Capacidad del cierre prolongado: ×8 es una entrada repetida y omite `verificar`;
   no se han acreditado memoria, tiempo ni diversidad para 49 h. Mantener las
   provisiones conservadoras; no interpretar el ajuste del presupuesto como aprobación.
2. La auditoría pasiva no acreditó dos rotaciones en A ni un cierre con RC registrado;
   el intervalo inferido sigue indeterminado. Cualquier verificación adicional debe
   fijar previamente extremos y cierre; no se reintentó en esta continuación.
3. EVE V2 sigue sin rotación acreditada y el crecimiento de servicios no tiene cotas
   verificadas. Resolver o documentar estas limitaciones antes de preparación prolongada.
4. PCAP/EVE y logs originales permanecen privados: repetir sus análisis completos
   requiere esos originales; el extracto permite reproducir recursos y decisión,
   no verificar independientemente su contenido.
5. Otra hora integrada y las 49 h siguen sin iniciarse. No hay reintentos automáticos.

La medición R2, la recogida, el despliegue con respaldo y la verificación posterior
quedaron completados; no siguen pendientes. Los resultados están en `CIERRE-FINAL.md`.

## Reproducción y límites de publicación

Desde la raíz del repositorio, con Python y pytest 9.0.3:

```bash
python evidencias/bloque4/preparacion-49h-2026-12-11/reproducir_preparacion.py --repo .
python evidencias/bloque4/preparacion-49h-2026-12-11/test_arnes.py
python evidencias/bloque4/preparacion-49h-2026-12-11/ejecutar_pruebas.py tests/test_comprimir_cierre.py tests/test_empaquetar_desde_commit.py -q
python evidencias/bloque4/preparacion-49h-2026-12-11/presupuesto_v4.py --v1 evidencias/bloque4/correccion-auditoria-eventos-2026-12-08/presupuesto-49h.json --entradas evidencias/bloque4/preparacion-49h-2026-12-11/presupuesto-entradas.json
```

Se recalculan las decisiones temporales sobre estados proyectados, la clasificación
de escalas y el presupuesto. Los RC, tiempos y picos son valores medidos conservados,
no recalculados a partir de PCAP públicos. No se publica el contenido de los PCAP,
EVE, transacciones ni logs privados; sin esos originales no se puede repetir
independientemente la medición real ni comprobar el contenido de los tramos.
Las regresiones usan entradas sintéticas mínimas explícitas.
