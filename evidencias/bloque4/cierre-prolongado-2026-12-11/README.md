# Preparación del cierre prolongado — estado al 11 de diciembre de 2026

El ensayo [R2 conforme](../preparacion-49h-2026-12-11/CIERRE-FINAL.md), el despliegue operativo `43c2745` y los históricos conservan su resultado. Esta rama prepara cambios offline. No se desplegó ni ejecutó otra hora, las 49 h, ni tráfico diagnóstico.

## Diagnóstico de memoria

| Camino | ×1 RSS / VM (KiB) | ×8 RSS / VM (KiB) | Estructuras que crecen |
|---|---:|---:|---|
| `calidad_extremo` | 225.388 / 235.460 | 1.660.524 / 1.678.480 | Paquetes, eventos por conexión e ISN, pares y percentiles globales. Los timestamps de todas las tramas eran una lista adicional. |
| `calidad_copias` | 124.904 / 134.196 | 553.100 / 562.908 | Tramas por identidad, grupos de copias, marcas de referencia y cubetas de 10 ms. |
| `extraer` | 90.400 / 99.924 | 95.116 / 104.272 | Ventanas y ordenamiento acotado según el caso. Crecen sus salidas de disco. |
| `verificar` | 191.764 / 202.628 | Sin medición ×8 | ×4 llegó a 225.500 / 236.860. Retenía todo el CSV además de índice y contexto de referencia por ventana. |

Fuente: `medicion-r2-final/resumen.json` del cierre R2. Las columnas son máximos muestreados por proceso. El crecimiento medido no aísla cada clase de objeto, ni ese conjunto repetido comprueba diversidad real.

## Correcciones evaluadas

- `comparar_extremo` acumula cantidad y extremos de la cobertura sin retener tiempos de tramas. Expira identidades abiertas al superar la ventana de copias y conserva igualdad en el límite. Mantiene el orden estable, la regla de VLAN, el estado por conexión y el cálculo histórico de desfase, que ahora consume un iterador.
- `copias_espejo` deja de buscar en grupos ya vencidos por tiempo, libera listas de copias al pasar a grupos y conserva las marcas solo si se coteja una referencia. Mantiene las comprobaciones de ambigüedad entre grupos vecinos, incluso si ambos ya cerraron.
- `verificar_v2` recorre el CSV dos veces. La primera cuenta y detecta constantes sin almacenar filas o conjuntos de valores. La segunda recalcula con los índices históricos, incluida la comprobación íntegra cuando se pide. Aún retiene diferencias y conteos requeridos por su informe, además del contexto de PCAP por ventana.
- `auditoria_eventos_pf` relee un miembro gzip por tramo con el índice en flujo. Verifica posiciones consecutivas y tamaño final. El mayor tramo todavía determina memoria y el auditor vivo mantiene su estado habitual.

Los casos técnicos generan 1.000 y 8.000 conexiones con ISN distintos y reutilizan puertos en la escala mayor. No reutilizan capturas de investigación. Los informes del comparador fueron idénticos byte a byte. Copias espejo produjo el mismo JSON tras normalizar solo la ruta del archivo de configuración entre clones. Los tiempos, muestras de RSS, espacio virtual y tamaño de directorio se conservan en `contraste-sintetico.json`. Cada ejecución instrumentada usa un proceso a la vez, con muestreo nominal de 50 ms en Windows. Su memoria virtual no se compara con `RLIMIT_AS` del laboratorio. El directorio incluye entradas y salidas, no es una atribución exclusiva de temporales.

En 8.000 conexiones el comparador pasó de 146,5 a 145,9 MiB RSS muestreados, y copias espejo de 57,2 a 57,1 MiB. Son cambios pequeños frente al crecimiento histórico. **La capacidad del cierre prolongado sigue sin acreditarse.** El procesamiento por conexión/identidad con respaldo en disco sigue pendiente para las estructuras dominantes. Debe conservar orden y estado global para reuso de tupla, ISN, referencias, copias en fronteras, empates y percentiles exactos. Falta medir la cadena completa sobre volumen previsto en Linux, incluido el verificador a la escala más alta, el caso de un flujo muy largo, y concurrencia de servicios y temporales. Las entradas técnicas aquí solo acreditan los casos ejecutados.

## Auditor, EVE y presupuesto

[Política y calendario prospectivo](POLITICA.md) fija criterios y guardas. Los extremos absolutos quedan sujetos al calendario de rotación real de A y B. `evaluar_auditor.py` exige fuente exacta, RC conservado, intervalo fijado y cotejo de almacén. `puerta-auditor-sintetica.json` registra los casos de cobertura, timeout y extremo/rotación insuficientes. **La prueba de campo no se ejecutó**. El auditor histórico conserva su resultado indeterminado. Hace falta confirmar el calendario con `newsyslog -n -v` en ambos pfSense y el acceso de lectura del auditor.

Se propone mantener EVE en solo anexión durante la captura y hasta el cierre C9. `evaluar_eve.py` y `puerta-eve-sintetica.json` verifican offline la decisión de continuidad y parada a partir de instantáneas. El verificador carece de conexión al controlador vivo. Falta verificar el escritor y las tasas de servicios reales, medir drenaje y conectar la puerta a la conservación de parciales antes de darla por operativa. Si se requiere administración en Sensor1, las lecturas concretas son `sudo -n logrotate --debug /etc/logrotate.conf` y `sudo -n journalctl --disk-usage`.

El [presupuesto v5](presupuesto-49h-v5.json) conserva temporales pico de 56,087 GB, coexistencia de EVE, y 20 % de reserva. El total estimado pico es 96,647 GB en Sensor1, con unos 5,849 GB sobre la reserva en la última foto, y 6,430 GB en el volumen del bastión. Este último incluye originales y gzip prácticamente incompresible. Son hipótesis conservadoras, no cotas de campo de los demás servicios.

## Reproducción y alcance

- Desde el checkout candidato, ejecutar `python -m pytest tests/test_auditoria_eventos_pf.py tests/test_comparar_extremo.py tests/test_copias_espejo.py tests/test_extraccion.py tests/test_archivado.py -q`.
- Para regenerar las entradas técnicas del contraste, `python evidencias/bloque4/cierre-prolongado-2026-12-11/contrastar.py --baseline RUTA_CLON_ED7704A --candidato . --salida DIRECTORIO_NUEVO`. Se esperan informes equivalentes y hashes iguales por escala entre versiones. El script escribe las entradas y salidas localmente. No se espera repetir los picos o tiempos exactos de Windows.
- `python evidencias/bloque4/cierre-prolongado-2026-12-11/presupuesto_v5.py` reproduce el presupuesto.
- `SHA256SUMS` cubre esta entrega. PCAP/EVE históricos privados y logs de servicio quedan fuera. La comparación actual usa tramas técnicas que se regeneran sin red.

## Pendientes vigentes

1. Terminar la separación por conexión/identidad o una solución equivalente, verificar los casos de borde y medir todo el cierre con datos técnicos variados a volumen y concurrencia previstos en Linux.
2. Confirmar el calendario de rotación y fijar extremos absolutos antes de una observación pasiva autorizada que registre RC y cubra las cuatro fuentes.
3. Validar capacidad, inodo, crecimiento y latencia de cierre reales de EVE y servicios. Integrar la puerta con el cierre de parciales y actualizar provisiones si la medición supera las hipótesis.

La preparación offline no habilita otra hora ni las 49 h.
