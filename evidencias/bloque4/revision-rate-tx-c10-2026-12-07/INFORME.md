# Revision RATE, TX, C10 e intervalos

Se conserva **V2-ADQV3-D60-20261207T040636Z = no_aprobada** y su [entrega](../hora-adquisicion-v3-2026-12-06/INFORME.md). Candidato corregido: `7abe6c9691c05d2d94f76ae2e2704d1cb963e504`. **Sin despliegue, sin nueva captura real, sin otra hora ni 49 h.** Las consultas de esta revision fueron de lectura de configuracion/logs y analisis de originales, no sondas NTP de carga.

## 1. Emisor RATE y concurrencia

La respuesta observada sale de VIP10:123 hacia DC1. El vigilante de identidad al cierre muestra pfSense-A MASTER de VIP10/VIP60, con ambos sockets ligados al mismo ntpd PID 79147; B era BACKUP. La version vigente es ntpd 4.2.8p18. La configuracion efectiva conserva `restrict default kod limited nomodify nopeer notrap`, equivalente IPv6 y `restrict source kod limited nomodify notrap`. No hay directiva discard en el archivo: se aplican los valores por defecto documentados, promedio minimo 8 s y guarda 2 s; `mintc=3` aparece en la consulta de estado. [Configuracion y seleccion de identidad](ntp-configuracion-seleccion.json).

La captura del intento muestra una colision concreta, no solo una hipotesis de tasa media:

| Marca Sensor1, epoch | Evento |
|---|---|
| 1796617576.016577 | DC1:59423 envia consulta diagnostica i4 a VIP10 |
| 1796617576.448289 | DC1:38084 envia otra consulta a VIP10, 0.431712 s despues |
| 1796617576.448852 | VIP10 responde RATE al puerto 38084 |
| 1796617580.017719 | La sonda envia i5; no hay respuesta en la seleccion capturada |
| 1796617584.818190 | La sonda envia i6 |
| 1796617584.818365 | VIP10 responde RATE a la sonda |
| 1796617588.819395 | La sonda envia i7; no hay respuesta en la seleccion capturada |

[362 paquetes NTP seleccionados](ntp-concurrencia.json), manteniendo solo los pares de equipos/VIP relevantes. Chrony en DC1 esta configurado contra VIP10 y comparte su IP origen con la sonda; usa puertos efimeros. El paquete del puerto 38084, poll=8 y transmit aleatorizado, es compatible con ese daemon. No existe registro retrospectivo socket-PID de ese datagrama: su atribucion exacta a chrony es inferencia corroborada por configuracion, no una identidad de proceso demostrada desde PCAP. El emisor logico de RATE es la VIP atendida por A, no DC1 ni la fuente NTP upstream. Las respuestas normales muestran refid de upstream; RATE es una respuesta del servidor local.

Sensor1 ejecuta timesyncd contra VIP60 desde la misma IP que su sonda. El MRU vigente incluye DC1 y Sensor1; los otros registros son asociaciones upstream. Los clientes del servicio horario de DC1 que aparecen en SPAN no se deben contar como consultas entrantes a VIP10. El vigilante de identidad lee procesos/sockets/CARP por SSH; no envia consultas NTP de hora. Las consultas ntpq modo 6 no estan sujetas al mismo limited del servicio de hora. El resumen vigente de A muestra cuatro rate-limited y dos KoD acumulados; sin contadores inmediatamente antes/despues no se usa ese acumulado como prueba de cuatro descartes de este intento. No hay estadistica por evento de servidor que permita asignar cada timeout exclusivamente al limitador. `reslist` pidio autenticacion y no estuvo disponible; no se obtuvo ni uso clave administrativa.

El plan anterior de ocho consultas por minuto implica promedio 7.5 s por consulta diagnostica y rafagas a 4 s, antes de sumar el daemon. La guarda de 2 s se incumple en la concurrencia observada. [Reglas NTP](https://www.ntp.org/documentation/4.2.8-series/accopt/) y [gestion de tasa por direccion cliente](https://www.ntp.org/documentation/4.2.8-series/rate/) sustentan esta interpretacion; no se infiere una causa fisica del reloj.

### Solucion prospectiva, no aplicada

Mantener kod/limited y los daemons. Asignar una fuente diagnostica estatica por equipo, ligada explicitamente a la misma interfaz/reloj, distinta de la fuente del daemon; sin rotacion de IP, sin NAT que vuelva a agruparlas y sin excepciones ilimitadas. La separacion evita que dos emisores independientes consuman la misma guarda, no habilita subir la tasa: ocho consultas espaciadas 16 s, y para una futura serie tandas como minimo cada 180 s. La cadencia queda por debajo de la tasa admitida incluso por fuente diagnostica. No se cambiara el calendario tras ver un resultado ni se descartaran muestras. RATE invalida y detiene; no se ignora ni se reintenta.

Antes de una ejecucion deben inventariarse las direcciones concretas, fijarse T0/calendario/hash y comprobarse la fuente observada por el servidor. Esta propuesta requiere revision de los plazos de tanda del supervisor antes de una futura hora: **no es un cambio de parametro autorizado sobre la cadena vigente de tandas a 60 s/consultas a 4 s**. La prueba acotada propuesta usa una tanda por equipo y no modifica esos contratos. Si no se aprueba separar fuentes, no hay garantia de evitar colisiones con daemons independientes en la misma IP: bajar solo la media no resuelve la guarda. No se detiene chrony/timesyncd ni se desactiva proteccion global.

## 2. Correccion de asociacion TX

El modo diagnostico ahora examina la peticion completa en cada mensaje de MSG_ERRQUEUE, en vez de aceptar la primera marca disponible. Conserva todos los mensajes leidos, incluidas marcas antiguas/no asociadas, y drena tambien tras timeout sin fabricar RX/bracket final. Acepta una sola coincidencia con marca integra; mas de una coincidencia, truncamiento, ausencia, error o cola no agotada en el limite de 50 lecturas rechazan. Las filas no consumidas por alcanzar ese limite no se presentan como observadas. Se restaura el timeout original del socket. RX tardio con originate distinto y RATE siguen rechazados; no se toma una respuesta posterior para ocultar el error. En V3, recibir RATE corta los envios restantes de la tanda; los slots pendientes quedan como no_adquirida_tras_RATE, sin marcas inventadas y sin reducir el denominador de ocho. Una regresion ejecuta medir y verifica un solo envio y ocho registros. Se conservan los modos historicos y archivos antiguos.

La unicidad se refiere a los mensajes observados durante esta adquisicion acotada; no se declara que el kernel no pueda entregar otros eventos posteriormente. Estos se conservaran como no asociados a la siguiente consulta. TX_SCHED marca antes del planificador, RX_SOFTWARE en recepcion software; no equivalen a salida/entrada fisica del cable. [Documentacion del kernel](https://www.kernel.org/doc/html/latest/networking/timestamping.html) explica la entrega en cola y multiples marcas en capas virtuales. No se cambia a OPT_ID ni se exige una ABI nueva en esta correccion: la peticion completa y orden temporal validado proporcionan la asociacion conservadora usada aqui.

Once regresiones nuevas incluyen timeout con marca pendiente y siguiente consulta, timeout con TX ya disponible, respuesta tardia, RATE con TX correcto, marca antigua, duplicacion ambigua, truncamiento, cola no agotada, ausencia y restauracion de timeout. La prueba de cadena operativa real (con dobles de IO/procesos) se amplio con timeout/RATE/TX no asociado, verificando supervisor, controlador, vigia y no aprobacion global.

## 3. C10 y marcas

[Definiciones, reconstruccion y limites](C10.md). Las 263 diferencias de cobertura se recalcularon desde 234 PCAP originales con los modulos operativos y coinciden exactamente con el informe previo. No se encontraron candidatos de conexion ambiguos segun la regla vigente. Los 16.794 ms son una mediana de valores absolutos; todas las diferencias firmadas son negativas. No se corrigio ningun reloj ni se restaron offsets estimados. La entrada DNS de ambas referencias esta publicada como proyeccion saneada y vinculada a los 86 intercambios C10.

## 4. Intervalos y cero del archivador

[Conciliacion y definicion prospectiva](INTERVALOS.md). El cero representa arranque con fin dinamico, no una captura planificada de duracion cero. Se conserva el original. C10 formal mantiene el intervalo completo del manifiesto del archivador; el periodo util se informa aparte y no convierte el fallo en aprobado.

## 5. Validacion y comprobacion preparada

Windows: **506 passed, 75 subtests passed, 12 skipped** (omisiones de plataforma). Python 3.12.3/Sensor1 y 3.13.5/bastion: once pruebas nuevas de cola, ocho de adquisicion y cuatro de cadena, todas aprobadas con dobles, sin instalacion. [Regresiones Windows](regresiones-windows.json) y [Linux](regresiones-linux.json). Los errores de consulta administrativa de esta revision se documentan como limites, no se confunden con fallos de la ejecucion conservada.

[Plan real acotado](comprobacion-acotada.json): maximo 240 s incluidos cierre y parada, una tanda NTP por equipo, 32 DNS identificados, capturas de ambas referencias, calendario fijo, sin generadores de perfiles, sin repeticion ni continuacion automatica. Preparado para revision, **no ejecutado**. Faltan asignacion verificada de fuentes y T0 antes de poder instanciarlo; no se simulan esos datos como si fueran reales. Los fallos deliberados se verifican con dobles, no provocando RATE en el servicio de produccion.

[Indice](INDICE.md), [reproduccion](REPRODUCCION.md) y [SHA-256](SHA256.json). Los originales siguen privados; la proyeccion DNS permite revisar claves/tiempos/multiplicidad, no contenido HTTP, autenticidad fisica de timestamps ni payload DNS completo. Ninguna prueba offline acredita estabilidad durante una hora.

Estado final cotejado por lectura: V2 detenido, V1 activo, Clientes encendida sin generadores; sin despliegue. [Comprobacion saneada](estado-final.json).
