# Extracto V4-a, versión 2

El paquete `cf-piloto-v4a-extracto-v2.tgz` corresponde al piloto `V2-PILOTO-20261129T204311Z`. SHA-256: `76cde7d1d6ae5a2e1931e5c46a256c40d1e951261cf023c4b06611c365bf5b58` (262 438 406 B). Ese hash coincidió en Sensor1, bastión, descarga de la release y clon local. Se generó con `preparar-extracto.py` del commit `078d3bf91769f6652dbba775c88262644db07bf3`, código de extracción del laboratorio `9232741` y la misma clave privada HMAC que el intento 1. El manifiesto interior enumera 2 200 ficheros; `auditar-paquete.py` verificó todos y halló cero IP/MAC ajenas y ninguna clave incluida.

Desde una carpeta vacía y una ruta corta en Windows, los insumos se obtienen así; no se necesita ningún archivo del laboratorio:

```powershell
git clone -c core.longpaths=true https://github.com/marksato13/inv-cyberflow-v2.git C:\cfv4\repo
cd C:\cfv4\repo
gh release download piloto-v4a-2026-11-29 --pattern cf-piloto-v4a-extracto-v2.tgz --dir C:\cfv4
(Get-FileHash C:\cfv4\cf-piloto-v4a-extracto-v2.tgz -Algorithm SHA256).Hash
New-Item -ItemType Directory -Force C:\cfv4\paquetes | Out-Null
tar -xzf C:\cfv4\cf-piloto-v4a-extracto-v2.tgz -C C:\cfv4\paquetes
python -X utf8 evidencias/bloque4/piloto-integrado-2026-11-29/auditar-paquete.py --paquete C:\cfv4\paquetes\V2-PILOTO-20261129T204311Z --salida C:\cfv4\auditoria.json
```

La primera versión del extracto permanece conservada junto a su resultado **GLOBAL NO SATISFACTORIO** (`../recalculo-clon-limpio-4ec2aee.txt`). Sustituyó indebidamente cinco puertas de enlace de la topología experimental ya pública. Además, Linux y Windows representaron `http_method_entropy_60s` de una ventana con 0.9975025463691152 y 0.9975025463691153. La corrección v2 conserva esas puertas de enlace y registra esa diferencia de un ULP en dos CSV; el comparador admite hasta dos ULP solo para las 28 características finitas, nunca para IDs, controles, filas o diferencias materiales. `tests/test_recalcular_csv.py` cubre los casos negativos. Ningún criterio del piloto, programa, original ni referencia histórica se cambió.

Desde un `git clone -c core.longpaths=true` limpio en `C:\cfv4b\repo` del commit `078d3bf`, con Python 3.14.3 y pytest 9.0.3, la suite dio **384 pruebas y 53 subpruebas aprobadas**. Con la release y el commit final `bb9133c` descargados nuevamente en `C:\cfv4final`, se obtuvo el mismo resultado de suite, auditoría y recálculo. El comando reutilizable es:

```powershell
python -X utf8 operacion/recalcular_desde_capturas.py C:\cfv4\paquetes --id V2-PILOTO-20261129T204311Z --referencia-extraccion paquete --salida C:\cfv4\recalculo-piloto-v2.json
```

Resultado: **GLOBAL SATISFACTORIO**, cero diferencias inesperadas en cobertura, extremo, DNS, copias y extracción. El JSON conserva las dos celdas y su delta `1.1102230246251565e-16` en `redondeos_features_tolerados`; no las disimula. Las diferencias esperadas son rutas del clon, tráfico ajeno filtrado, MAC seudónimas y hashes de ficheros filtrados; están enumeradas individualmente en la salida.

Para reproducir el dictamen sin modificar el paquete descargado, haga una **copia** de la carpeta extraída y ejecute:

```powershell
$id='V2-PILOTO-20261129T204311Z'
New-Item -ItemType Directory -Force C:\cfv4\dictamen | Out-Null
Copy-Item -LiteralPath ('C:\cfv4\paquetes\'+$id) -Destination C:\cfv4\dictamen -Recurse
$base='C:\cfv4\dictamen\'+$id
$p=$base+'\pruebas\'+$id
$c=$base+'\capturas\'+$id
python -X utf8 operacion/evaluar_piloto.py --pruebas $p --capturas $c
python -X utf8 operacion/revisar_criterios.py --pruebas $p --capturas $c
python -X utf8 operacion/estado_global.py $id --pruebas $p --ejecucion-dir ($p+'\registros') --captura-dir $c --codigo-salida
```

`criterios.json` y `resultado-global.json` fueron **idénticos estructuralmente** a la referencia del paquete; `criterios-revisados.json` solo cambió su `generado_utc`. El resultado volvió a ser `global: aprobada`, `dictamen: aprobado`, rc 0, y conservó los seis pendientes exclusivos de 49 h. Los registros completos de estos tres comandos y de la suite están en esta carpeta.

Los PCAP y EVE íntegros del laboratorio permanecen privados: pueden contener tráfico ajeno y el extracto conserva únicamente tráfico experimental. Por ello el análisis de tramas descartadas y la continuidad de la EVE fuente se respaldan con manifiestos, resúmenes, hashes y registros saneados, pero no pueden repetirse independientemente a partir de los originales completos. Este paquete es **validación técnica**, no datos de investigación definitiva.
