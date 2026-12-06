# Viabilidad del extracto DNS mínimo

No se publica un PCAP en esta entrega. El extractor existente captura/sanear_pcap_dns.py filtra DNS IPv4/UDP entre población y servidor, pero copia cabecera de registro y trama completas: conserva IP, MAC, nombres y payload. No constituye anonimización suficiente. captura/extracto_pcap.py convierte tiempos mediante float; no se debe usar para prometer conservación exacta de nanosegundos.

Es técnicamente posible preparar una selección saneada de las dos referencias, pero no se ha inspeccionado de nuevo el contenido privado ni verificado un saneador sobre esas capturas. Por tanto, su publicabilidad segura está pendiente, no demostrada. No se reintenta la transferencia recursiva rechazada. Los originales permanecen privados.

Para revisar una transacción: conservar consulta/respuesta DC1 y TODAS sus copias y candidatas Sensor1, incluidos reintentos, duplicados y candidatos ambiguos en la ventana; no seleccionar solo las parejas elegidas por el algoritmo. Para reproducir el C10 DNS completo de 419 transacciones/838 pares se necesita el universo DNS pertinente, incluidos no emparejados y extremos de cobertura, no un ejemplo aislado.

Procedimiento propuesto: selección local explícita de registros de ambas referencias; conservar orden, cabeceras PCAP de tiempo enteras, longitudes y distinciones de duplicados; mapa biyectivo común de endpoints/MAC/nombres/IDs a valores sintéticos, preservando equivalencias, longitudes y compresión DNS; revisar VLAN, fragmentación, truncamiento y tipos no soportados con rechazo cerrado; recalcular checksums alterados y declarar campos editados. Comparar antes/después los conteos y emparejamientos mediante tokens anónimos estables, verificar ausencia de colisiones, inspeccionar el contenido y publicar solo lista explícita de archivos revisados y hashes. No se alegará que los checksums recalculados prueban los originales.

## Dependencias privadas que permanecen

La entrega numérica anterior permite recalcular medianas y conteos de sus entradas proyectadas, pero NO verificar independientemente:

1. Correspondencia de claves reales ID DNS, qname/qtype, endpoints, puertos y ventana temporal entre ambas referencias.
2. Asociación consulta/respuesta frente a reintentos, colisiones y candidatos ambiguos; exclusión justificada de no emparejados.
3. Existencia y multiplicidad de copias SPAN, selección de la primera marca y ausencia de copias omitidas.
4. Correspondencia del registro DNS DC1 con su PCAP y de las etiquetas publicadas con paquetes reales.
5. Cobertura temporal efectiva del conjunto original, pérdidas, truncamientos, longitudes y checksums originales.

Un extracto saneado completo permitiría revisar las relaciones y cálculos sobre el extracto. Su fidelidad al original y los campos sustituidos seguirían dependiendo de custodia privada y de la verificación local antes/después. No se declara completa la reproducción independiente a nivel de paquetes.
