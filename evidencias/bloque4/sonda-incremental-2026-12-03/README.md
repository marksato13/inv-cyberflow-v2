# Sonda incremental y nueva secuencia condicionada

Preparacion: codigo base 106b58f, fuentes exactas en fuentes-sha256.json. Cambios: peticion antes del envio; retorno de envio; RX inmediatamente tras recibir; TX al extraerlo. Timeout y fallo final conservan hechos parciales sin completar marcas ausentes. Exceso operativo no equivale a salto fisico; este ultimo permanece null.

Validacion final: 449 pruebas y 65 subcasos aprobados; 12 omitidas por Windows (comprobador bash). Suite anterior restringida: 24 fallos/432 aprobadas, por bloqueo de Bash y sockets; registro integro conservado. Suite sin restricciones inicial 448/65; tras ultima asercion y campos, suite final 449/65. Ninguna asercion debilitada.

Despliegue: bastion, Sensor1 y DC1, respaldos integros operacion-antes.tar.gz en respaldos/SONDA-INCREMENTAL-20261203-R2 por host. Hashes en despliegue.jsonl. Biblioteca recompilada en Sensor1 y copiada a DC1; ABI, carga ctypes, relojes y ldd compatibles en ambos. Primer intento de preparacion fallo antes de modificar codigo al exigir hashes de archivos nuevos en bastion; conserva su respaldo y registro.

Ejecucion reservada: INCREMENTAL-20261203T140233Z. Protocolo prospectivo nativo, limites intactos. Preflight laboratorio aprobado, ventana prevista 14:15-15:15 UTC, tres tandas frescas desde 14:05 UTC. Era el intervalo prospectivo registrado; el resultado final fue aborto previo al arranque, detallado debajo.

Originales y respaldos privados permanecen en cada equipo; no se publican configuraciones completas. Los datos tecnicos no pertenecen al conjunto de investigacion. Intento anterior V2-D60-20261203T050114Z no_aprobada intacto.

## Resultado final del intento

ID de serie INCREMENTAL-20261203T140233Z; ID de lanzamiento V2-D60-20261203T140809Z. **NO APTA para continuar; resultado global no_aprobada/fallido.** Tres tandas 14:05, 14:06 y 14:07 UTC aptas con 8/8 muestras por host, TX/RX kernel reales y adquirente nativo. Incertidumbres totales 0,2373633385; 0,3399105072; 0,2547073364 ms. La puerta historica 0,25 ms habria rechazado la segunda y tercera; no se aplica retrospectivamente a la regla prospectiva.

A las 14:08:26,847140 UTC, vigilante Sensor1: bracket 61394 ns >50000 ns, estado insuficiente. La vigilancia posterior invalida la continuacion aunque la serie anterior fuera apta. No prueba salto fisico ni permite atribuir causa a hipervisor, carga o relojes. El lanzador comprobo el preflight de laboratorio efectivo y rechazo el control temporal a las 14:09:20,963 UTC. Se conserva el motivo original alerta_reloj, cuyo detalle preciso es lectura local demasiado lenta.

Generacion efectiva **0 s**, cero perfiles/tramos ejecutados. Hubo cinco sondas previas de preparacion, registradas fuera del periodo util; no equivalen a una hora ni a transacciones del programa. Archivador incompleto, 10 PCAP/3011846 B y EVE 91947 B; final 14:09:34,803588 UTC. Manifiesto registra delta_nic_rx_dropped=361: se conserva como observacion, sin atribuirlo a perdida del periodo util, que no existio. PCAP/EVE declarados completos para el fragmento archivado no certifican integridad de una hora.

Cierre de aborto documentado en cierre/cierre-prearranque.json y resultado-global.json, sin inventar manifiesto de generador o ejecutar un cierre de hora sobre un periodo inexistente. La primera recopilacion de hashes encontro ausente el directorio de generacion; sondas estaban en su ruta propia y se conservaron sus hashes. Cierre analitico completo, C10, atribucion causal y requisitos longitudinales siguen pendientes. Intento previo no_aprobada y piloto intactos.

Parada final: parado si, cero fallos/no_verificados; vigilantes remotos pgrep rc1, sin procesos. LAB-CLIENTES sigue encendida, sin generadores. V1 captura/Suricata/limpieza activos. Sin ataques, repeticiones ni 49 h.

## Reproduccion y limites

Desde un clon: `python evidencias/bloque4/sonda-incremental-2026-12-03/reproducir.py`. Recalcula las tres auditorias y sus prefijos disponibles en ese instante, los brackets de sonda, la serie al aprobarse, la serie completa posterior NO APTA, alerta, bloqueo y generacion ausente. Intentos fallidos del reproductor quedan en reproduccion-intento1.txt; se corrigio la seleccion temporal del reproductor, no los resultados. Codigo operativo b43c29d; superposicion sobre VERSION base desplegada 078d3bf, no un despliegue completo de main. Fuentes y biblioteca identificadas en los manifiestos de hashes.

Se publican muestras NTP completas, vigilancia numerica y estados de identidad/CARP saneados, comandos, planes previos, registros y hashes. Originales privados conservados en bastion, Sensor1, DC1 y srv-dmz: configuraciones, salidas completas de interfaces, logs crudos CARP/ntpd, PCAP/EVE y referencias. La revision publica recalcula decisiones numericas; no puede autenticar por si sola la adquisicion en los equipos ni reevaluar paquetes privados. No se transfirieron capturas. La revision automatica rechazo una copia recursiva potencialmente sensible; se sustituyo por 45 archivos de texto enumerados/saneados (457208 B) con hashes verificados.

Verificacion desde clon limpio remoto en fa8bcb68521df6b369fe9c0fab983e2bdd870603: reproduccion identica, 64 hashes correctos y ocho regresiones unittest aprobadas. Registro: verificacion-clon-limpio.json. No se necesitaron originales privados ni archivos locales adicionales.
