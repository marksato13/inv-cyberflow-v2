# Resolución preparatoria — 12-dic-2026

**Estado de trabajo: bloqueado para solicitar las 49 h.** No se ha iniciado tráfico, otra hora integrada ni las 49 h. Observación pasiva, inspección privilegiada EVE e instalación anterior permanecen satisfechas dentro de su alcance. No se reinterpretan históricos.

## Cambios comprobados
El candidato sustituye únicamente la representación temporal por compresión reversible zlib y serialización binaria; no elimina filas, paquetes, conexiones ni denominadores. El cotejo mantiene orden, cifras y lógica científica. Los formatos temporales fallidos se conservan junto a su revisión de código.

La guardia se ejecuta antes de renovar permiso en el controlador real. Presupuesto insuficiente, crecimiento fuera de envolvente y medición ausente detienen la generación; después se confirma su salida antes de solicitar PARAR al archivador. Si el canal no permite confirmar la generación, se retira la renovación de permiso, se conserva activo el archivador y se registra intervención necesaria. Se prueba el supervisor real con un hijo técnico sin sockets: permiso con antigüedad >90 s o ausencia tras 120 s causa manifiesto incompleto y proceso terminado. La gracia y la antigüedad operativas no se amplían.

Pruebas de guardia con v2ctl real, proceso técnico y Archivador.correr/cerrar: conservación del original parcial, huecos, motivo, manifiestos incompletos y recibos. La prueba de respuesta perdida confirma posteriormente el estado. El drenaje usa plazo declarado, no supone que emitir una orden equivalga a completarla. No se anuncia un máximo de drenaje real a partir de estos casos sintéticos.

El lanzamiento definitivo congela el plan y su SHA. El cierre consume el mismo contrato y exige filesystem dedicado, imagen preasignada e identidad de loop correspondiente, presupuesto físico anfitrión, concurrencia 1, 1800 s por cotejo y 4.000.000 KiB de memoria virtual. **1 GiB era disco temporal, nunca RAM.** RLIMIT_FSIZE es por archivo; la cota agregada nueva la impone el filesystem. Los parciales fallidos consumen cuota, no se eliminan automáticamente.

## Atribución SQLite
Ensayo técnico anterior de 131.072 conexiones, sin la antigua cota operativa y con salvaguardas técnicas explícitas:
- copias: pico 652.445.200 B, 131,97 s. Tabla copias 280.817.664 B, índice copias_identidad 161.542.144 B, eventos_espejo 201.838.592 B e índice temporal 14.741.504 B;
- extremo: pico 491.656.720 B, 215,24 s. paquetes 324.644.864 B, conexiones 153.804.800 B, pares 20.434.944 B.
dbstat corresponde al final de la transacción; el pico muestreado incluye journal y temporales visibles por FD, también borrados. No confundir ambas magnitudes.

## Volumen técnico y partición excepcional
El generador real recorre 176.400 s con reloj virtual, semillas y programa reales, respuesta exitosa y latencia cero inyectadas; crear sockets está prohibido. Produce 36.181 conexiones previstas en ese escenario. No es un máximo garantizado de retransmisiones ni una medición del tráfico futuro.

El PCAP técnico completo conserva 4.097.362 paquetes extremo y 8.194.724 paquetes sensor, 2.356.366.317 B de carga técnica. Segmentación 1200 B, un ACK por segmento, apertura/cierre, dos VLAN y payload pseudoaleatorio. Se agregan las acciones por conexión. Orden físico por conexión/perfil, sin mezcla cronológica global. DNS/TLS y fallos reales no están representados como tráfico real completo. La entrada sirve para capacidad de cotejos TCP, no certifica representatividad científica universal.

Partición excepcional r2: una conexión, 50.000 segmentos, 60.000.000 B de carga (12,85 veces la mayor solicitud P3), 100.004/200.008 paquetes. Memoria y disco RC0 y JSON idéntico byte a byte; memoria 9,647 s/RSS309.344 KiB; disco 26,130 s/RSS252.836 KiB, pico lógico36.972.048 B y físico36.974.592 B. No demuestra capacidad para una conexión arbitrariamente ilimitada.

## Fallos conservados
1. El nombre live-tecnico no satisfacía el filtro live-14dígitos de copias. RC0 con cero tramas se rechaza como arnés inválido. El candidato devuelve entrada incompleta cuando no descubre PCAP.
2. La cabecera técnica declaraba nanosegundos con fracciones escritas en microsegundos. Se conservan r1 y sus resultados; la entrada r2 cambia solo la cabecera, conserva todos los registros y cuerpos y verifica los recuentos y hashes. El ensayo propio afectado se canceló SIGTERM y la cola se inhibió RC125. No son aprobaciones ni fallos científicos de datos de investigación.
3. Partición excepcional r1: memoria y disco idénticos pero RC1 por timestamps mal declarados; no se aceptó.
4. Ruta /srv/cf-datos nueva sin permiso: intento conservado, se utiliza el espacio técnico propio.
5. mkfs recuperó huecos tras fallocate inicial: imagen_no_preasignada rechazó el primer backend. La corrección preasigna después de mkfs; no se relaja el control.
6. Aserción del motivo de permiso esperaba otro nombre: el código real usa sin_permiso_captura para ausencia y caducidad. Se corrige la expectativa, conservando el fallo. No se cambian los tiempos ni el requisito de proceso terminado.
7. Registro nuevo de rechazo alteraba el contrato histórico: se conserva el fallo; el registro ampliado se aplica al backend nuevo. Los rechazos históricos siguen registrados por paso().

## Presupuesto por montaje y servicios
Ver presupuesto-v8-incompleto.json, lecturas y cálculo regenerable. Sensor1 /, /var/log, EVE, V1 y cierre son el mismo dispositivo64512. Bastión raíz2049 y datos2051 son distintos. Provisiones históricas de 96.646.813.550 B y reserva25.623.970.612 B conservadas para Sensor1. No se pagan con reserva ni con espacio del bastión.

Con la lectura Sensor110.583.996.416 B, déficit mínimo11.686.787.746 B antes de cuota SQL y drenaje. LVM muestra cero extents libres. La ampliación necesaria es capacidad libre útil en el filesystem, más metadatos; no basta aumentar el disco virtual sin ampliar la cadena partición/PV/LV/filesystem. No se ejecuta esa intervención.

La futura imagen SQL se paga una vez con sus bloques físicos en el anfitrión; no se suma de nuevo su contenido ni el suplemento provisional v6 de134.200.352 B ni la antigua cota1GiB. La provisión heredada de56.087.000.000 B de otros temporales permanece íntegra: no se ha demostrado que sea sustituible por SQLite.

Journal300MB, registrosV1800MB, CSV571.813.550 B y EVE fuente2.197GB/copia2.469GB son provisiones conservadas, **no máximos medidos**. Las tasas de reposo8.035.332,45 B/h EVE y3.470.569,60 B/h CSV no acreditan máximos bajo carga. La configuración leída no fija explícitamente SystemMaxUse; no se inventa una garantía a partir de comentarios de defaults.

Para un plan operativo faltan la envolvente aceptada de servicios y la provisión de escritura durante detección, confirmación de generación y drenaje, incluyendo colas originales/gzip y escrituras en curso. El plazo del monitor no garantiza que un compresor o un servicio se detenga en ese plazo. Un plan sin esa financiación y cuota física no está aprobado. La guardia rechaza medición desconocida, exceder provisiones, descenso inesperado de artefactos o cambio de ancla/inodo. No se rota ni trunca EVE.

## Reproducción
Clon limpio de a41fd33: ocho suites, 68 pruebas, conforme y checkout limpio; los cambios posteriores tienen sus resultados propios. Herramientas portables aceptan --codigo y --salida: reproducir_plan_portable.py, generar_pcap_portable.py y particion_excepcional.py. Las versiones exactas de comandos ejecutados también se conservan. No ejecutar los nombres con intento1 como reproducción válida.

Las entradas del plan se publican comprimidas con hashes de bytes descomprimidos. Los PCAP técnicos se regeneran; sus hashes exactos de gzip pueden variar por cabecera gzip/mtime y ruta, por lo que deben verificarse además los registros y denominadores. Los ensayos no requieren originales privados. La reproducción científica completa de R2, pasiva y captura histórica sí depende de sus PCAP/EVE/logs privados conservados.

## Pendientes concretos
Recoger los dos cotejos completos r2 y sus recursos, cerrar propuesta de cuota con margen medido y encaje, fijar financiación/envolvente/drenaje, validar el candidato final y desplegar con respaldo y hashes. Solo después puede cambiar el dictamen preparatorio. La continuidad, pérdidas, rotaciones, crecimiento y cadencia de las 49 h seguirán pendientes longitudinales de una ejecución expresamente autorizada.
