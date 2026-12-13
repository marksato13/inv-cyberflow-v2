# C49 · Resolución parcial del preflight

**Bloqueado por evidencia insuficiente de aislamiento C13 en srv-dmz.** Corte del 13 de diciembre de 2026 a las 11:38:20 de Lima. No se inició ninguna de las 49 h. No se invocó el lanzador, no se hicieron sondas de generación y no existe ID experimental. Sin cambios en la imagen de cuota, V1, servicios del laboratorio, reglas de red, programa, semillas o criterios. El administrador activó temporalmente el acceso SSH de HV-DATA. No se cambió su política de inicio desde esta tarea.

El [corte original del preflight](https://github.com/marksato13/inv-cyberflow-v2/blob/35d36435d5f3d0f555ab1ca17eef506d04565180/evidencias/bloque4/preflight-c49-2026-12-13/README.md) mantiene sus cuatro fallos y la parada indeterminada en aquel momento. Los resultados siguientes son verificaciones dirigidas posteriores. La [admisión técnica](https://github.com/marksato13/inv-cyberflow-v2/blob/85d77a859502dce6a279dc1dd74e101fdd62c64d/evidencias/bloque4/particionado-cierre-2026-12-11/admision-v10-cuota-20261213/README.md) sigue siendo la referencia para cuota, presupuesto y diseño. Reproducir cada corte anterior en su propio commit.

## Controles resueltos

[Recibos de resolución](resolucion.json) · [Código del ajuste](https://github.com/marksato13/inv-cyberflow-v2/commit/55ceadb30d4dfbf6187bb4cca2149ac6cd6a8b59) · [Despliegue](despliegue.json).

| Control | Comprobación y resultado |
|---|---|
| Identidad del CORE | El operador leyó por consola la identificación, interfaz de gestión, selección de clave y bloque público SECSH de `show ip ssh`. OpenSSH y SHA-256 sobre el bloque decodificado coincidieron con la oferta del equipo. Se respaldó el registro de confianza del bastión y se probó la nueva entrada con verificación estricta antes de reemplazarla. Una única línea cambió. Mismos propietario, grupo y permisos. Esta verificación no determina la causa del cambio de clave. |
| SPAN | Los tres comandos de lectura devolvieron RC 0. Sesión 1 en ambos sentidos de Gi1/0/23 y Gi2/0/23 hacia Gi2/0/19, en monitorización a 1 Gb/s con MTU 9198. |
| HV-DATA y parada | Inventario RC 0 y coincidencia única de nombre y VMX de LAB-CLIENTES encendida. A las 11:28:17, `comprobar_parado.sh` instalado terminó con RC 0, once controles conformes, cero fallos y cero no verificados. V1 activo, sin generadores, referencias, archivador ni candado de captura. |
| Exclusión de V1 | En Sensor1, `exclusion_v1.py --toml <copia-privada> --desde <inicio> --hasta <fin>` cubrió por separado la ventana inicial de 185 070 s y un ejemplo efectivo de 181 820 s, con guardas. Respaldo idéntico, reglas anteriores y TOML real intactos, copia de trabajo retirada. La exclusión real se reserva para el intervalo de la ejecución. |
| Atención | El responsable de MARK-C49-001 confirmó guardia de captura y cierre. El acuse de un aviso simulado en otra consola del bastión coincidió por SHA-256. Debe permanecer hasta que el relevo acepte y quede registrado con hora, responsable e ID. Quedan vigentes los [plazos e intervención del cierre](../../particionado-cierre-2026-12-11/admision-v10-recibos-20261213/README.md#atención-del-cierre). El ejercicio acredita lectura manual en ese momento. No hay avisos automáticos ni evidencia de atención futura. |

## C13 vigente

[Proyección del candidato](c13-candidato.json) · [Comprobación del lector instalado](c13-instalado.json) · [Regla C13](../../../../docs/BLOQUE4-CRITERIOS-PROLONGADOS-2026-11-29.md).

El nuevo [lector](../../../../operacion/aislamiento_c13.py) consulta los conjuntos de forma independiente y distingue retorno fallido, salida inválida y presencia de elementos. En preflight los estados desconocidos impiden iniciar. La salida del lector es 10 más el número de grupos no conformes si hay alguno. El preflight de laboratorio completo sigue devolviendo 1 ante fallos. El vigía V10 conserva recibos y valores desconocidos. Un positivo confirmado mantiene la regla de invalidación y parada incluso cuando otro campo sea desconocido. El control final conserva los códigos y escribe `no_verificado` en vez de asignar cero. No cambia la regla científica de suficiencia ni el tratamiento de las muestras históricas.

| Consulta | RC | Valor aceptado |
|---|---:|---|
| Conjunto limitados | 1 | desconocido |
| Conjunto bloqueados | 1 | desconocido |
| Agente con aplicación habilitada | 0 | 0 |
| Líneas de reglas en DC1 | 0 | 0 |

Ambos cortes del lector dieron **RC 11**. Los dos conjuntos forman un solo grupo de preflight. El listado independiente no encontró la tabla. No se atribuye un positivo ni un cero a los conjuntos ausentes. El preflight completo y el control temporal efectivo no se relanzaron. Se mantiene el veto de la plantilla técnica.

## Fuente alternativa en revisión, fuera de la ejecución

[Proyección de los recuentos](alternativa.json) · [Referencia del modo sombra](https://github.com/marksato13/inv-cyberflow-sistema/blob/5d849bf6e072a23b4763d5ab7392aafedb2d31a7/deploy/etapa4/srvdmz/estado_sombra.py).

A las 11:29:05, las consultas JSON de inventario de tablas y reglas completas en el espacio de red consultado devolvieron RC 0, sin advertencias. Ambas respuestas contenían metadatos y cero objetos. El agente V2 estaba activo, con PID estable y sin opción de aplicación en la unidad y en el proceso. El servicio anterior estaba inactivo y su temporizador inactivo y deshabilitado. La unidad anterior conserva la opción de aplicación configurada. No se ha descartado que otra instancia o un cambio posterior altere el estado.

La traza tenía **88 606 líneas, 152 eventos de aplicación y cero líneas inválidas**. Se cotejó por hash el mismo prefijo de la traza durante el análisis de fechas. El evento de aplicación más reciente corresponde al 22 de noviembre a las 18:11:36 de Lima. El agente observado arrancó el 10 de diciembre a las 18:31:21. Las dos marcas de los 152 eventos preceden al arranque. De 11 621 entradas desde ese arranque, ninguna figura como aplicación. Se preserva el denominador completo. La existencia de eventos históricos impide presentar esta revisión como aprobación del verificador global de sombra que considera la traza entera.

**Propuesta para revisar.** Si se aceptase prospectivamente comprobar la ausencia efectiva de restricciones cuando no existe la tabla, exigir listados íntegros concordantes en el mismo espacio de red, consulta de unidad y proceso, estado del temporizador, trazabilidad desde un extremo fijado antes de iniciar y acuse de cada lectura. Si la tabla existe, mantener las consultas directas. Registrar fuente y códigos por separado, sin fabricar los ceros de los conjuntos omitidos. Conservar las comprobaciones de DC1 y exclusión V1. Una lectura incompleta, contradictoria o fuera del intervalo deja evidencia insuficiente. Antes de adoptarlo habría que acordar la regla y validarla en preflight, vigía y dictamen. Esta fotografía no demuestra continuidad ni ausencia de otros mecanismos de filtrado. No se crearon conjuntos vacíos ni se incorporó la alternativa a los ejecutables.

## Despliegue y límites

En VM-GESTION se actualizaron `preflight_lab.sh`, `contadores_lab.sh` y `vigia_v2.py` con respaldo, conservando 0664, 0664 y 0644. Se añadió `aislamiento_c13.py` con 0644. El cálculo de GB en el control auxiliar evita el desbordamiento de enteros de algunas variantes de awk. No se ajustaron límites. Los otros 17 archivos del inventario del bastión se mantuvieron. Se comprobaron 21 huellas, lectura real de C13, rechazo de recibos vacíos, sintaxis, respaldos y ausencia de candado. Para revertir fuera de captura, comprobar los hashes actuales y restaurar los tres originales del directorio de revisión indicado en el recibo mediante sustitución atómica, apartar el módulo añadido solo tras verificar su hash y cotejar los originales. Conservar los respaldos. La reversión reintroduciría el problema de conteo y no autoriza el inicio.

Incidencias de preparación conservadas. En Windows el aislamiento de directorios temporales impidió completar la primera prueba y se verificaron después 47 casos. En Linux dos paquetes de revisión omitieron sucesivamente archivos usados por la inspección estática. Los recibos se conservan en [linux.json](linux.json). La selección completa pasó 48 casos, incluida integración bash con SSH simulado. Un error de comillas del instalador local se corrigió antes de conectar y una comprobación inicial de permisos rechazó los modos de grupo existentes antes de la copia. Se verificó que no hubiera instalación parcial y se exigieron los modos originales.

## Reproducción sin laboratorio

Desde la raíz del commit de este informe con Python 3.11 o superior, biblioteca estándar, bash, awk y utilidades Linux, usar estos comandos. En Windows se omite la integración específica de Linux.

```bash
sha256sum -c evidencias/bloque4/preflight-c49-2026-12-13/resolucion/SHA256SUMS
python3 -B evidencias/bloque4/preflight-c49-2026-12-13/resolucion/verificar.py
python3 -B -m unittest -v tests.test_c13_preflight tests.test_criterios_prolongados tests.test_revisar_criterios tests.test_vigia
```

[Manifiesto](SHA256SUMS) · [Verificador](verificar.py) · [Huellas de los registros privados](huellas-privadas.json). El verificador recalcula la interpretación del lector, su RC y los campos C13 faltantes, y coteja los archivos y controles. Su RC 0 acredita reproducir el bloqueo. Las horas, los recuentos internos de la traza, el acuse humano, la identidad del switch y las lecturas del hipervisor proceden de recibos. Su verificación independiente en origen requiere acceso privado. El registro compartido conserva la identidad del responsable. No se publican claves de host, datos de terceros, trazas brutas o configuraciones privadas.

**Para continuar** se necesita resolver la fuente admisible de C13. Antes de generar tráfico serán necesarios el preflight del intervalo real, la exclusión respaldada y verificada, disponibilidad de la guardia, ID propio y materialización del contrato común con huellas coincidentes y el inventario actualizado. No se hereda el SHA del simulacro ni se modifica a mano la autorización del contrato. Sin reintento automático.
