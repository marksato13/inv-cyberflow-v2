# Indice

| Conclusion | Evidencia |
|---|---|
| Ejecucion no aprobada conservada | [Entrega anterior](../hora-adquisicion-v3-2026-12-06/INFORME.md) |
| VIP atendida por A, limites y daemons concurrentes | [Configuracion seleccionada](ntp-configuracion-seleccion.json), [concurrencia en paquetes](ntp-concurrencia.json) |
| Correccion TX y regresiones | operacion/sondar_ntp_kernel.py, operacion/diagnostico_ntp.py, tests/test_sonda_cola_tx.py, tests/test_diagnostico_integrado.py; [Windows](regresiones-windows.json), [Linux](regresiones-linux.json) |
| Mediana de 16.794 ms y emparejamiento/unidades | [C10.md](C10.md), [263 filas con marcas](c10-marcas-reconstruidas.json) |
| DNS entre ambas referencias | [522 filas](dns-paquetes.json), [relaciones](dns-relaciones.json), [86 enlaces C10](dns-enlaces-c10.json), [saneamiento antes/despues](dns-verificacion.json) |
| Cero inicial y fin dinamico archivador | [Intervalos](INTERVALOS.md), [eventos y tope](archivador-intervalos.json) |
| Estado final sin despliegue | [Comprobaciones](estado-final.json) |
| Preparacion real acotada no ejecutada | [Plan de 240 s](comprobacion-acotada.json) |
| Clon limpio | [Resultado y commit comprobado](verificacion-clon.json) |
| Reproduccion y limites | [REPRODUCCION.md](REPRODUCCION.md), [script](reproducir.py), SHA256.json |

No se publican mapas inversos, PCAP/EVE originales, payloads, credenciales ni configuracion completa ajena a NTP. La proyeccion permite revisar relaciones y marcas; autenticidad fisica de los relojes, datagrama-a-PID historico y contenido completo siguen dependiendo de originales/instrumentacion no disponible. Los archivos originales no se reconstruyen artificialmente.
