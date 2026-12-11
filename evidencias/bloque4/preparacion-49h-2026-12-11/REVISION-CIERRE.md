# Revisión de escala del cierre

Código operativo candidato: `43c27453ef9f2efee50cdc2e20a11007cbabc051`.
Las observaciones estáticas no sustituyen las muestras del ensayo.

| Módulo | Estructura relevante | Qué acredita la medición y qué queda abierto |
|---|---|---|
| `extraccion/extraer_v2.py` | Procesamiento por ventanas y temporales explícitos dentro de la salida | Medir RSS/VM y crecimiento real de las salidas; una meseta en entradas repetidas no acota toda carga futura |
| `extraccion/verificar_v2.py` | Lee las filas del CSV en una lista; índice de PCAP y referencias con historia de 230 s | `--max-filas 40` limita referencias comprobadas, no toda la memoria de CSV/índice; ×8 no ejecuta este paso en el plan fijado |
| `captura/copias_espejo.py` | Contadores por tiempo/identidad y estructuras de marcas | Pueden crecer con duración, tasa y diversidad; no hay garantía de memoria constante |
| `captura/comparar_extremo.py` | `cargar` conserva listas de paquetes y tiempos; agrupación y emparejamiento conservan eventos y conexiones | Crecimiento con volumen y diversidad; no extrapolar una escala repetida a una cota demostrada para 49 h |
| `operacion/conciliar_v2.py`, metadatos y contraste DNS | Conservan datos de transacciones/registros y resultados | Se miden en la fase A; el plan B no escala toda esta cadena ni sus perfiles. Es una limitación, no una aprobación implícita |
| `operacion/hora_integrada.py` y `validar_reloj_vips.py` | Estado incremental de identidad y cursor de lectura | Corresponde a la vigilancia operativa en vivo; no confundir con todos los caminos de reanálisis |
| `ejecutar_supervision_c10.py`, `publicar_ntp_dos_vip.py`, `reproducir_ntp_dos_vip.py` | Algunos lectores históricos todavía materializan listas/textos completos | Aceptar gzip garantiza fidelidad de lectura; no garantiza memoria acotada de cada reanálisis de 49 h |
| `comprimir_cierre.py` | Lectura, compresión y verificación en bloques de 1 MiB | Original y gzip coexisten; se verifica antes de retirar la copia original. La tasa de compresión observada no es universal |

## Entradas y tiempos

Las escalas ×1/×2/×4/×8 significan repeticiones del **conjunto completo de la hora
histórica y sus guardas**, no horas nuevas ni una campaña con conexiones diferentes.
Los PCAP conservan bytes de tramas, direcciones, puertos, secuencias e identidades;
solo cambian las marcas de adquisición y nombres de ficheros. En EVE cambia el
`timestamp` superior; los identificadores y campos internos permanecen repetidos.
Por tanto no se presenta esta transformación como simulación física ni como datos
válidos para investigación causal.

El desfase común de 7.200 s evita solapamientos del intervalo fuente de
4.312,722296 s. Introduce separaciones: ×8 no es una captura continua de ocho horas.
El factor de escala es el volumen/número de copias, no el tiempo calendario entre
primera y última marca sintética. La diversidad de claves también permanece
limitada por la fuente; una campaña real puede consumir más memoria.

## Instrumentación y límites

- Cada paso fija `RLIMIT_AS=4.000.000 KiB`; es el espacio virtual del proceso,
  distinto de VmRSS y de `ru_maxrss`. No se amplió ese límite.
- Se conservan muestras cada 0,25 s de VmRSS/VmHWM/VmSize/VmPeak y espacio libre;
  el tamaño de trabajo se consulta cada ocho muestras. Son picos observados,
  no una reconstrucción de picos entre muestras o después de la última lectura.
- `du_trabajo` corresponde a la carpeta de la fase. No equivale al consumo de
  todo el sistema ni separa por sí solo el crecimiento concurrente de servicios.
- Los temporales explícitos de extracción/verificación usan su salida o directorio
  de trabajo. `TMPDIR` del ensayo se fija en su propia carpeta; no se infiere de
  esto una auditoría de cada escritura del sistema operativo.
- V1 y los servicios continúan activos. Durante el ensayo hubo verificaciones
  breves de compatibilidad/preparación; los tiempos son observaciones de ese
  entorno, no benchmarks en una máquina dedicada.
- El plan no modifica sus escalas, comandos, límite virtual ni aceptación durante
  la ejecución. Un fallo conserva lo producido y detiene la secuencia.

La lista de acciones pendientes está exclusivamente en `README.md`. Ningún
resultado de este ensayo autoriza una hora integrada ni las 49 h.
