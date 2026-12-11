# Cierre offline y despliegue verificado — 11 de diciembre de 2026

ID: `CIERRE-OFFLINE-R2-20261211`. Resultado: **conforme para este ensayo offline**.
Candidato operativo: `43c27453ef9f2efee50cdc2e20a11007cbabc051`, instalado en bastión,
Sensor1, Clientes y DC1. No se inició otra hora integrada ni las 49 h.
La hora histórica `V2-HORA-INT-20261207T232800Z` conserva su `no_aprobada` y C10.

## Ejecución conservada

Inicio 2026-12-11 04:23:47.701 UTC y cierre 07:44:02.630 UTC
(10-dic 23:23:47.701 a 11-dic 02:44:02.630, Lima).
Duración total 12.014,929 s, inferior al límite previo de 14.400 s.
25 pasos, todos RC=0; `estado-final.json` RC=0 y `TERMINADO` observado.
No se repitió la medición al retomar el trabajo. La medición anterior inválida y
sus originales se conservaron. El ensayo no hizo transferencia ni eliminación;
la recogida posterior exportó únicamente la selección de metadatos de
`colectar_medicion.py`. No se retiraron los directorios de ensayo.

| Fase | Pasos | Suma duración de pasos (s) | Máximo RSS observado (KiB) | Máximo VmSize observado (KiB) | Máximo directorio de fase (bytes) |
|---|---:|---:|---:|---:|---:|
| A | 10 | 794.8 | 224800 | 235092 | 115036937 |
| B-x1 | 4 | 751.8 | 225388 | 235460 | 279705036 |
| B-x2 | 4 | 2051.5 | 431744 | 441544 | 550563768 |
| B-x4 | 4 | 4247.0 | 843872 | 857116 | 1091832950 |
| B-x8 | 3 | 3747.8 | 1660524 | 1678480 | 2175326602 |

La duración total incluye copias, generación de réplicas, hashes y tareas fuera
de los pasos instrumentados. Los máximos muestreados no son cotas universales;
`ru_maxrss` y máximos virtuales se conservan por separado. El límite de espacio
virtual siguió en 4.000.000 KiB por paso. `du_trabajo` no es consumo de RAM ni
crecimiento total del disco; cada fase retiene sus entradas y salidas.

Se comprobaron los nombres esperados de las réplicas: 858 PCAP y un EVE base,
repetidos ×1/×2/×4/×8, más un PCAP extremo concatenado por escala. Cada archivo
replicado se cotejó por hash en Sensor1. La separación temporal fue 7.200 s,
fijada previamente, sin colisiones de nombres. Se preserva el límite conocido:
los identificadores y campos temporales anidados se repiten; esto no simula
8 horas continuas ni diversidad de 49 horas. ×8 omitió `verificar` según el plan.
Las muestras no autorizan reducir las provisiones conservadoras del presupuesto.

## Presupuesto y límites

Se mantiene el presupuesto v4 y sus hipótesis explícitas (CSV 4,25 MB/h escalado
por carga, coexistencia original+gzip, servicios, reserva del 20% del libre).
Después del despliegue Sensor1 tenía 128.119.853.056 bytes libres: el 80% son
102.495.882.445 bytes, mayor que los aproximadamente 96,647 GB del escenario pico
presupuestado. Esto es una comparación de capacidad bajo hipótesis, no una
certificación de crecimiento de servicios ni de memoria/duración a 49 h.
Bastión conserva los datos en el volumen separado: 79.586 MB libres observados;
su raíz tenía 3.535.659.008 bytes libres y no se usa como alternativa silenciosa.
La memoria del comparador crece con la escala y no se ha probado el cierre
completo de 49 h. Véase `REVISION-CIERRE.md` para las materializaciones restantes.

## Despliegue y parada

`coordinacion-despliegue.json` conserva la secuencia: comprobar los cuatro equipos,
respaldar los cuatro y solo entonces instalar. Todos los pasos terminaron RC=0.
`verificacion-despliegue.json` incluye los 168 hashes por equipo, Python real,
VERSION, respaldo, biblioteca nativa y procesos. Las bibliotecas de Sensor1/DC1
conservan su hash y símbolo ABI; no se hicieron consultas NTP para comprobarlo.
Se ejecutaron 43 regresiones contra los módulos instalados en bastión: compresión,
lectura incremental, rechazo de volumen ausente/equivocado y ausencia de retorno
silencioso a raíz. Todas pasaron. El volumen real superó montaje, etiqueta,
separación de raíz, escritura con fsync y espacio; rutas `ejecuciones`,
`supervision` y `tmp` verificadas. `NeedDaemonReload=no` observado.

Los respaldos están en `<revision>/respaldo`, con `respaldo.json`; las rutas exactas
por equipo están en `plan-despliegue.json`. Reversión disponible, no ejecutada:
`python3 <revision>/instalar_candidato.py revertir <revision>`.
Comprueba estados y hashes y conserva las copias retiradas; detener si detecta
un cambio ajeno. No se inicia ningún servicio o experimento con este instalador.
Al cierre no había archivador V2, generador V2, hora integrada, controlador ni
supervisor C10 en los cuatro equipos comprobados. No se detuvieron daemons base.

## Reproducción y evidencia privada

Desde la raíz del repositorio:

```bash
python evidencias/bloque4/preparacion-49h-2026-12-11/verificar_final_r2.py evidencias/bloque4/preparacion-49h-2026-12-11/medicion-r2-final
```

Resultado esperado: `resultado-final-r2.json`, decisión `conforme_ensayo_offline`,
`autoriza_49h=false`, `autoriza_hora_integrada=false`. Solo necesita Python 3.10+.
Recalcula integridad del extracto, cantidades/nombres de réplicas, máximos y
mínimos desde muestras, duración y decisión. Los RC, identidad de los procesos,
contenido de los PCAP/EVE y hashes cotejados en laboratorio son observaciones
conservadas; no se vuelven a medir con la proyección pública. Los originales
privados son necesarios para repetir extracción, emparejamientos y C10 completos.
No se sustituyen con entradas artificiales. Las regresiones sí usan datos sintéticos.
Los comandos efectivos de cada paso están en `medicion-r2-final/*/pasos.jsonl`;
las muestras numéricas completas se publican comprimidas sin cambiar sus bytes.

La lista única de pendientes permanece en `README.md`. El dictamen favorable de
este ensayo offline no modifica el dictamen histórico ni aprueba una campaña.


Verificación de publicación: clon limpio remoto del commit
`f9bc09279cb9fc6ad5a14378fa1860d20e34fdb3`, 112 hashes correctos,
resultado final idéntico, auditor y presupuesto reproducidos. Estado Git vacío
antes y después. Constancia en `verificacion-clon-final.json`; los textos UTF-8
se leen explícitamente como UTF-8 para evitar diferencias de codificación en Windows.
