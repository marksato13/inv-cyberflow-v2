# Adopción prospectiva V3: secuencia detenida por límite técnico

**Dictamen revisado: no aprobado. No se inició una nueva hora integrada ni las 49 h.** Se conserva el despliegue coordinado del candidato `7bcc77e913c5244e3234f0a1612e4ae99892dcf1`, sus respaldos y todos los resultados históricos. ID técnico: `ADOPCION-V3-20261207T033000Z`. La fecha del directorio corresponde al 6-dic en America/Lima; los registros conservan sus timestamps UTC originales del 7-dic.

## Resultado y discrepancia del ejecutor

Se registró antes de comenzar un máximo de **240 s** sin generadores. Inicio 1796614345.8395393 (2026-12-07 03:32:25.839539 UTC), límite 1796614585.8395393; fin registrado 1796614586.0739386 (03:36:26.073939 UTC). Duración emitida: **240.23440051078796 s**; exceso **0.23440051078796 s**. Restar los epochs produce una diferencia mínima de microsegundos frente al campo de duración porque el ejecutor hizo dos llamadas consecutivas a time.time(); ambos cálculos superan 240 s.

El ejecutor escribió `aprobada: true` porque comprobó la cadena funcional pero omitió comparar su duración final con el máximo. Además, su bucle duerme 0,5 s y valida controlador/vigía al salir; por diseño puede rebasar el plazo registrado. **Es un defecto del arnés técnico preparado en esta tarea, no evidencia de fallo NTP ni de C10.** Se conserva su código y resultado original, sin reescribirlos. La revisión aplica el máximo ya fijado: `no_aprobado`. No se incorpora tolerancia a posteriori, no se amplía el límite y no se repite. La hora quedó bloqueada antes de preparar su directorio o lanzar generadores.

## Despliegue y versiones

Modo adoptado: `diagnostico_adquisicion_v3`; atribución física indeterminada si faltan cotas. El manifiesto por rol fija 20 archivos del bastión y 5 de Sensor1/DC1. Se actualizaron siete archivos del bastión y dos por equipo de adquisición; las demás dependencias se cotejaron sin cambios. Se respaldó primero en los tres equipos, se verificaron hashes originales, después se instalaron cambios mediante reemplazo atómico por archivo y se comprobaron hashes finales e imports. Las bibliotecas nativas existentes se conservaron y cargaron correctamente. La transacción entre equipos es coordinada, no atómica distribuida; una excepción de instalación habría ejecutado reversión en orden inverso.

`procedimiento-despliegue.py` conserva las acciones de respaldo/instalación/reversión. Para revertir, restaurar exclusivamente las rutas del manifiesto desde `revisiones/ADOPCION-V3-20261207T033000Z/respaldo`; los archivos nuevos se retiran a esa revisión, no se borran. Verificar después cada hash original. No se efectuó reversión porque la instalación fue conforme; el veto es del arnés técnico. No se modificaron generador, v2ctl, C10, cierre global, V1 ni modos por defecto.

| Equipo/rol | Python real | Comprobación |
|---|---|---|
| Bastión: supervisor, auditor, controlador, vigía | 3.13.5 | 115 tests unittest aprobados; imports y hashes |
| Sensor1: sonda y vigilante | 3.12.3 | 115 tests unittest aprobados; imports, hashes y ABI nativa |
| DC1: sonda y vigilante | 3.13.5 | 115 tests unittest aprobados; imports, hashes y ABI nativa |
| Clientes: generador/v2ctl conservados | 3.12.3 | versión consultada; sin código nuevo ni generación |
| Clon local candidato | 3.14.3, pytest 9.0.3 | 495 tests y 72 subcasos aprobados; 12 omitidos de comprobar_parado por plataforma, ejecutados después en Linux |

La primera pasada Linux falló en un test porque faltaban dos fixtures públicos `kernel-*-alineado-intento17.json` en staging. Se conservó el fallo y se añadieron esos dos archivos del mismo commit; la repetición **offline** pasó 115/115 en cada equipo. No fue repetición de medición ni cambio del candidato. No se instaló pytest en el laboratorio: los tests usan unittest estándar.

## Cadena real observada

El supervisor se lanzó con `--regla diagnostico_adquisicion_v3`, `--modo vip_mismo_reloj`, `--referencia 10.10.60.1` y adquirente nativo. El controlador y el vigía leen el mismo `control.json`; el auditor nuevo y cada consulta registran el modo. El vigilante continuo conserva explícitamente su subprotocolo `observacion_intervalos_v2`, tal como define V3: no es una selección accidental de la puerta NTP histórica.

La inicialización real conservó primera lectura pendiente y segunda comparación válida dentro de su plazo vigente de 3 s. Tres tandas técnicas a epochs 1796614380, 1796614440 y 1796614500; 8 consultas por equipo en cada tanda: **48 consultas, 48 TX/RX válidos, cero adquisiciones inciertas observadas en esta comprobación**. Se conservaron bytes NTP seleccionados, flags y brackets. Auditor: `integra_sin_cota_fisica`; controlador conforme; vigía conforme sin ordenar parada. El tratamiento de incertidumbre, errores y pérdida de evidencia se verificó offline; no se afirma haber observado esos fallos en esta comprobación real.

La cancelación técnica fue explícita; el registro final confirmó V2 detenido, V1 activo y Clientes encendida sin generadores (`rc=0`, cero fallos/no verificados). Los vigilantes tienen 230 lecturas por equipo y no cierre natural de hora: fueron cancelados al terminar la comprobación. No se presenta esa cancelación como cierre de una hora completa.

## Hora, conteos y C10

No hay ID nuevo de generación, perfiles ni tramos ejecutados: duración integrada **0 s**, conteos nuevos por P1–P6 y T1–T5 **0**, manifiestos nuevos de generador/archivador **no creados**, C10 nuevo **no evaluado**. El preflight y tres tandas técnicas de esta comprobación no se reutilizan como tandas frescas de una hora. El plan futuro dentro del supervisor solo permitía verificar la cadena; se canceló antes de él. No se lanzó el preflight efectivo de captura ni el cierre formal de una hora inexistente.

El intento histórico `V2-ARRANQUE-D60-20261206T031336Z` conserva su dictamen no_aprobada. [La tabla DNS](dns-420-a-419.json) enlaza los 420 intercambios proyectados con los 419 comprobados: el restante es la sonda `v2ctl`, contexto `sondear`, a 03:14:39 UTC antes del generador. No se eliminó ningún paquete para aprobar ni se cambió C10.

## Saneamiento y verificación independiente

Las entradas públicas son selecciones explícitas; los originales permanecen privados. Para las consultas técnicas se omite la cabecera de red del error queue TX, conservando la petición cuyo sufijo se cotejó en el original; el refid NTP se sustituye mediante mapa biyectivo de cuatro bytes. Se conservan tiempos/brackets exactos, petición, campos de respuesta necesarios y flags. Se publican todas las lecturas del vigilante con nombres de equipo sustituidos por roles.

Recalculable: duración y veto; validación de las 48 consultas proyectadas; comparaciones del vigilante; tiempos de inicialización; conteos y correspondencias de filas/tokens de la tabla DNS. Solo cotejado: fidelidad de cabeceras TX omitidas y refid original; identidad real de daemon/VIP a partir de instantáneas privadas; veracidad del estado remoto de procesos/servicios; relación de los 419 IDs de generador con payload/JSONL privados. La tabla enlaza cada fila al contraste privado por índice e ID y conserva su hash; esa autenticidad no se demuestra solo con un hash público.

Pendiente: corregir y revisar el arnés de duración antes de otra comprobación autorizada; no se ha hecho durante este intento. Los registros no justifican modificar la sonda o relajar límites. [Reproducción](REPRODUCCION.md), [índice](INDICE.md) y [SHA-256](SHA256.json).
