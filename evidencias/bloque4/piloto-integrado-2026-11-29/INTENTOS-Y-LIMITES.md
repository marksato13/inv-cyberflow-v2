# Intentos y límites del piloto V4-a

## Cierre del 29-nov, intento previo

`cerrar-v4a-una-vez.sh` esperó ambos manifiestos y llamó a `/usr/bin/time` en el
bastión a las 23:38:47 UTC. El binario no existe allí: terminó con código 127 a
las 23:38:50. `cerrar_v2.sh` no había empezado (`cierre.jsonl` aún no existía).
Los archivos `operacion/cierre-v4a-control.txt` y
`operacion/cierre-v4a-stdout.txt` conservan el intento. La corrección fue medir
el mismo cierre autorizado mediante `medir-cierre-recuperado.py`, que invocó
`cerrar_v2.sh` una vez a las 23:40:56 UTC y conserva stdout, tiempos, RSS y
espacio. No se volvió a generar tráfico ni se repitió el piloto.

## Prueba del verificador del 30-nov

El primer pase dirigido `pruebas-verificador/20261130T001448Z-24260` falló
porque el caso técnico esperaba selección de archivos para un ancla en 500 s,
anterior a la trama nueva en 500,1 s. El algoritmo conservador leía todos los
archivos en ese caso, tal como debía. Se corrigió el arnés para usar un ancla
de 510 s y una historia que abarca la trama. El pase dirigido posterior
`20261130T001641Z-11820` pasó 11 pruebas; la suite
`20261130T001708Z-20108` pasó 381 pruebas y 50 subpruebas. Son pruebas del
código preparado después de la captura, no resultados del cierre original.

## Comparación técnica aislada

La medición de `medir-verificador-tecnico.sh` usa una copia del código y la
salida del extractor en `/tmp/cf-verificador-tecnico-piloto/`. Lee las capturas
originales, pero escribe solo en esa carpeta. La versión operativa del piloto
sigue siendo `9232741`; no se mezcla este experimento con V4-a ni con el
conjunto de investigación. El original pasó 40/40 en **1:05:51** y 180 336 KiB
de RSS. La variante técnica, con índice de tiempos reales de PCAP y las mismas
40 anclas, pasó 40/40 en **4:46,03** y 180 256 KiB. Ambos `verificacion.json`
tienen exactamente el mismo SHA-256:
`0f24d14f56efc9d71474431b8159954025bb51968ee7172edc3d9b804bd83294`.
Esto compara el piloto observado; la duración de un cierre de 49 h sigue sin
medirse. La captura no se repitió.
