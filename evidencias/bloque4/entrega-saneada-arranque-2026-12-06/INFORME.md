# Entrega saneada: hora incompleta y dictamen no aprobado

Ejecucion **V2-ARRANQUE-D60-20261206T031336Z**; control **OBS-V2-HORA-20261206T030755Z**. Codigo del supervisor: **1dab27e**. Esta entrega se identifica por el commit que contiene este directorio y su manifiesto SHA256.json. No se repitio la hora ni se iniciaron 49 h. El despliegue conciliado, ensayo de 600 s y aborto inicial permanecen historicos intactos.

## Por que veto observacion_intervalos_v2

La lectura de 102315 ns es el bracket **inicial de la consulta NTP i=6 de Sensor1**, no una fila lenta del vigilante continuo. La sonda conserva dos triples RAW/REALTIME/RAW por consulta. Su comparacion interna da RAW [387295,489753] ns, REALTIME 489575 ns, residual **[-178,102280] ns**. Es un intervalo que incluye valores permitidos y valores superiores a 50000 ns: **insuficiente**, no exceso demostrado. `sondar_ntp_kernel.comparar_adquisiciones` conserva el umbral de 50 us y clasifica insuficiente tanto el bracket ancho como el residual que cruza la cota. No existe prueba de salto fisico.

La sonda agrega `error=comparacion_relojes:insuficiente`. `auditar_ntp_kernel.continuidad` cuenta **7/8** validas y no acredita continuidad local; `continuidad_estructurada` registra muestra_insuficiente y corta la adyacencia al encontrar error. `regla_temporal_prospectiva.evaluar_tanda`, aun en observacion_intervalos_v2, exige ocho muestras integras y comparacion local acreditada. Devuelve indeterminado; el supervisor convierte la tanda no conforme en aborto. La puerta historica 0,25 ms tambien figura no_pasa, pero **no fue la condicion operativa seleccionada**.

Esto difiere de `observacion_intervalos.Maquina`: en el vigilante continuo una lectura lenta interior puede quedar pendiente hasta resolver su vecina; no se rechaza por el bracket aislado. Aqui no hubo dependencia pendiente de ese vigilante: los extractos anterior/posterior son compatibles y sus ultimos resumenes registran cero lecturas lentas. La consulta i=7 existe y es valida, igual que i=5; **no rescata** la consulta i=6 porque la sonda y la puerta de ocho muestras no implementan esa recuperacion. No se modifica esa politica en esta entrega.

Se incluyen las ocho consultas de cada equipo, sus triples y comparaciones internas; las vecinas i=5/i=7 no faltan. No existe una comparacion adyacente 5->6->7 registrada por la sonda para la muestra rechazada: no se fabrica. El extracto del vigilante continuo conserva las aristas ya registradas alrededor del evento y las tres ultimas filas. No contiene todas las 3736/3737 filas ni cierre temporal de hora: fueron cancelados. Por ello no acredita continuidad de una hora completa.

## Plan y tiempos

Ver configuracion.json: plan de 3600 s, preflight, programa con semillas, intervalos planificados/reales, comandos del supervisor y hashes por equipo. El marcador global VERSION=078d3bf es historico y no identifica todos los modulos: prevalece el manifiesto de 72 entradas conciliadas y la sustitucion unica del supervisor (SHA256 815b7f97df2722a3528e38e0d9ebaba7288204bd72bcaeb1dbf63b683e29b948). Los hashes de fuentes planificados son declarados; las comprobaciones remotas/despliegue son evidencia de contraste, no de identidad completa del sistema operativo.

Generacion prevista 03:21–04:21 UTC del 6-dic (22:21–23:21 Lima del 5-dic). El arranque del supervisor generador fue 03:21:03.577795; primer perfil 03:21:03.706343; manifiesto fin 04:10:36.084166. Duraciones distintas segun ancla: **2972,506371 s** desde arranque del supervisor; **2972,377823 s** desde primer perfil. No se confunden con 3600 s completos.

## Secuencia de parada (UTC, 6-dic)

- 04:10:24.017701039: adquisicion inicial de la consulta i=6.
- 04:10:34.157030: supervisor registra tanda_no_conforme:1796530200.
- 04:10:34.650514: retorno del comando del controlador `control_temporal_c10 cancelar` (timestamp de fin del comando; no es su instante de envio).
- 04:10:35.094067: supervisor de Clientes registra interrupcion, motivo secuencia_detenida.
- 04:10:35.993818–35.994165: seis perfiles terminan con codigo 3.
- 04:10:36.084166: manifiesto final incompleto; 36.110188: evento fin del supervisor generador.
- 04:10:37.100381: retorna orden del controlador `v2ctl parar`; 37.436806 retorna SIGINT del archivador delimitado al ID.
- 04:10:41.714588: Vigia detecta observacion_insuficiente / vigilante_sin_progreso despues de la cancelacion; 41.714777 registra invalidacion, ventana 04:10:30.496935–41.712802.
- 04:10:42.148978: Vigia registra su parada posterior. **No fue la primera orden que detuvo el generador**: la dio el controlador de la secuencia al observar el aborto del supervisor.

parada.json conserva los comandos, rc, stdout y tiempos disponibles. Los relojes pertenecen a componentes distintos; no se presenta su orden como prueba de sincronizacion fisica perfecta. No hay timestamps de envio para todos los comandos, solo retorno y eventos efectivos.

## Cierre, conteos y C10

Global no_aprobada / fallido; C1 y C8 falsos, generador/archivador incompletos, Vigia paro y supervision con invalidaciones. Los pasos de conciliacion, cobertura, fronteras, extraccion, verificacion y metadatos registran rc0. Son resultados de cierre, no un rescate del ensayo. resultado.json conserva criterios, pendientes, manifiestos y pasos; resultado-reproduccion.json desglosa los **1338 registros** por perfil y por tramos T1–T5. T5 es parcial; no se extrapola lo no ejecutado. Una fila no equivale por si sola a exito de aplicacion.

C10 corto calculable: 1338 desfases de cobertura, mediana absoluta **2,590 ms**; 419 transacciones DNS comprobadas, 838 pares, mediana absoluta **0,200 ms**, firmada **-0,132 ms**. Se comprueban minimo 30 pares de transacciones y cobertura de los cuartos inicial/final del intervalo de captura, NTP inicial/final y cota de 5 ms. C10 corto figura true; siguen pendientes deriva por bloque y 49 h. Son **desfases aparentes**, con recorridos y marcas distintos: no atribuyen causa, no certifican precision fisica ni revierten el dictamen global.

## Saneamiento y limites de independencia

Lista explicita de campos; IP reemplazadas por alias, usuarios por USUARIO. Se excluyen paquetes NTP hex, nombres DNS, URLs, direcciones/puertos de transacciones, contenido de aplicacion y detalles por conexion. Los comandos conservan estructura y opciones con destinos/rutas saneados: son documentacion, no instrucciones ejecutables contra el laboratorio. Originales privados no se alteraron.

No se publican PCAP/EVE, transacciones completas, registros de servidor, inventarios de IP ni topologia. Motivo: privacidad y minimizacion. Por eso **no se puede verificar independientemente desde este paquete** que cada pareja DNS provenga del mismo paquete, ni rehacer extraccion/cobertura/conciliacion, ni validar las afirmaciones completas de ausencia de perdida. Se cotejan sus resumenes y hashes; no se presentan como recalculados. El extracto numerico minimo permite revisar medianas, conteos y decisiones sin esos datos sensibles. Su procedencia esta respaldada por hashes, que no sustituyen acceso a los originales.

La decision temporal se recalcula desde triples; el dictamen global se recalcula desde manifiestos, invalidacion y valores de criterios publicados, **no se vuelve a ejecutar toda la cadena desde paquetes**. Los criterios ajenos a C10 y los estados de calidad son cotejados. La publicacion es una reproduccion de decisiones y metricas seleccionadas, no una reproduccion integral de todos los analisis privados. No se afirma completitud fuera de ese alcance.

Los hashes de originales y programa corresponden a bytes privados previos al saneamiento; SHA256.json corresponde a los bytes publicables. El alias de IP no cambia comparaciones numericas; se eliminan cargas NTP hex, por lo que no se recalcula la decodificacion del protocolo desde paquetes. La ausencia de esa comprobacion se declara, no se sustituye por una carga fabricada.
