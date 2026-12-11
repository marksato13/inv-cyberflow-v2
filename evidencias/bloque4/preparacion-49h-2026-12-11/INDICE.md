# Índice de evidencias

| Conclusión | Entrada o resultado | Alcance |
|---|---|---|
| ×2/×4/×8 anteriores no válidas | `medicion-anterior-proyeccion.json` | RC y colisiones conservados; PCAP privados |
| Decisión temporal del auditor pasivo | `auditor-proyeccion.json`, `reproduccion-esperada.json`, `reproducir_preparacion.py` | Recalculable sobre proyección; contenido de tramos cotejado en privado |
| Fallo del arnés impide `TERMINADO` | `pruebas-linux.json`, `test_arnes.py`, `replicar_pcap.py`, `medir_cierre_v2.sh` | Pruebas sintéticas offline |
| Desfase común fijado antes del ensayo R2 | `plan-medicion-r2.json`, `planificar_escala.py` | No modifica relojes ni datos históricos |
| Conservación y lectura tras compresión | `tests/test_comprimir_cierre.py` en raíz del repo; `compresion-linux-r2.json` | Pruebas y medición sobre copias; hashes de ambos formatos |
| Compatibilidad Sensor1 | `compatibilidad-sensor-compresion.json` | 15 regresiones en Python 3.12.3 |
| Suite y fallos de entorno conservados | `pruebas-resumen.json`, `ejecutar_pruebas.py`, `dependencias-pruebas.json` | No se oculta la pasada fallida de Git |
| EVE sin rotación y crecimiento observado | `crecimiento-proyeccion.json`, `estado-servicios.json` | Dos fotos; la inicial es sintácticamente inválida y se declara |
| Reserva, CSV y coexistencia | `presupuesto-entradas.json`, `presupuesto-49h-v4.json`, `presupuesto_v4.py` | Cálculo reproducible; hipótesis todavía pendientes de validación |
| Volumen y daemon-reload | `estado-servicios.json` | Montaje activo y `NeedDaemonReload=no` observados |

`README.md` contiene la lista única de pendientes y el estado del despliegue.
`SHA256SUMS` identifica los archivos seleccionados de esta entrega. Los originales
privados no se incluyen ni se sustituyen con datos sintéticos.

| Verificacion adicional | Evidencia | Alcance |
|---|---|---|
| Clon limpio remoto | `verificacion-clon.json` | Hashes y decisiones recalculados, 4+18 pruebas aprobadas y una omision |
| Candidato y diferencias por equipo | `candidato-manifiesto.json`, `inventario-antes-despliegue.json`, `plan-despliegue.json` | 168 fuentes; no se confunde VERSION nominal con hashes reales |
| Compatibilidad y reversion preparadas | `staging-candidato.json`, `instalar_candidato.py`, `test_instalar_candidato.py` | Cuatro equipos, 136 modulos, 16 shell y siete regresiones por equipo; sin instalacion |

La revisión estática y los límites de escala están en `REVISION-CIERRE.md`.
`comparacion-salidas-A-r2.json` y `comparacion-csv-A-r2.json` documentan el cotejo
privado de 2.142 filas: 28 características idénticas; diferencias de identificadores
y rutas de copia. `colectar_medicion.py` selecciona muestras y hashes sin publicar
PCAP/EVE; `evaluar_medicion.py` aplica la aceptación fijada al resumen de cierre.
