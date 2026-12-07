# Comprobación ACOTADA-ABS-20261207: no aprobada

Candidato ejecutado: `61206da740ccd82482c173ce1c38ae5ecea266c0`. Regla prospectiva `diagnostico_adquisicion_v3`. Una sola comprobación, sin perfiles, sin continuación a otra hora y sin 49 h. Los históricos y sus dictámenes no se modifican.

## Plan y resultado

La aceptación se registró antes del comienzo en `aceptacion-previa.json`. T0: 2026-12-07 15:11:47 UTC (10:11:47 Lima). Máximo absoluto: T0+240 s. Captura prevista: +8..+200; NTP: +48,+64,+80,+96,+112,+128,+144,+160; 32 anclas DNS: +48..+172 cada 4 s; plazo de tanda +168; cierre +210. No se ampliaron plazos.

Inicio registrado: 1796656307.0001583. Detección/invalidación del supervisor: 1796656355.0549114. Fin de parada coordinada: 1796656355.6375673. Duración monotónica: 48.637411711970344 s; pared: 48.63741064071655 s. El fin registrado queda 0.5826559 s después de la detección. No hay marca individual de parada efectiva por cada proceso; el fin representa la terminación de la comprobación coordinada.

El supervisor detectó `proceso_fallido:ntp_dc1:1` y ordenó parar. El traceback identifica `recoger_tx`, `origen=list(origen)`: el origen devuelto era `None`, provocando `TypeError`. No fue un veto demostrado por RATE, 50 µs ni C10. La excepción escapó a los manejadores de la sonda antes de persistir su primera fila. No se pueden recuperar artificialmente brackets, respuesta, marca TX ni estado de protocolo de esa consulta. La reproducción utiliza un doble mínimo que reproduce ese valor; no representa el paquete original perdido.

El vigía registra estado observando y permiso exclusivo de comprobación sin perfiles; no consta que ordenase la parada. La puerta operativa rechaza el `fallo.json` del supervisor. No se llegó a la auditoría NTP ni al cierre C10 normal.

## Captura y C10

Clientes registró una ancla DNS completada de las 32 previstas: despacho 1796656355.000206; inicio 15:12:35.000277 UTC; fin 15:12:35.003464 UTC. No es un perfil de tráfico. Ambos diarios NTP quedaron vacíos: cero consultas persistidas, no prueba de cero envíos.

Ambos PCAP parciales tienen 24 bytes, solo cabecera y cero paquetes. tcpdump informa cero capturados y cero descartados por kernel; recibidos por filtro: Sensor 4, DC1 2. Esos contadores no permiten recuperar paquetes ni demostrar su emparejamiento. No se establece aquí por qué no se guardaron antes de detener. Los manifiestos de captura no llegaron a escribirse; los extremos efectivos de captura no pueden afirmarse a partir del calendario previsto.

C10 no calculable: no existen pares capturados, no se alcanzan 30 pares ni la cobertura requerida del primer/último cuarto. No hay medianas nuevas que publicar; no se usan cero, offsets sustraídos ni valores sintéticos. Criterios históricos intactos: ambas medianas ≤5 ms y demás requisitos del módulo operativo. El intervalo útil completo y la cobertura DNS prospectiva quedaron incumplidos. Atribución física indeterminada.

## Preparación y versiones

`plan.json`, `previa-hashes.json`, `actualizacion-candidato.json` y `abi-por-equipo.json` relacionan configuración, hashes, versiones y equipos. Se utilizó un directorio de revisión aislado; no se sustituyó el código histórico. Los cambios del candidato tuvieron respaldo `respaldo-codigo-61206da740cc`. El binario nativo común tiene SHA-256 `c973bec4bcaaec56a7124c90df714f6253d7d0350835e75d255dbfe49b60259f`.

Fuentes temporales reservadas: Sensor 10.10.60.46/32 por ens34 hacia VIP60; DC1 10.10.10.46/32 por ens224 hacia VIP10. DAD previo sin respuestas, rutas verificadas, sin modificar las protecciones NTP. La observación del origen en el servidor fue ICMP: no constituye evidencia independiente del origen de un datagrama NTP. La falta de respuestas ARP no descarta equipos apagados. Clientes seleccionó VIP20 mediante drop-in de timesyncd con respaldo; se mantuvieron los daemons activos (reinicio previo de timesyncd al aplicar configuración).

Respaldos administrativos: `/var/lib/cyberflow-respaldos/ACOTADA-ABS-20261207-{sensor,dc1,clientes}`. Reversión disponible mediante `operacion/preparar_fuentes_acotada.py --rol ROL --accion revertir --respaldo RUTA` (revisar la opción efectiva del script antes de uso). No se ejecutó reversión posterior ni se borraron reservas/evidencias. Helper Sensor limitado `/usr/local/sbin/cf-captura-acotada`, SHA-256 `f85700f41bf4b5fa36a738594923e66c94529c43dec0fa2fcafe908cf699e4cd`; conserva candado de intento único. Su permiso sudo específico permanece instalado; no se concedió sudo general al agente.

Dependencias: Sensor instaló iputils-arping 3:20240117-1build1; el intento APT anterior falló por repositorio local inaccesible y se preserva. DC1 instaló iputils-arping 3:20240905-3, libpcap0.8t64 1.10.5-2 y tcpdump 4.99.5-2. La compilación nativa inicial faltó por gcc ausente en otros equipos; se distribuyó el binario construido en Sensor y se comprobó ABI.

Pruebas anteriores al intento: suite 518 aprobadas, 12 omitidas y 87 subpruebas antes de los últimos ajustes; conjunto final pertinente 19 aprobadas y 39 subpruebas. Pruebas finales Linux en bastión/DC1 Python 3.13.5 y Sensor Python 3.12.3, registros incluidos. Estas pruebas no cubrieron el origen `None` de la cola real; no probaron que el intento real fuera a aprobar. No se ha corregido ni desplegado otra versión después de este fallo.

## Parada y pendientes

Parada coordinada aprobada y verificación posterior: V2 sin procesos, V1 activo con anillo funcionando, Clientes encendida sin generadores; búsqueda específica sin trabajadores acotados en Sensor/DC1/Clientes. `parada-verificada.json` es evidencia cotejada, no una parada reproducida offline. No hubo reintento.

Pendientes antes de cualquier nueva autorización real: tratar origen TX ausente sin perder evidencia; probarlo en módulos operativos, asegurar persistencia aun ante excepción inesperada y cierre de manifiestos tras aborto; investigar la captura sin paquetes. No se declara aprobado el procedimiento ni se autoriza otra hora mediante esta entrega.

## Reproducción y privacidad

Desde un clon limpio del commit de esta entrega, ejecutar `python evidencias/bloque4/comprobacion-acotada-2026-12-07/reproducir.py` (Python 3.10+, biblioteca estándar). No necesita acceso al laboratorio. Verifica hashes, reproduce el TypeError en el módulo candidato, el veto por proceso en el supervisor y la puerta de fallo; recalcula duración de pared y cuenta paquetes/anclas. Resultado esperado: `no_aprobada`, `proceso_fallido:ntp_dc1:1`, cero paquetes, una ancla y C10 no calculable. La duración monotónica, estado de máquinas, instalación, observaciones de red y hora de detección son cotejados, no recalculados desde instrumentación independiente.

Originales privados conservados. Se seleccionaron archivos individualmente; no se hizo envío recursivo. Directorios personales sustituidos por `/home/ROL`. Se excluyen cargas DNS hexadecimales porque incluyen información de la zona privada; se conservan sus hashes. La semántica de la respuesta DNS depende del original privado. No se publica configuración completa de NAT/servidores, respaldos administrativos ni credenciales. Los resúmenes de preflight son cotejables, pero su verificación de rutas, reservas, origen y configuración requiere originales/acceso privado. Ambos PCAP vacíos se publican íntegros: no contienen paquetes que sanear. Las consultas NTP perdidas no existen en los diarios y no son publicables ni reproducibles como adquisición real.

El manifiesto `SHA256SUMS` cubre la entrega seleccionada; `procedencia.json` identifica hashes anteriores al saneamiento. La publicación reproduce el fallo de software y el dictamen, no una medición temporal o C10 inexistentes.

La resta de extremos da 48.6374089717865 s; difiere 1.6689300537109375 microsegundos de duracion_wall_s porque el código lee el reloj de nuevo para ese campo. Se conservan ambos valores sin igualarlos artificialmente.

## Comandos y verificación limpia

La preparación creó el plan mediante `crear_plan_acotada.crear(base,t0)`, guardó la aceptación, distribuyó el mismo plan y ejecutó `python3 operacion/preflight_acotada.py BASE`. Tras rc=0 y antes de T0, invocó `comprobacion_acotada.ejecutar(base)` una vez. El supervisor usa `python3 SCRIPT --rol ROL --plan PLAN` por cada entrada de `plan.json`; los comandos exactos de captura, adquisición y parada están en `operacion/trabajador_acotada.py` del candidato. No hubo argumentos implícitos que habilitaran perfiles u otra hora.

Reproducción comprobada desde checkout limpio `c2f463e` con rc=0 y `git status --porcelain` vacío; salida en `reproduccion-clon.json`. Windows necesitó constantes Linux únicamente para invocar el doble de cola, sin socket real. Las primeras verificaciones locales detectaron esa falta de constante y una comparación demasiado estricta entre dos lecturas distintas del reloj final; se corrigió solamente el script de reproducción para mostrar ambas lecturas. No son nuevos intentos del laboratorio.
