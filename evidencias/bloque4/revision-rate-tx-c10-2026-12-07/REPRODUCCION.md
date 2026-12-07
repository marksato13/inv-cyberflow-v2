# Reproduccion y limites

Python >=3.12, biblioteca estandar para la reproduccion. La suite completa usa pytest (la pasada Windows uso pytest instalado en el entorno); los tests especificos tambien funcionan con unittest, sin dependencias externas. No hay acceso al laboratorio en estos comandos:

```
python evidencias/bloque4/revision-rate-tx-c10-2026-12-07/reproducir.py
python -m unittest discover -s tests -p test_sonda_cola_tx.py -v
python -m unittest discover -s tests -p test_sonda_adquisicion.py -v
python -m unittest discover -s tests -p test_diagnostico_integrado.py -v
```

Para la regresion completa: `python -m pytest -q tests`. La reproduccion debe coincidir exactamente con resultado-esperado.json y conserva el resultado historico no_aprobada. Los once tests TX usan sockets dobles con colas; la integracion usa supervisor, sonda, auditor, controlador y vigia reales con reloj/procesos/adquisicion dobles, incluidos timeout, RATE y TX no asociado. Nada configura ni prueba un servidor NTP real.

Se recalculan las restas, mediana y conversion entera/float de las 263 filas; igualdad de tuplas/puertos/ID y numero de candidatos guardados; diferencia de tiempo y correspondencia originate/transmit de RATE; relaciones DNS y sus 86 enlaces a C10; coherencia geometrica del calendario/ventana propuestos. El evaluador C10 original se invoca mediante la reproduccion de la entrega anterior. El dictamen historico no cambia.

`extraer_marcas_originales.py` documenta la reconstruccion ejecutada en Sensor1 sobre los originales: importa cobertura_v2, lee transacciones/PCAP y compara todas las diferencias con cobertura.json. **Su salida es privada**, porque incluye trafico NTP adicional; no es la entrada publica ni debe subirse recursivamente. El paquete publico selecciona solamente metadatos C10 y NTP entre las dos parejas de equipos/VIP. La extraccion DNS usa captura/extraer_dns_revision.py sobre ambas referencias y actualiza solo la etiqueta de ejecucion a la actual, conservando verificacion de hashes y relaciones antes/despues.

No se recalculan publicamente todos los payloads, TTL/respuestas DNS ni la integridad completa del PCAP/EVE; para ello faltan originales privados. La proyeccion conserva claves equivalentes por tokens y tiempos exactos y permite comprobar el emparejamiento temporal publicado. No publica mapas inversos. La asignacion de 263 filas a sus paquetes se ejecuto sobre originales y se coteja con metadatos/hashes; la seleccion no prueba por si sola que no existan paquetes omitidos. La causalidad fisica de las marcas y el PID exacto de la consulta concurrente no son deducibles del paquete saneado.

El plan real de 240 s no se ejecuto. Sus casos de fallos deliberados se validaron offline; no se indujo RATE en produccion. Las fuentes diagnosticas concretas, T0 y aprobacion de la nueva cadencia siguen pendientes. No hay despliegue del candidato ni permiso implicito para otra hora.

El candidato incluye corte inmediato de RATE. Los registros de regresion identifican el commit comprobado. El plan acotado es una especificacion para revision, no un arnes ejecutable: ligar fuentes y ejecutar slots absolutos exige implementacion y verificacion previas; el bucle vigente duerme despues de cada consulta y no garantiza esos slots. No se ha cambiado ese calendario operativo.

Clon limpio comprobado: `f24d0e1e35beb664fc25665c8474ce2e72efc0eb`; [registro de reproduccion y once pruebas TX](verificacion-clon.json). La suite completa uso pytest 9.0.3 y Python 3.14.3; las pruebas Linux usan unittest de Python 3.12.3/3.13.5. El commit posterior solo incorpora este registro y sus enlaces/hashes.
