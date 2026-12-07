# Reproduccion offline

Python >=3.12, biblioteca estandar. Desde la raiz de un clon limpio del commit publicado:

```
python evidencias/bloque4/hora-adquisicion-v3-2026-12-06/reproducir.py
python evidencias/bloque4/arnes-v3-r2-2026-12-06/reproducir.py
python -m unittest discover -s evidencias/bloque4/arnes-v3-r2-2026-12-06 -p test_tecnica_v3_r2.py -v
```

Resultado esperado exacto: [resultado-esperado.json](resultado-esperado.json). Cualquier hash, decision o conteo discordante provoca AssertionError. No se ejecuta SSH ni generacion. La tecnica debe aprobar y las nueve regresiones deben pasar; la hora debe conservar no_aprobada.

Se recalculan las 224 consultas con diagnostico_ntp.auditar, las 1678 lecturas por equipo con observacion_intervalos.auditar y C10 con revisar_criterios.c10, los mismos modulos operativos. C10 consume proyecciones exactas de las entradas intermedias en archivos temporales: cobertura, DNS, manifiestos y lineas NTP. Se recalculan conteos por perfil/tramo, duracion y motivos del dictamen desde resumenes. Los criterios distintos de C10 y la identidad VIP se cotejan con resultados registrados; no se reanalizan PCAP/EVE privados.

## Saneamiento y limites

La seleccion es explicita, sin envio recursivo. De TX se conservan sus ultimos 48 bytes, incluso cuando pertenecen a la consulta anterior; nunca se reemplazan por la consulta actual. Refid normal usa un mapa biyectivo; RATE se conserva literal porque explica el rechazo. Timeouts sin respuesta/bracket final siguen sin ellos. Los nombres de equipos se sustituyen por roles. Cobertura publica ID/desfase; DNS publica ID/estado/instantes; conteos publica ID/perfil/bloque/jornada/tiempos. El entorno del generador omite timesync detallado, conservando estado NTP, Python, hashes y marcas.

| Evidencia privada | Motivo | Comprobacion que sigue privada |
|---|---|---|
| PCAP/EVE y payloads completos | Trafico e identidades ajenos al calculo minimo | Emparejamiento DNS desde bytes, TTL/nombres, perdida y fidelidad de extraccion; se cotejan resultados intermedios |
| Cabeceras TX y refid normal original | Identificadores de red/fuente | Identidad original de interfaz/fuente; la discordancia de peticiones TX i5/i6 si se recalcula |
| Instantaneas completas VIP/daemon | Identidades de infraestructura | Identidad de instancia comun; se coteja su dictamen valido |
| Transacciones y logs completos de servidor | Payloads y rutas | Conciliacion desde payload; conteos se recalculan desde filas proyectadas |
| Estado vivo y respaldos | No reproducible retrospectivamente | Parada/despliegue cotejados con registros |

No se publica un nuevo extracto PCAP de este intento. La reproduccion de decisiones y calculos desde entradas intermedias queda cubierta; la verificacion independiente integral desde paquetes permanece pendiente y no se declara completa. El extracto historico 420/419 enlazado en el informe corresponde a otra ejecucion. Las cotas fisicas desconocidas siguen null, sin sustituirlas por valores sinteticos.

Verificacion registrada desde clon limpio del commit `377aff2`: [salidas y comandos](verificacion-clon.json). Las dos reproducciones y nueve regresiones pasaron; este registro adicional no modifica las entradas verificadas.
