# Extracto DNS revisable y verificación local

Se procesaron en Sensor1 los originales disponibles de V2-ARRANQUE-D60-20261206T031336Z: 675 segmentos de captura y una referencia PCAP DC1 conservada. Antes y después de cada lectura se comprobó el SHA-256 del original. No se cambiaron ni se transfirieron PCAP privados. Solo se recuperaron tres JSON seleccionados, no un directorio recursivo.

El nuevo saneador [extraer_dns_revision.py](../../../captura/extraer_dns_revision.py) publica una **proyección por paquete**, no un PCAP reconstruido. Esto permite revisar las relaciones necesarias sin fabricar tramas ni exponer payloads. Incluye fuente/registro original, tiempo entero en ns (sin paso por float), longitudes, etiquetas VLAN, flags/conteos DNS, dirección consulta/respuesta, qtype/qclass e identificadores consistentes anonimizados. Sustituye cliente, puerto, ID y nombres exactos/canónicos por tokens mediante mapas biyectivos comunes en memoria; no publica el mapa. No elimina duplicados ni candidatos no elegidos.

Resultados: 2520 registros seleccionados: DC1 840 (420 consultas y 420 respuestas), Sensor1 1680 (840 y 840). Cada registro DC1 tiene dos candidatos Sensor1 dentro de ±500000000 ns. Antes/después coinciden todas las relaciones y diferencias temporales; los campos no saneados permanecen idénticos. [dns-verificacion.json](dns-verificacion.json) conserva hashes y conteos de las 676 fuentes y motivos de exclusión (tráfico fuera de población/no IPv4). No se observaron entradas que activaran rechazo por truncamiento, fragmentación relevante o DNS/TCP no soportado en esta pasada.

Hay una consulta DC1 a 03:14:39.104796 UTC anterior a la primera de generación (03:21:04.462727 UTC). Se conserva: los 420 intercambios del extracto no se reducen artificialmente a los 419 del C10 publicado. La última consulta es 04:10:34.222628 UTC. La pertenencia al generador se verifica con sus manifiestos privados; este extracto no inventa esa asociación.

Archivos públicos: [dns-paquetes.json](dns-paquetes.json), [dns-relaciones.json](dns-relaciones.json), [dns-verificacion.json](dns-verificacion.json). La reproducción recalcula todos los candidatos y diferencias, comprueba su igualdad exacta con la salida publicada y concilia conteos y fuentes. El margen de 0,5 s describe candidatos para revisión; no convierte automáticamente cada candidato en transacción comprobada ni modifica el algoritmo C10.

## Qué sigue privado y qué no permite verificar el extracto

1. Los valores originales de IP/puerto/ID/nombre y la fidelidad del mapa: verificados localmente antes/después, pero no demostrables únicamente con tokens y hashes públicos.
2. Payload DNS completo, RDATA/TTL de respuestas, checksums originales, cabeceras MAC/interfaces y bytes omitidos: no permite auditar su contenido ni autenticidad. Flags, conteos, qtype/qclass sí se conservan.
3. La correlación completa con JSONL de DC1 y manifiestos de transacciones del generador: no se publican aquí; por tanto la selección de los 419 intercambios comprobados y las comprobaciones semánticas de respuesta siguen requiriéndolos.
4. La fidelidad del universo seleccionado frente a todos los bytes de los 676 originales y el tráfico excluido: se coteja localmente y se documentan conteos/hashes, pero su verificación independiente completa requiere acceso privado.

Sí se pueden revisar sobre las entradas públicas: igualdad de claves anonimizadas, candidatas por sentido y ventana, multiplicidad de copias, orden/tiempos/longitudes, diferencias y elección eventual de primera copia. No se afirma reproducción independiente completa de C10 o de contenido a nivel PCAP. El impedimento a publicar los originales completos es su contenido de red/payload no saneado; la proyección mínima evita ese contenido y explicita exactamente su alcance.
