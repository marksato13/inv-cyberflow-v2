# Resolución preparatoria — 12-dic-2026

## Resultado vigente — 12-dic-2026

**BLOQUEADO para solicitar autorización de las 49 h.** Se resolvieron la representación SQLite, su medición sobre el escenario técnico del programa, la vigilancia y el despliegue preparatorio. Falta financiar el montaje de Sensor1 y cerrar una provisión operativa de servicios/parada/drenaje; no se trata de continuidad longitudinal que pueda posponerse sin más.

| Cotejo completo r2 | RC | Tiempo s | SQLite final exacto B | Journal máximo B | Pico lógico muestreado B | RSS máximo KiB |
|---|---:|---:|---:|---:|---:|---:|
| Copias | 0 | 1208,909 | 2701557760 | 22032 | 2695386640 | 493268 |
| Extremo | 0 | 1150,770 | 1866788864 | 17936 | 1859552784 | 318556 |

Muestras cada0,2s incluyen ficheros y FD SQLite/etilqs, incluso borrados, con inode deduplicado, bytes lógicos y bloques físicos. El final exacto dbstat es mayor que el máximo muestreado: se dimensiona con el mayor, nunca con la foto menor. RSS/espacio virtual son del proceso, no del caché global del host. Los dos cotejos son secuenciales; no sumar sus picos como si fueran simultáneos. [Recursos completos](resultados/volumen49h-r2/resultados.json.gz), [resumen](resultados/volumen49h-r2/resumen-recursos.json).

Entradas:36181conexiones modeladas,4097362paquetes extremo,8194724tramas sensor y2356366317B de carga técnica; todas se recorren para capacidad. Copias registra8194724tramas/4097362eventos completos. Extremo conserva la guarda histórica2s:36178conexiones/4097286eventos en contraste,76eventos y3conexiones fuera del periodo común conservados en la salida; discrepancias0. No se cambió ninguna guarda o denominador para aprobar. [Brutos y contraste](denominadores-brutos-y-contraste.json).

**Cuota propuesta:4GiB de disco agregado**, memoria virtual4000000KiB intacta, un cotejo cada vez,1800s por cotejo. La base de dimensionado es2701579792B (finalSQLite+journal);25% de provisión prospectiva explícita exige3376974740B. La imagen4GiB medida deja4125827072B útiles:748852332B más después de esa provisión. Su coste físico anfitrión es4294971392B y se paga una vez; la cota por fichero es independiente y no equivale a la agregada.25% es una hipótesis de holgura para distribución/páginas y crecimiento entre tomas, no un máximo medido ni una licencia para entradas ilimitadas. [Cálculo y límites](cuota-propuesta-medida.json), [filesystem medido](resultados/filesystem-propuesto-4GiB.json). La imagen instrumental se financió en el volumen de datos del bastión y quedó desmontada; **no está financiada ni montada operativamente en Sensor1**.

El escenario técnico TCP no certifica automáticamente los22,837GBgz del pico sostenidoV5 ni fondo,DNS,TLS y retransmisiones no representados. La cuota exige mantener el límite de entrada declarado y conservar un resultado insuficiente si se excede. No reduce datos de investigación.

**Presupuesto:** Sensor1 libre111692042240B, provisiones heredadas96646813550B,reserva histórica25623970612B, imagen propuesta4294971392B: déficit mínimo14873713314B útiles ANTES de drenaje. [Foto fechada](montajes-finales.json), [cálculo](presupuesto-v8-con-cuota-propuesta.json). El grupo LVM no tiene extents libres y el disco200GiB está casi completamente asignado. La intervención mínima es aportar esa capacidad útil adicional al filesystem, más el drenaje que aún debe financiarse; el tamaño nominal del disco debe cubrir además los metadatos. No se presenta esa cota inferior como ampliación final suficiente ni se modifica disco/LVM por este encargo.

V5 mantiene provisiones journal300MB, registrosV1800MB, CSV571813550B, EVE fuente2197MB y copia2469MB: son hipótesis, no máximos medidos. La cota56087000000B proviene de49*bruto_h si se descomprimieran TODOS los PCAP, según calcular_presupuesto_49h.py del08-dic; no es medición de SQLite ni puede renombrarse como tal. Se conserva esa contingencia PCAP y se distingue de DB/index/journal; una sustitución o no simultaneidad debe demostrarse antes de descontarla. No se añade además el suplemento provisionalV6 ni la antigua cota1GiB. Las reservas históricas de ambos montajes del bastión también se conservan; tienen margen positivo.

**Vigilancia y despliegue:** candidato b86e206 instalado en bastión,Sensor1,Clientes yDC1,12archivos por equipo, respaldo de todos antes del primero, hashes/sintaxis/CLI conformes, VERSION43c2745 y candados conservados. Sobre código instalado:12pruebas de guardia/retirada de permiso y10pasos del bloque literal con2cuotasFS conformes. [Despliegue](despliegue-candidato.json), [pruebas instaladas](guardia-instalada-pruebas.txt). El marcador declara capacidad49h pendiente; una definitiva exige contrato congelado y cuota física financiada. No se ha abierto esa puerta.

[Órdenes de reproducción desde clon limpio](REPRODUCCION.md).

**Reproducción:** clon limpio b86e206,8suites/71pruebas y108hashes conformes, plan virtual idéntico. Entradas regeneradas con orden explícito y SHA256 de TODOS sus bytes descomprimidos idénticos. [Prueba](resultados/reproduccion-entradas-byte-a-byte.json). La primera regeneración con orden de glob distinto y todos los fallos anteriores se conservan; el arnés portable fija orden explícito y documenta el original. La partición60MB conserva equivalencia exacta entre memoria/disco. Drenaje técnico:106680072B/84000paquetes,9,331s,pico244875264B,RSS28980KiB,originales/hashgzip conservados; RC1/manifiesto incompleto/huecos esperados no se convierten en aprobados. Esa medición NO acredita máximo de drenaje con escritores vivos.

**Pendientes preparatorios concretos:** financiar Sensor1; completar la envolvente prospectiva de servicios y el espacio durante detección, confirmación y drenaje (el plazo1800s del monitor no es un máximo demostrado de un compresor); aceptar solo el volumen explícitamente respaldado por los ensayos o ampliar su evidencia offline; montar/preasignar una cuota operativa acorde al plan financiado y verificarlo antes de solicitar autorización. No hace falta generar tráfico experimental para resolver estos pendientes.

**Longitudinales:** continuidad, pérdidas, tasas sostenidas, rotaciones reales, comportamiento de servicios, cadencia y cierre de las49h solo podrán acreditarse en esa captura expresamente autorizada. Pasiva,EVE e instalación histórica permanecen satisfechas en su alcance; no se repitieron. No se inició otra hora integrada ni49h. Los resultados científicos completos siguen dependiendo de originales privados conservados; los ensayos técnicos son regenerables sin ellos.

Los apartados siguientes conservan el historial de elaboración; el estado vigente es este corte.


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

## Ensayo técnico adicional de drenaje

Cola cerrada de106.680.072 B/84.000 paquetes: 9.331 s, pico físico244875264 B, RSS28980 KiB. Originales conservados y hashes descomprimidos coincidentes. RC1 y manifiesto incompleto por parada y huecos esperados en la entrada; no se cambia a aprobado. No hay escritores vivos ni se mantiene el margen operativo120s en esta fixture: no es un máximo de drenaje de producción. [Muestras](resultados/drenaje-tecnico/resultados.json.gz).

## Llamada operativa nueva comprobada offline

Se ejecutó el bloque analítico literal de cerrar_v2.sh, con expansión real del heredoc y SSH reemplazado exclusivamente por bash local sobre fixture técnica. Diez pasos RC0 y dos cotejos con cuota_agregada_fs=true. El contrato congelado pasó SHA, imagen física preasignada, identidad del loop, reserva y concurrencia. La cuota de64MiB es solo un instrumento del ensayo pequeño, no una propuesta para49h. Fixture y resultados conservados; filesystem desmontado y sin loop restante. [Prueba](resultados/llamada-cierre-fs/resultado-bloque.json).

## Cotejo copias completo r2 recogido

RC0, 1.208,90853 s, pico lógico2.695.386.640 B y RSS493.268 KiB. Entrada completa, 8.194.724 tramas leídas/en ventana/en población, 4.097.362 eventos completos. No se reducen denominadores. dbstat: copias1.235.611.648 B, índice686.084.096 B, eventos701.149.184 B, índice temporal78.675.968 B. El cotejo extremo sigue pendiente; no se propone aún una cuota común definitiva. [Resultado](resultados/volumen49h-r2/binario-copias/salida.json).

## Candidato preparatorio instalado

Despliegue de12archivos en bastión, Sensor1, Clientes y DC1: respaldo de todos antes del primero, SHA/sintaxis/CLI conformes, VERSION43c2745 conservada y candados sin reemplazar. Respaldo por equipo /var/lib/cyberflow-respaldos/preparacion-b86e206-20261212. [Recibos](despliegue-candidato.json), [plan](plan-despliegue-candidato.json). El marcador declara capacidad49h pendiente y no autoriza ejecución. La captura definitiva exige contrato congelado, cuota montada/preasignada e identidad/reserva financiadas; no se ha asignado una cuota operativa.

Sobre módulos instalados de Sensor1:12pruebas de guardia conformes y10pasosRC0 del bloque literal con2cotejosFS conformes. Primera comprobación instalada falló al bajar el arnés a uziel porque /home/m4rk es protegido; se conserva. La segunda usa el sudo propio ya autorizado, no cambia permisos; fixture aislada desmontada. No se repiten pasiva ni inspecciónEVE. Publicar/instalar código no cierra capacidad o financiación.
