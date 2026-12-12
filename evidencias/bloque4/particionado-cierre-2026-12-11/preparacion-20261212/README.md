# Resultado preparatorio: BLOQUEADO
Se conservan satisfechas la observacion pasiva, la inspeccion privilegiada EVE y la instalacion anterior, solo dentro de su alcance. No se repitieron.

## Capacidad nueva
Fixtures regenerables de 32768 y 131072 conexiones, datos fabricados por cierre_tecnico.preparar; dos cotejos, secuenciales, Python del staging de Sensor1. 32768: RC0/0, temporales muestreados 158926352/115066384 bytes; 131072: RC1/3 por SQLITE_FULL con limite de fichero SQLite 357912576 bytes. RSS y duraciones en resumen-capacidad.json, muestras cada 50ms en mediciones.json. Se conservan DB y salidas fallidas en el staging privado. El pico muestreado puede perder transitorios; los bytes logicos no equivalen a bloques fisicos ni identifican por separado journal. No se midieron particiones excepcionalmente grandes ni se mapeo aun esta poblacion al programa completo de 49 h.

El 1 GiB instalado es presupuesto de DISCO temporal agregado, no RAM. RLIMIT_AS permanece en 4000000 KiB por proceso. No se propone una cuota nueva mediante extrapolacion de estos fallos: falta una corrida completa representativa que mida DB, journal, otros temporales, memoria y tiempo y justifique margen. Los errores no demuestran entradas de investigacion danadas: son agotamiento de capacidad tecnica. Se conservaron denominadores y archivos.

## Presupuesto
montajes-vigentes.json distingue Sensor1 raiz/EVE/cierre (mismo dispositivo, contado una sola vez), bastion datos y bastion raiz (dispositivos distintos). presupuesto-por-montaje.json conserva todas las partidas V5; son hipotesis, no medidas de picos. No hay cota acreditada para drenaje o crecimiento de servicios; no se rellena con cero ni se declara financiada. Falta completar esa medicion para aprobar.

## Vigilancia y despliegue
NO se completo todavia la vigilancia presupuestaria integrada ni sus cuatro casos de parada solicitados. La instalacion previa no acredita esa integracion. No se desplego otra correccion ni se aumento la cuota sin medicion. Estos son pendientes PREPARATORIOS, no condiciones que deban posponerse a las 49 h.
Quedan pendientes: integracion fail-closed al controlador, prueba operativa offline con manifiestos/parciales y fallo de parada; medicion completa representativa y excepcional; cota justificada y encaje; despliegue de ese candidato y reproduccion completa desde clon limpio.

## Reproduccion y limites
ensayo_capacidad.py conserva el generador y ordenes exactas. Requiere el checkout tecnico de la revision indicada por el staging anterior y directorio nuevo; no reutilizar nombres ni relanzar automaticamente los intentos fallidos. No abre sockets de trafico; solo se usaron SSH administrativos de transporte. Los originales PCAP/EVE privados no se usaron. Un clon limpio permite recuperar las entradas regenerables y comprobar manifiestos; NO se acredita en esta entrega una reproduccion integral ya ejecutada desde ese clon.
Las comprobaciones longitudinales (continuidad real, tasas, muestras stats, perdidas y cierre a 49 h) siguen pendientes de una captura futura expresamente autorizada. No hubo otra hora integrada ni 49 h.
