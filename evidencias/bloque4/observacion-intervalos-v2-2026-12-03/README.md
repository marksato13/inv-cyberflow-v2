# Implementación prospectiva observacion_intervalos_v2

[Protocolo, resultados y plan de validación real](../../../docs/BLOQUE4-OBSERVACION-INTERVALOS-V2-2026-12-03.md).

Solo desarrollo y simulación offline. No se desplegó ni se inició ninguna tanda, hora o captura. Los dictámenes históricos siguen intactos.

Desde la raíz del clon:

```sh
python -m pytest tests/test_observacion_intervalos.py tests/test_regla_temporal_prospectiva.py -q
python -m pytest -q
python evidencias/bloque4/observacion-intervalos-v2-2026-12-03/reproducir.py /ruta/nueva/simulaciones-v2
python evidencias/bloque4/sonda-incremental-2026-12-03/reproducir.py
```

El tercer comando genera los 16 archivos completos (~1,14 GB), sin red, y verifica hashes/dictámenes contra `resultados-sinteticos.json`. Usa un directorio nuevo; no sobrescribe intentos. Los tiempos/memoria dependen del equipo y se registran, no se fuerzan a coincidir. Los originales sintéticos locales se conservan en `sinteticos/`, fuera de Git por tamaño; son íntegramente regenerables. No pertenecen al conjunto de investigación ni requieren originales privados.

La suite final contiene 479 pruebas aprobadas, 68 subcasos aprobados y 12 omitidas en Windows. Los logs anteriores se conservan: suite-completa corresponde al estado previo al consumidor DNS; suite-final incluye ese consumidor; suite-publicacion añade configuración no finita y suite-cierre-publico exige cierre explícito en los consumidores finales. `compatibilidad-historica.json` acredita los archivos de criterio/sonda/programas intactos; `reproduccion-historica.txt` conserva el resultado anterior. `hashes-codigo.json` identifica el contenido revisable. Las simulaciones de fallo continúan offline para comprobar la persistencia del fallo en el auditor; el controlador operativo se prueba aparte deteniendo con un ejecutor falso.

No se requieren nuevas referencias de dictámenes históricos: este modo separado no los sustituye. Despliegue y validación real pendientes de revisión.

## Verificación del commit publicable

Commit de código `b7a6ecbd7d94a7cfe7c0dae9324b4fc3b45f25e5`. [Clon limpio, copia UTF8](clon-limpio-utf8.txt): hashes de código coincidentes, regresiones aprobadas, reproducción histórica intacta y ocho simulaciones regeneradas completas (16 archivos) con hashes/dictámenes idénticos. [Resumen y codificación](verificacion-publicacion.json); [registro original](clon-limpio.txt). No se copiaron originales privados al clon. Se conservan las incidencias de publicación: comprobador de CRLF y lectura UTF8 de salida Windows mixta; ninguna fue fallo de prueba o ejecución del laboratorio.
