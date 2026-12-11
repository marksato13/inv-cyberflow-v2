# Cierre técnico particionado — 11 de diciembre de 2026

[Decisión y estado de campo posteriores](DECISION.md). La sección de campo de este informe conserva el estado del primer corte.

El [ensayo offline R2 conforme y el despliegue conciliado](../preparacion-49h-2026-12-11/CIERRE-FINAL.md) conservan sus dictámenes. Esta rama añade una opción para analizar archivos técnicos o copias fuera del despliegue. No toca ejecuciones anteriores.

El comparador particiona por tupla TCP antes de separar reutilizaciones de puerto por ISN. Conserva los tiempos de guarda, la deduplicación estable, el emparejamiento y las estadísticas exactas de los pares, incluidos percentiles y desempates. Copias espejo particiona por identidad y conserva el orden temporal con desempate por orden de aparición. Las dos herramientas usan SQLite en un directorio de temporales explícito seleccionado con `--temporales`. El modo habitual y el lanzador desplegado mantienen su invocación anterior.

Los datos de paquete y los pares globales pasan a disco. Un flujo o identidad excepcional todavía puede requerir memoria proporcional a su propia partición. También quedan en memoria claves de conexiones, contadores temporales y otros resultados que exige el formato. El presupuesto v5 conserva sus provisiones. Una medición técnica secuencial no acredita los picos simultáneos del laboratorio ni 49 h reales.

## Reproducción

Desde el checkout, con Python y SQLite, ejecutar sobre directorios nuevos:

```sh
d=evidencias/bloque4/particionado-cierre-2026-12-11
python3 "$d/cierre_tecnico.py" cierre-memoria --conexiones 16384
python3 "$d/cierre_tecnico.py" cierre-particionado --conexiones 16384 --particionado
python3 "$d/cotejar.py" cierre-memoria cierre-particionado
```

El arnés construye PCAP, DNS, EVE, horarios, transacciones y registros de sonda técnicos. No abre sockets. Ejecuta los mismos diez módulos de análisis del cierre, incluido `verificar_v2`, y registra RC, orden, duración, muestras y hashes. En Linux aplica la cota original de 4.000.000 KiB de espacio virtual por proceso y fija `TMPDIR` y `SQLITE_TMPDIR` dentro de cada prueba. El gesto `--particionado` afecta a los dos cotejos de captura. La orden del cierre operativo que recoge originales y coordina equipos no se ejecuta en esta prueba.

`resultado-local.json` conserva diez pasos por modo con 1.800 conexiones y ocho salidas iguales, usando el manifiesto que existía al lanzar la comprobación Windows. `regresiones-locales.json` conserva las 57 pruebas y dos subpruebas aprobadas. El flujo de CI amplía el conjunto de salidas comprobadas y usa un espacio de red aislado durante el análisis. La validación de C9 ejecuta el fragmento real de cierre con un SSH simulado, sin conectarse a las máquinas.

## Resultado Linux

La ejecución [Cierre técnico Linux sin red](https://github.com/marksato13/inv-cyberflow-v2/actions/runs/48854892576) terminó correctamente en el código `486d7494e6ac17fe49a085050fe064256b31411b`. Python 3.12.3 y 16.384 conexiones técnicas. Diez pasos por modo con RC 0, once archivos iguales y una sola tarea de análisis a la vez. El espacio de red del análisis mostró solamente loopback con contadores cero al inicio. `linux/regresiones.txt` conserva pruebas del archivador, fragmento real C9 con SSH simulado, comparador y copias espejo.

| Paso | RSS observado sin particionar → con partición | VmSize observado sin particionar → con partición | Tiempo, s | Máximo temporal particionado |
|---|---:|---:|---:|---:|
| Comparador extremo | 240.772 → 41.600 KiB | 252.092 → 53.564 KiB | 3,89 → 8,23 | 58.054.160 bytes |
| Copias espejo | 135.140 → 45.344 KiB | 146.520 → 54.932 KiB | 3,53 → 4,80 | 76.146.192 bytes |
| Verificar | 38.820 → 38.852 KiB | 48.308 → 48.308 KiB | 49,95 → 49,67 | 0 bytes observados en `tmp` |

Los picos son muestras. `linux/cotejo.json` se reproduce desde los `fin.json` y `pasos.jsonl` publicados con `cotejar.py`. Los artefactos son técnicos, con datos DNS, TCP y temporales construidos localmente. El límite virtual del proceso se aplica, pero la duración y el patrón de tráfico de una campaña real no se simulan. Tampoco se acredita la concurrencia real de servicios ni capacidad a 49 h. El modo explícito se conserva para revisión. No se modifica la unidad desplegada ni se recorta el presupuesto v5.

## Estado del laboratorio

El inventario de gestión desde este equipo no obtuvo respuesta SSH del bastión por LAN ni por Tailscale. El calendario efectivo del auditor y la observación actual del escritor EVE quedaron sin verificar. [VERIFICACION-CAMPO.md](VERIFICACION-CAMPO.md) contiene las órdenes concretas de solo lectura, las evidencias requeridas y qué conclusiones bloquea su ausencia. La observación pasiva real sigue sin un intervalo absoluto comprobado ni un cierre nuevo. El dictamen histórico sigue indeterminado. No se forzó ninguna rotación ni se inició tráfico de prueba, otra hora integrada o las 49 h.
