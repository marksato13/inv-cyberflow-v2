# Conciliación y despliegue prospectivo v2 — 4-dic-2026

Se conserva íntegro el intento OBS-V2-20261204-R1 y su manifiesto. Esta preparación tiene identidad nueva: OBS-V2-CONCILIACION-20261204-R2. No se aceptan hashes arbitrarios.

## Inventario y decisiones previas

[Inventario por archivo](INVENTARIO.md), [original de las 72 consultas](inventario-original.json) y [nuevo manifiesto por equipo](manifiesto-por-equipo.json): 24 entradas en bastión, Sensor1 y DC1, con ruta, función, uso en esta cadena, hash actual, procedencia y objetivo.

La copia de Vigía de Sensor1 coincide con 1ee111c y se conserva: no se ejecuta allí en esta cadena. El controlador operativo de Vigía es el del bastión y sí se actualiza. Los auxiliares de orquestación presentes en Sensor1/DC1 se identifican como copias fuera de función; no se sustituyen ni se confunden con dependencias de adquisición. La ausencia de libcf_reloj.so en el bastión es fuera de función: no adquiere esos relojes; en Sensor1 y DC1 es obligatoria y ambos binarios coinciden con c973bec4...0259f, conservados del despliegue incremental.

Los módulos nuevos obligatorios se instalan antes de medir: observacion_intervalos.py en los tres equipos y anotar_observacion_dns.py en el bastión. Ninguna dependencia obligatoria ya existente se acepta ausente. Los restantes ausentes de DC1 son programas del bastión que no se ejecutan ni importan en la ruta remota. El bastión conserva fuentes para contrastar los hashes remotos aunque no las ejecute localmente.

adquirir_reloj.py, medir_recursos_reloj.py y preflight_nativo.py tenían representación local de finales de línea mixta: al normalizar CRLF→LF coinciden exactamente con 22fd761. Se examinaron los bytes; no hay diferencias de lógica. Se instalan los bytes Git LF para fijar una representación única y alinear los hashes de contraste. El primer análisis de procedencia que solo contemplaba Git LF/CRLF uniforme no reconoció esa mezcla; se resolvió mediante igualdad completa normalizada antes de instalar, sin aceptar contenido desconocido.

## Instalación

[Resultado](resultado-despliegue.json) y registros en despliegue/: se revalidaron las 72 entradas antes de toda escritura, se crearon tres respaldos privados completos de operacion, se verificó cada archivo inspeccionado dentro de cada tar y se registró el SHA256 de los archivos de respaldo. Solo después se instalaron los objetivos mediante archivo temporal y rename. Los hashes finales coinciden en los tres equipos. Ninguna instalación parcial quedó abierta; no fue necesario revertir.

La reversión delimitada está implementada en instalar.py: recupera del respaldo únicamente archivos sustituidos, elimina únicamente los módulos nuevos del intento y vuelve a contrastar todos los hashes previos. Cualquier error mantiene el arranque bloqueado y registra las faltas. No se aplicó reversión en este despliegue correcto. Los tar completos permanecen privados en cada equipo; se publican rutas, hashes y comprobaciones. No se copiaron datos de investigación.

Sensor1/DC1: carga ctypes, firma int64_t[3]/retorno int, llamadas RAW→REALTIME→RAW y ldd sin dependencias ausentes. Es comprobación de ABI, no aprobación temporal. Bastión: importaciones de auditor/controlador/Vigía/supervisores/consumidor DNS y ayuda de comandos operativos. No se recompiló la biblioteca ni se cambiaron relojes, recursos o prioridades. El marcador VERSION global antiguo no se presenta como versión de todos los archivos: el manifiesto es la identidad de este despliegue delimitado.

## Validación real

Único ID previsto: OBS-V2-600-20261204-R2. validar_600.py registra el intervalo de 600 s antes de lanzar procesos; empieza con margen previo de 15 s, conserva todas las lecturas y el cierre, usa adquisición nativa explícita y no lanza generadores ni tandas NTP. Límites intactos: 50000 ns, 100 ppm, 1,2 s; control cada 0,2 s y frescura de 3 s. Cada fallo o insuficiencia detiene la secuencia y se conserva. Recursos mediante getrusage del hijo, fuera del bracket; incluyen escritura y serialización, no permiten atribuir causalmente pausas ni medir CPU ready del hipervisor. El controlador registra cada 10 s y consume incrementalmente todas las filas; no diezma las lecturas originales de 1 Hz.

Resultado temporal: **aprobada**, reproducido desde los dos archivos completos. Intervalo evaluado 2026-12-04 06:22:40–06:32:40 UTC: 600 s, sin generadores. 616 lecturas por equipo, con unos 615 s observados incluido margen previo. Ambos cierres completos y ninguna incidencia. Ver resultado-600.json, validacion/ y reproducir.py. Memoria pico del hijo: Sensor1 16000 KiB; DC1 15408 KiB. CPU usuario+sistema: ~0,250 s y ~0,298 s, respectivamente. Estas medidas incluyen adquisición, serialización y escritura del hijo; no separan el coste añadido de cada instrumento ni incluyen consumo del supervisor del bastión. Una prueba técnica no acredita la hora ni 49 h, ni atribución causal. La captura de 49 h no está autorizada. C10, pilotos y dictámenes anteriores permanecen intactos.

## Continuación condicional y detención

Tras aprobar los 600 s se continuó conforme a la autorización anterior de tres tandas frescas y hora condicionada. ID `OBS-V2-HORA-20261204T063352Z`. Programa Clientes: hash `3b33964d2e9b5541a79a3e8ca30387bcbebf52a16fc229f53c94b3c77eaccfc7`, 3600 s. Preflight de laboratorio aprobado (0 fallos). Exclusión V1 con respaldo, cobertura 06:24–09:44 UTC del 4-dic, conservada. No se lanzó todavía el generador ni el archivador de la hora.

El supervisor abortó a las **06:34:16,448 UTC**, unos **0,503 s** después de registrar su inicio: una lectura por equipo, todavía sin comparación adyacente. Sensor1 bracket 121 ns; DC1 101 ns. No son lecturas lentas ni demuestran un salto físico. `vigilantes_sanos` permite durante el arranque un archivo vacío hasta el plazo existente, pero un archivo con una sola lectura íntegra recibe `comparaciones_ausentes` de Maquina.resumen y provoca aborto. La condición de archivo vacío ya no se cumple. Es un defecto reproducido de la transición inicial del supervisor, no falta de precisión del adquirente.

**Cero tandas iniciadas, cero segundos de generación.** No existe preflight-aprobado.json, ni archivos tanda-*, ni cierre de hora; no se inventan. Las instantáneas de aborto y ambas lecturas se conservan. La preparación temporal queda bloqueada; no se repitió la serie. La instalación está reconciliada y completa, pero no debe describirse como preparación integrada terminada.

El ensayo de 600 s usa control externo con tres segundos de establecimiento antes de inspeccionar, conforme a su plan. Por ello pudo validar el adquirente/vigilante y ambos cierres, pero no probó esta transición del supervisor operativo. No se atribuye a ese ensayo un alcance mayor ni se modifica su aprobación. Tampoco se altera el intento anterior detenido por hashes.

Corrección pendiente propuesta: representar la primera lectura íntegra como arranque pendiente, únicamente dentro del plazo de inicio ya existente y esperando la siguiente muestra ordinaria. Sin aprobar preflight con una sola lectura, sin ocultar filas, sin ampliar 50 µs/100 ppm/1,2 s ni tolerar errores, primera lectura lenta, proceso muerto o plazo vencido. Deben añadirse regresiones de archivo vacío→primera válida→segunda ordinaria, extremo inicial insuficiente, ausencia de segunda, fallo/insuficiencia simultáneos y preflight aún bloqueado. **No se aplicó esta corrección ni se inició una nueva medición.**

## Estado final y reproducción

[Resultado de secuencia](resultado-secuencia.json), [parada global y procesos](parada-final-original.json). Global parado:si, 0 fallos/no verificados; pgrep temporal en bastión, Sensor1 y DC1 devuelve 1, stdout/stderr vacíos. V1 activo; Clientes encendida sin generadores. La primera consulta adicional de procesos falló por escape de comillas en la terminal; no se interpretó como ausencia y se sustituyó por consultas con retorno diferenciado registradas íntegramente. No se detuvo V1 ni se cambiaron relojes/prioridades.

`python evidencias/bloque4/conciliacion-v2-2026-12-04/reproducir.py` verifica 72 hashes, recalcula los dos cierres de 600 s y reproduce el aborto del supervisor con las primeras lecturas reales y la hora conservada. `reproduccion-local.txt` conserva un primer fallo de permisos del directorio temporal Windows; `reproduccion-permisos-locales.txt` es la pasada posterior satisfactoria. Ese fallo de entorno no pertenece al laboratorio ni se sustituye silenciosamente.

Se publican todas las lecturas, supervisión, recursos, planes previos, estados, instantáneas y comandos de estas etapas. Los tres tar de respaldo completos permanecen privados en sus equipos, con hashes y verificación de miembros publicada; no se puede revisar su contenido completo desde el repositorio. Los datos son exclusivamente diagnóstico técnico, fuera del conjunto de investigación. Ninguna conclusión de estabilidad de una hora, C10 o 49 h queda acreditada por estos 600 s.

## Revisión desde clon limpio

Commit de evidencia `3065d2d2261d768880db19d8cdf10815bb57f19c`: [registro satisfactorio](clon-limpio-ruta-corta.txt). Reproduce los 72 hashes desplegados, ambos dictámenes de 600 s y el aborto inicial; 61 hashes de evidencia coinciden. [Primer intento](clon-limpio.txt) conserva el fallo de checkout por rutas largas de Windows; la segunda comprobación usa ruta corta, sin modificar configuración global ni repetir mediciones reales.

Incidencia de publicación: `eventos-inicio-marcadores.json` coincidía con la regla genérica `eve*.json`. Se revisó su contenido: únicamente inode y tamaño de logs system/ntpd de A/B, sin EVE ni contenidos privados. Se publicó exclusivamente ese archivo sin cambiar la regla general. Los originales y el manifiesto de la detención R1 permanecen intactos.
