# Arnes R2: comprobacion tecnica aprobada

Candidato operativo conservado: `7bcc77e913c5244e3234f0a1612e4ae99892dcf1`. Correccion del arnes: `0873b466225194588f9cef189b6329c85cf26843`. El intento tecnico anterior, de 240.2344005 s y dictamen revisado no aprobado, permanece intacto en [adopcion-v3-2026-12-06](../adopcion-v3-2026-12-06/INFORME.md).

La correccion termina tras completar las tres tandas y controles; reserva 30 s dentro de los mismos 240 s para validacion y parada. Verifica la duracion total con monotonic y wall. No cambia el candidato operativo ni ningun criterio NTP/C10. Nueve regresiones del arnes pasan localmente y en Python 3.13 del bastion, incluidos exceso 240.2344, validacion tardia, parada tardia, excepcion y frontera exacta 240 s.

Unico nuevo intento tecnico: inicio 1796615500.0001643, fin 1796615682.9013052; wall 182.90114092826843 s y monotonic 182.9002783719916 s. Ambas duraciones incluyen arranque, adquisicion, validacion y parada y satisfacen el maximo registrado antes del inicio. 48 consultas validas, tres tandas por equipo, controlador y vigia conformes; parada rc=0. Inicializacion operativa en 1.4185690879821777 s, dentro del plazo vigente de 3 s. Los vigilantes conservan 166 lecturas por equipo.

## Reproduccion offline

Desde la raiz de un clon limpio con Python estandar, sin acceso al laboratorio:

```
python evidencias/bloque4/arnes-v3-r2-2026-12-06/reproducir.py
python -m unittest discover -s evidencias/bloque4/arnes-v3-r2-2026-12-06 -p test_tecnica_v3_r2.py -v
```

Se recalculan SHA-256, duracion wall, protocolo y asociacion TX/RX de las 48 consultas proyectadas, comparaciones de las 166 lecturas por equipo y plazo de inicializacion. Monotonic y estado remoto de parada solo se cotejan con registros. Resultado esperado: tecnica aprobada, 48 consultas, sensor=166 y dc1=166. El script del arnes no debe ejecutarse contra el laboratorio para reproducir: los tests usan dobles.

## Seleccion y limites

`tecnica-seleccion.json` conserva plan, inicio, resultado, controlador, vigia, paradas, comando, control y eventos, y las 48 consultas con brackets y marcas exactas. Se omiten cabeceras de red TX despues de cotejar que terminan en la peticion; refid usa sustitucion biyectiva de cuatro bytes. `vigilantes-seleccion.json` sustituye nombres de equipos por roles. La autenticidad de las cabeceras omitidas y de los refids originales depende de originales privados. No se certifica una cota fisica.

`SHA256.json` relaciona los archivos de reproduccion. Los registros individuales `tecnica-*.json` permiten consultar cada paso; la seleccion agregada es la entrada de reproduccion.

## Continuacion autorizada en curso

La aprobacion habilito el preflight efectivo y tres tandas frescas, aprobados. Se lanzo una sola ejecucion `V2-ADQV3-D60-20261207T040636Z`, plan generacion 1796616960..1796620560 (3600 s). El registro del lanzador confirma inicio 2026-12-07T04:16:06.281642Z. Esta entrega tecnica no anticipa el dictamen de esa hora: su cierre y publicacion siguen pendientes. Sin reintentos automaticos ni 49 h.
