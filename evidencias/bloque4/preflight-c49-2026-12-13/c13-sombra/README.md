# C13 · validación prospectiva del modo sombra

**Fuente compatible en los cuatro cortes de revisión. Las 49 h siguen bloqueadas.** La rama de revisión no se ha instalado. La decisión del banco solo se refiere a la fuente de evidencia de aislamiento. No crea permisos ni modifica la plantilla de captura.

[Protocolo fijado antes de medir](https://github.com/marksato13/inv-cyberflow-v2/blob/cf671cfce89539f10d9265e3431453509f77f01c/evidencias/bloque4/preflight-c49-2026-12-13/c13-sombra/PROTOCOLO.md) · [Código probado](https://github.com/marksato13/inv-cyberflow-v2/commit/9a0552307f3872769144f4d60206548782c83a18) · [Pruebas Linux](linux.json) · [Recibos administrativos](campo.json) · [Reproducción](verificar.py) · [SHA-256](SHA256SUMS)

## Decisión y alcance

El [último preflight estricto](https://github.com/marksato13/inv-cyberflow-v2/blob/6df615e4fd84b95b332b1955e40c209722901d15/evidencias/bloque4/preflight-c49-2026-12-13/resolucion/README.md) conserva RC 11. Los dos conjuntos devolvieron RC 1 y sus valores continúan desconocidos. Los dos cortes históricos se recalculan con el lector estricto. Las pruebas del banco usan el identificador de modo `c13_sombra_revision_1` y un directorio diferente. El instalador, la imagen de cuota, las reglas, servicios, exclusiones V1 y el programa de 176 400 s quedan intactos. No se lanzó tráfico experimental, una hora adicional ni la captura prolongada.

En la propuesta, los listados independientes de tablas y de reglas de srv-dmz se solicitan antes de decidir la fuente. Se exige JSON válido, una única cabecera de metadatos compatible en ambas salidas, sin diagnósticos, misma identidad de agente y espacio de red verificado frente a PID 1 y al agente. Se comprueban también ExecStart, argumentos del proceso, temporizador y servicio previo. La consulta de DC1 se mantiene independiente.

| Situación | Decisión de la revisión |
|---|---|
| Ambos inventarios contienen exclusivamente metadatos | Fuente `ausencia`. Sin consultas directas ni valores numéricos para los conjuntos inexistentes. |
| Está la tabla prevista en ambos | Fuente `directa`. Exigir los dos conjuntos y la comprobación del agente con el lector estricto. Un error no habilita la otra fuente. |
| Otro inventario, desacuerdo, cambio de fuente, corte fuera de plazo o evidencia incompleta | Evidencia insuficiente. No se atribuye contaminación. Se bloquea la continuación. |
| Miembro en un conjunto, DC1 con reglas, aplicación o modo de aplicación comprobado | Fallo, incluso ante otra insuficiencia. Se conservan las dos listas de motivos. |

## Comprobación administrativa del 13 de diciembre de 2026

ID técnico `C13-REV-1797181786`. Horas de Lima (UTC−5). Se fijó a las 12:09:06.819 el intervalo de 12:09:46 a 12:14:56. Huella del plan canónico `de997a80dff140db621c28c7e492f7427dc065b90e6016859d294d70826e52b7`. El banco del bastión cotejó 43 archivos del paquete Linux. La orden de campo, ya ejecutada una vez en la carpeta privada aislada, fue `python3 -IB operacion/banco_c13.py --solo-lecturas-administrativas`. La reproducción pública no requiere ejecutarla.

| Corte | Inicio | Fin de la decisión | Filas acumuladas | Filas añadidas | Última marca de traza | Resultado |
|---|---|---|---:|---:|---|---|
| Preflight | 12:09:21.000 | 12:09:24.809 | 88 727 | Línea base | 12:09:17.047 | RC 0 |
| Vigía 1 | 12:09:48.000 | 12:09:51.036 | 88 728 | 1 | 12:09:37.648 | Continuar revisión |
| Vigía 2 | 12:14:50.000 | 12:14:53.545 | 88 743 | 15 | 12:14:38.179 | Continuar revisión |
| Contadores finales | 12:15:41.000 | 12:15:44.155 | 88 746 | 3 | 12:15:37.982 | RC 0 |

El muestreo del vigía cubrió los extremos con separaciones de 2, 302 y 6 s, redondeadas al segundo. Las cuatro decisiones tardaron menos de 4 s cada una. Los ocho inventarios válidos se limitaron a metadatos. DC1 dio cero líneas con RC 0 en los cuatro cortes. La identidad del agente se mantuvo y no hubo opción de aplicación en proceso ni unidad. Se observaron el servicio anterior inactivo y su temporizador inactivo y deshabilitado.

Entre el prefijo y el cierre se añadieron 19 líneas y 5 028 bytes (de 23 479 529 a 23 484 557 bytes). Las 19 incluyen las guardas. La última marca cubrió el extremo final por 41,982 s. Se verificó identidad de archivo y encadenamiento de los tres prefijos. No hubo retrocesos, líneas inválidas ni aplicaciones nuevas. La separación máxima comunicada al comprobar las extensiones fue de 20,607 s redondeada hacia arriba al milisegundo. Se conservaron las 152 aplicaciones históricas anteriores al arranque del agente. El verificador histórico que considera toda la traza conserva su alcance propio.

**Resultado de la fuente** `compatible` con RC técnico 0. **Resultado de C13 completo** `ok=null`, con `exclusion_v1` pendiente en este ensayo sin captura. La bandera `habilita_captura` es falsa en todas las decisiones. La comprobación terminó a las 12:15:44.158. Se cotejó el paquete al terminar y se constató que no había marcador de captura. No se ejecutó el preflight completo del intervalo de investigación.

La entrada de revisión de `preflight_lab.sh` y la de `contadores_lab.sh` reciben el plan y la serie por entrada estándar. `VigiaRevisionC13` entra por `Vigia.supervision` con el tiempo de inicio de la adquisición. El fin de decisión se guarda aparte. Solo C13 consume los datos del laboratorio. Las demás consultas y el actuador del vigía están desconectados. Los campos auxiliares vacíos de esa supervisión no informan del estado de Sensor1 o Clientes. `criterios_prolongados.aislamiento_revision_c13` contrasta las dos filas y recalcula los prefijos. `revisar_criterios.c13_revision` separa el resultado de la fuente de la exclusión independiente de V1. El control normal nunca consume esta serie.

## Reproducción sin laboratorio

Desde la raíz del commit de esta entrega, en Linux con Python 3.11 o posterior, biblioteca estándar, Bash y utilidades GNU, ejecutar lo siguiente.

```bash
D=evidencias/bloque4/preflight-c49-2026-12-13/c13-sombra
sha256sum -c "$D/SHA256SUMS"
python3 -B "$D/verificar.py"
python3 -B -m unittest -v tests.test_revision_c13 tests.test_c13_preflight tests.test_criterios_prolongados tests.test_revisar_criterios tests.test_vigia
```

Linux con Python 3.13.5 dio **66/66** en 3,734 s. Son 48 regresiones anteriores y 18 pruebas nuevas en [test_revision_c13.py](../../../../tests/test_revision_c13.py). Windows dio 63 correctas y 3 omitidas por requerir Linux. El banco usa datos técnicos inventados en las pruebas. Fuerza la parada en cada uno de los cuatro puntos por separado, cambia la fuente, degrada permisos, recibos y traza y comprueba pérdida de lecturas, sustitución del agente, inicio y fin de exclusión y fallo simultáneo. La exclusión completa satisfactoria solo se inyectó en pruebas offline.

El verificador comprueba las huellas del paquete y reconstruye los recibos serializados, el calendario, las decisiones por prefijo, el registro de supervisión y el cierre. También verifica en memoria diez casos negativos derivados de copias de los recibos. El resultado esperado es RC 11 en ambos cortes estrictos, cuatro decisiones compatibles de fuente, C13 completo indeterminado por exclusión V1 y captura inhabilitada. Un RC 0 del verificador significa reproducción satisfactoria del dictamen publicado. Las huellas históricas de otros paquetes corresponden a sus respectivos commits.

## Límites y siguiente decisión

Los originales de la traza permanecen privados en srv-dmz. Se publican agregados, identificadores seudonimizados, recuentos, tiempos, códigos y hashes. La verificación de los listados en origen, procesos, permisos, estado de V1, contenido original y prefijos reales requiere acceso privado. La coincidencia de huellas publicadas acredita coherencia interna, sin atestación externa de los servidores. El muestreo y la traza de ese agente no descartan otra instancia, mecanismos ajenos o cambios entre consultas que no hayan dejado rastro.

La ventana técnica tiene cuatro citas fijas y un límite local de lectura de 64 MiB por corte. Su calendario no puede usarse directamente para 49 h. No se extrapola cobertura, coste ni crecimiento. Antes de usar esta alternativa se requiere decisión expresa sobre la fuente, integrarla en la cadencia ordinaria y los contratos operativos con su despliegue verificado, y completar el preflight real, incluida la exclusión V1 del intervalo íntegro, la guardia y el contrato común. La comprobación longitudinal se hará solo si se habilita la ejecución. No hay reintento automático.
