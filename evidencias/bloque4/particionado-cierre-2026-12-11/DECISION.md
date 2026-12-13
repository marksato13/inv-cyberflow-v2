# Decisión de preparación de las 49 h

**Bloqueado.** Hay evidencia favorable del cierre analítico técnico, del particionado y del calendario de rotación. El auditor pasivo acreditó cobertura y rotaciones. Faltan la verificación privilegiada de EVE, una cota operativa de temporales y la activación validada del particionado. Se mantienen los dictámenes anteriores, el despliegue conciliado y el presupuesto conservador.

## Evidencia y reproducción

| Qué revisar | Referencia |
|---|---|
| Código exacto que ejecutó Linux | [Commit 486d749](https://github.com/marksato13/inv-cyberflow-v2/commit/486d7494e6ac17fe49a085050fe064256b31411b) |
| Ejecución y evidencia inicial | [Ejecución Linux aislada](https://github.com/marksato13/inv-cyberflow-v2/actions/runs/48854892576), [commit de evidencia 02826a8](https://github.com/marksato13/inv-cyberflow-v2/commit/02826a87354c67eeecc73bf3fd85afe5fba38a3d), [informe](README.md) |
| Entradas técnicas regenerables | [Función `preparar` y diez órdenes](cierre_tecnico.py), [TCP y VLAN](../../../tests/test_comparar_extremo.py), [DNS y PCAP](../../../tests/test_contraste_dns.py) |
| Resultados esperados y muestras | [Modo en memoria](linux/memoria/fin.json), [modo particionado](linux/particionado/fin.json), [muestras del modo particionado](linux/particionado/pasos.jsonl), [cotejador](cotejar.py), [resultado recalculado](linux/cotejo.json) |
| Nueva evidencia de límites y campo | [Pruebas de frontera en bastión](fronteras-linux.json), [inventario e instalación leídos](campo-actual.json), [plan prospectivo del auditor](auditor-lanzamiento.json) |
| Presupuesto | [Script](presupuesto_v6.py), [coexistencia medida](coexistencia-tecnica.json), [salida v6](presupuesto-v6.json), [manifiesto SHA-256](SHA256SUMS) |

Los archivos de entrada Linux se construyen localmente a partir del arnés y las fixtures. No se requiere acceso al laboratorio ni descargar PCAP de investigación. Los manifiestos permiten cotejar los 11 hashes de salida entre modos. Se pueden regenerar los resultados técnicos y recalcular desde las muestras publicadas los máximos de memoria, los tiempos y la previsión v6. En otro entorno pueden variar los recursos y los tiempos. Los originales PCAP/EVE, logs privados y tramos del auditor requieren acceso de laboratorio para reanalizar bytes, emparejamientos de investigación, C10 o la continuidad de campo. El inventario proyectado y sus hashes no los reemplazan.

## Qué se conserva al particionar

- Los PCAP completos de ambos lados se recorren antes de decidir las guardas. Las tramas de una tupla TCP van a una misma partición, aunque estén en archivos distintos. Las guardas y el SYN anterior a la ventana se conservan hasta separar por ISN, de modo que la reutilización de puerto y una conexión parcial mantienen su sentido original. La deduplicación ordena por tiempo y usa el orden de captura para los empates. Repeticiones de la misma VLAN no se fusionan como si fueran copias de otra VLAN.
- El cotejo de espejo reúne por identidad todos los archivos de entrada. Conserva orden de aparición de claves y el orden histórico de cada grupo. Los duplicados `(VLAN, TTL)` se distinguen de copias legítimas. Los grupos vecinos mantienen su estado de ambigüedad. Las marcas ancladas de la referencia se buscan contra toda la identidad, aunque su copia esté en otro archivo.
- Los pares se vuelcan a SQLite. El cálculo recupera desfase residual y percentiles con el mismo índice e interpolación exacta. Reconstruye orden por timestamp extremo y orden estable de inserción para empates, así como deriva y extremos globales. Se conservan denominadores y primeros detalles con sus límites históricos.
- Las retrospectivas del extractor siguen consultando la historia de 230 s en el verificador. Las particiones de cotejo no recortan los archivos de esa retrospectiva. La ejecución Linux incluyó el verificador y cotejó sus resultados y las filas de las 28 características.

Además de las 51 pruebas Linux originales, dos regresiones nuevas pasaron en Linux del bastión, Python 3.13.5. Una divide las copias por archivo y verifica igualdad byte a byte con guardas, SYN fuera del tramo y reutilización de puerto. La otra divide transmisiones idénticas y coteja con una referencia; exige dos eventos y un emparejamiento de referencia sin aumentar el denominador. La rama conserva la prueba de comparabilidad en ambos modos.

La escala de 16.384 conexiones incluye reutilización de puerto y aproximadamente 196.612 tramas Sensor. Es cerca del 8,1 % de los 2.438.675 paquetes base documentados en el plan R2, una comparación de conteos y no de perfiles ni bytes. No representa seis perfiles, todas las tasas de EVE, un flujo individual excepcional o la concurrencia de 49 h. La comparación se hizo con un proceso de análisis activo a la vez y 4.000.000 KiB máximos de espacio virtual por proceso. Cada partición todavía mantiene estructuras locales en memoria. El índice de conexiones, las cubetas temporales y salidas globales también crecen.

## Recursos y operación

La suma de los diez pasos Linux fue 73,924 s en memoria y 79,604 s con particionado. El máximo SQLite observado en secuencia fue 76.146.192 bytes, con 58.054.160 bytes en el otro cotejo. El presupuesto v6 suma ambos picos como suplemento provisional de 134.200.352 bytes. Conserva íntegro v5, incluida la provisión de temporales y la coexistencia de EVE, servicios, originales y gzip poco compresible. La foto de libre actual deja 5.587.587.800 bytes sobre la reserva de Sensor1 bajo esas hipótesis. El suplemento no es una cota a 49 h ni valida la latencia de drenaje.

En la fixture previa de 1.800 conexiones, nueve entradas originales (2.459.505 bytes), sus gzip verificados (213.850 bytes) y las salidas/registros (173.422 bytes) coexistieron con un total medido de 2.846.777 bytes. Es una medición local posterior a los pasos y no incluye SQLite ya retirado. El pico SQLite de Linux y la coexistencia Windows se publican por separado y no se presentan como simultáneos. Reproducir sobre una fixture nueva con `presupuesto_v6.py --coexistencia FIXTURE DIRECTORIO_NUEVO`.

## Cierre del auditor pasivo

La ventana fijada del 11-dic fue 15:02:45–19:02:45 de Lima. El auditor cerró a las 19:02:48, dentro del plazo, con RC 0. El evaluador también devolvió RC 0. Cada fuente registró 245 consultas con continuidad, con hueco máximo de 60,18 s frente al límite de 90 s. Las cuatro acreditaron ambos extremos y no se observaron eventos de las clases que evalúa el auditor. `system.log` registró 6 rotaciones en A y 5 en B. `ntpd.log` no rotó ni agregó tramos. Se recalcularon hashes y continuidad de 501 tramos de `system.log` en el bastión sin exportar originales. Ver [cierre saneado](auditor-cierre-final.json) y [corte parcial histórico](auditor-corte-1550.json).

## Condiciones para cambiar el dictamen

1. **Auditor conforme para esta ventana.** Se conservan las insuficiencias del intento histórico anterior. No se requiere repetir esta observación.
2. **EVE y servicios.** El inodo se mantuvo en las muestras de reposo mientras el archivo creció 35.350 bytes. La regla publicada por la inspección sin privilegios cubre el directorio padre, no la ruta anidada. Sensor1 negó lectura de los descriptores de Suricata y del estado de `logrotate`. Un administrador de Sensor1 debe ejecutar `sudo /usr/sbin/logrotate --debug /etc/logrotate.conf` y cotejar `sudo ls -l /proc/1420/fd` y `sudo cat /proc/1420/fdinfo/<FD>` con `stat` del EVE, resolviendo previamente el PID actual con `systemctl show suricata -p MainPID --value`. Registrar solo el descriptor coincidente, dispositivo/inodo y flags. Falta acreditar continuidad, techo de servicios con el volumen previsto y una parada operativa que preserve parciales. No se rotó EVE.
3. **Despliegue.** Los hashes leídos en bastión, Sensor1, Clientes y DC1 corresponden a `43c2745`; los módulos de particionado faltan en los cuatro. Las pruebas del bastión se ejecutaron en un directorio aislado. Se difiere activar el nuevo cierre hasta fijar un volumen explícito y un límite verificable para el spill, reproducir la llamada del cierre completo con esos parámetros y evidenciar capacidad con el patrón/concurrencia previstos. Después corresponde inventario por equipo, respaldo, instalación coordinada, hashes, pruebas desde el código instalado y reversión si falla. No se promueve un fragmento ni se cambia el candidato conciliado con esta evidencia.

No se inició otra hora integrada ni las 49 h. Se mantienen los históricos y sus dictámenes.
