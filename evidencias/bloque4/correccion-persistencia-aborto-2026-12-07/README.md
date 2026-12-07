# Corrección TX, persistencia y cierre al abortar

Estado: corrección comprobada offline; preparación real bloqueada antes de iniciar tráfico. No se ha iniciado una nueva comprobación acotada, hora ni 49 h. Se conserva sin modificaciones el intento `ACOTADA-ABS-20261207`, no aprobado, y su entrega `1788ffab5fb23b9b144292d6b7f20dcda0f9675e`.

## Contrato TX y persistencia

`sondar_ntp_kernel.recoger_tx` conserva `origen=None` como JSON null, sin inventar dirección. La dirección de un mensaje de cola no es la dirección RX del servidor. La asociación requiere una única entrada cuya carga termina en la petición completa enviada, marca kernel presente, ausencia de truncamiento y cola agotada dentro del drenaje acotado. Varias entradas coincidentes, cola no agotada, marca ausente o petición ajena no se convierten en conformidad. Todas las entradas leídas se conservan, incluidas las antiguas y no asociadas; también se conservan datos auxiliares de control disponibles.

La respuesta RX sigue exigiendo origen y destino correctos, protocolo, originate, marcas y demás requisitos de `diagnostico_ntp.validar`. TX con origen ausente puede asociarse por el contrato anterior; ello no aprueba por sí solo la consulta ni acredita procedencia física del timestamp.

La sonda guarda los bytes RX antes de interpretar sus marcas. Una excepción inesperada se envuelve con su evidencia parcial y tipo original. Si fallan adquisición y recogida TX, se conservan ambos errores y el primero no queda oculto por el segundo. El diario absoluto guarda cada fila con flush/fsync; tras fallo conserva los ocho slots previstos y marca los no adquiridos, sin reducir denominador. Una consulta ya escrita no se reabre ni borra por un error posterior. No se promete recuperación de memoria tras SIGKILL, corte de alimentación o fallo del almacenamiento; esas pérdidas siguen invalidando el resultado.

## PCAP vacío: evidencia y alcance

Los originales del intento anterior tienen 24 bytes, solo cabecera. Sensor registra 0 capturados, 4 recibidos por filtro y 0 descartados; DC1 0, 2 y 0. Una ancla DNS completada consta en Clientes. Eso demuestra falta de paquetes persistidos; no demuestra que el filtro o interfaz fueran correctos para ambos sentidos, ni que se perdieran paquetes por descartes del kernel.

La implementación anterior terminaba SSH antes de coordinar la parada remota; podía matar el trabajador antes de escribir su manifiesto. Además, `-U` regula el volcado de paquetes ya entregados, mientras `--immediate-mode` solicita entrega inmediata a tcpdump. El buffering previo a la entrega es una explicación compatible con el intervalo corto entre la primera ancla y el aborto, pero los registros no permiten demostrarlo como causa única. Se corrigen ambos riesgos sin alterar los originales. Fuente: https://www.man7.org/linux/man-pages/man8/tcpdump.8.html

El trabajador ahora captura con entrega inmediata, atiende aborto, solicita terminación, espera al capturador y escribe manifiesto parcial en finally, incluso si se aborta antes de abrir captura. El supervisor conserva el canal de salida hasta finalizar esa coordinación. El manifiesto contiene estado parcial, terminación, error, contadores, tamaño, SHA-256 y estructura PCAP, número de paquetes y primeras/últimas marcas disponibles. Un fallo de parada o manifiesto ausente impide declarar la parada verificada. Los límites globales de 240 s, tanda 168 s y cierre 210 s no cambian; las esperas de parada consumen ese presupuesto, no lo extienden.

El cierre comprueba manifiesto completo, finalización, no parcialidad, PCAP íntegro con paquetes y su hash. El trabajador exige además concordancia con el contador de capturados y cero descartes. Un PCAP solo con cabecera no aprueba. Esta puerta de integridad no sustituye el emparejamiento DNS, cobertura ni C10; un paquete de prueba no demuestra C10 ni conformidad temporal. No se modificaron los criterios C10.

## Pruebas y reproducción

Comando pertinente desde la raíz: `python -m pytest tests/test_persistencia_aborto.py tests/test_acotada_absoluta.py tests/test_auxiliar_acotada.py tests/test_sonda_cola_tx.py -q`. Resultado final local: 38 aprobadas, 43 subpruebas. La suite completa anterior a los últimos ajustes de preparación/aborto previo: 531 aprobadas, 12 omitidas y 118 subpruebas en 318.96 s. Se conservan sus resúmenes y la primera pasada con tres fallos de fixtures que no incluían los nuevos campos del manifiesto; las fixtures se actualizaron con inspección del PCAP, sin relajar la puerta.

Las cuatro suites pertinentes finales también pasan mediante unittest en Sensor (Python 3.12.3), DC1 y bastión (Python 3.13.5), usando dobles sin tráfico real. Se cubren origen TX None válido/ambiguo/sin marca/ajeno, timeout, respuesta tardía, RATE, excepción tras RX, preservación de consulta anterior, aborto tras primer paquete en el trabajador operativo, PCAP vacío, manifiesto incompleto, puerta de fallo y bloqueo de preparación sin permiso.

`python evidencias/bloque4/correccion-persistencia-aborto-2026-12-07/reproducir.py` ejecuta las pruebas de los módulos operativos con unittest y comprueba el manifiesto. Solo requiere Python 3.10+ y biblioteca estándar. Los datos de pruebas son explícitamente sintéticos y jamás sustituyen las muestras reales perdidas ni cotas físicas externas. La reproducción del fallo histórico permanece disponible en su commit original; su comprobación de hashes impide ejecutarla contra otro candidato como si fuera el mismo.

## Preparación real separada

El ejecutable `operacion/preparacion_captura_real.py` fija y registra T0 tras comprobar permisos e interfaces. Calendario: captura T0..T0+30 s, tres consultas DNS de Clientes a DC1 en +10,+12,+14, IDs 48000..48002, cierre total antes de +40. No envía NTP ni perfiles. La carpeta, IDs y etiquetas identifican preparación excluida de C10; no existe intervalo evaluado de la nueva comprobación acotada todavía.

Aceptación fijada: ambas referencias conservan las tres peticiones/respuestas identificadas; PCAP Ethernet íntegro con paquetes, contadores concordantes, cero descartes y procesos terminados. No hay desplazamiento de slots, repetición ni continuación automática. Sensor ens37 y DC1 ens224 usan el filtro fijo `udp port 53 and host 10.10.20.20 and host 10.10.10.20`; se compila antes de comenzar. Verificar por tráfico es necesario: la inspección estática del filtro no prueba captura efectiva.

Sensor necesita el auxiliar independiente `cf-preparacion-captura`, limitado a 30 s, con estado `/var/lib/cyberflow-preparacion-captura-20261207`; no borra ni rearma `/var/lib/cyberflow-acotada-captura`. SHA-256 del auxiliar preparado: `97d2702d0d28296cf0227f6938dc52c376297e0a582af69cfa08181567200d71`. Se preparó en `/home/m4rk/cyberflow-v2/revisiones/PREP-CAPTURA-20261207/cf_preparacion_captura.py`.

La comprobación previa por SSH encontró el auxiliar y su regla sudo ausentes; `sudo -n true` exige contraseña. La preparación se detuvo antes de crear su plan y antes de abrir capturas. No hubo intento de medición ni reintento; se conservaron los errores de preparación. El usuario comunicó instalación, pero el estado observado no la confirmó. No se presenta ese aviso como evidencia de instalación. No se pudo usar una consola root de escritorio: no había una disponible y la habilidad prohíbe automatizar terminales.

Estado para una única futura comprobación acotada: **no listo**. Faltan instalación administrativa del auxiliar separado, preparación real aprobada y revisión de sus resultados; además, despliegue coordinado del nuevo candidato y un permiso nuevo de captura acotada que preserve el candado consumido. Esta publicación no ejecuta ni autoriza por sí misma esa nueva comprobación. Los auxiliares históricos y el despliegue activo del laboratorio permanecen intactos; solo se enviaron archivos de preparación a carpetas nuevas y pruebas offline a temporales.

## Evidencias y límites

`regresiones-linux.json`, `suite-completa.json`, `regresiones-finales.json`, `primera-pasada.json` documentan validación; `preparacion-no-iniciada.json` documenta el bloqueo previo. `SHA256SUMS` cubre la entrega seleccionada y `codigo-sha256.json` el candidato corregido. No se publican paquetes privados nuevos porque no se capturaron. Ninguna conclusión sobre captura efectiva en ambas referencias se declara verificada. Originales privados y dictámenes anteriores conservados.

Candidato fijado: `3e13e3f6b27e0a4dc395103d108bfddd34d780e2`. La limitación de 40 s de la preparación también se evalúa en su resultado final.

Reproducción de entrega desde clon limpio `8054beb`: cuatro suites rc=0, sin cambios en checkout. Resultado en `reproduccion-clon.json`. Los resúmenes pytest conservan campos commit vacío/arbol_con_cambios=false emitidos por su registrador; no acreditan por sí solos un checkout limpio. Esa verificación corresponde al clon citado.
