# C49 · Integración del servicio en el bastión

**Corte técnico del 14 de diciembre de 2026 a las 19:50 de Lima. Bloqueado para lanzamiento.** Se instaló el coordinador y se comprobó el entorno de gestión independiente. El intento histórico se conserva con RC 4 y dictamen no aprobado. No hay nueva solicitud, nuevo ID, consumo ni inicio. La comprobación de gestión no ejecutó el coordinador de campo.

## Piezas y alcance

La base V2 [cbd6797](https://github.com/marksato13/inv-cyberflow-v2/commit/cbd679725c85a368f4e28f5b5ba6522657d9eadd) y el paquete privado 7d39d4b están identificados en la [entrega anterior](../c49-continuidad-20261214/README.md). La revisión de integración privada a4325260be618b8072b843e059b17327d9703632 contiene la corrección de identidad, las pruebas y la unidad. Se preservó la revisión descartada en preparación, sin aplicarla. En el bastión se verificaron 42 entradas, entre ellas 21 módulos de la puerta de admisión. En Sensor1 solo cambió el identificador de versión tras cotejar el contenido. Se respaldaron los archivos sustituidos y se verificaron modos, propiedad y huellas antes de la sustitución. Las entradas nuevas quedaron identificadas por separado para reversión.

Se cuentan 85 entradas por ubicación, incluidas las 72 anteriores, cuatro dependencias, la comprobación de parada, el auditor y siete módulos de coordinación. Las verificaciones de los auxiliares de referencia son adicionales. Se mantienen el programa de 176 400 s, seis perfiles, siete jornadas, 252 semillas, las 28 características y la cuota ya pagada.

## Resultados y límites

- El control de identidad de la versión revisada inicialmente descartaba al propio controlador por buscarlo solo entre sus ancestros. El controlador puede validar su propia invocación exacta con la misma ruta, mandato, PID y marca de inicio. La prueba inicial del hijo apuntó al arnés externo y se rechazó. El banco corregido distingue ambos padres. En ocho casos con procesos de Linux se aceptan solo el propio válido y el descendiente. Se conservan los fallos. Pasaron 32 pruebas de vínculo y 28 de coordinación en aislamiento tras el cambio. No se repitieron la observación pasiva ni la captura.
- Unidad estática cargada, inactiva y sin disparadores ni reinicios automáticos. La entrada real exige solicitud y plantilla, coteja el manifiesto e impide repetir un intento reclamado. No se ha probado una captura por desconexión. Una unidad técnica distinta, bajo el gestor de usuario, sin terminal ni sesión SSH entrante, verificó programa, volúmenes, documentos, integridad, registro y acceso de gestión a cuatro destinos. Codex y observador permanecían activos. No se demuestra continuidad ante un apagado del servidor ni atención humana.
- Cinco verificaciones de equipo, 11 de parada y seis saldos positivos al corte. El margen operativo de srv-dmz fue de 52 886 754 bytes. Actualizar antes de admitir. La persistencia del gestor no valida la guardia. El visor disponible al corte dependía de la laptop. Faltan la consola independiente con acuse humano vinculado, el contrato final, las evidencias de admisión de campo, la exclusión V1 y el preflight efectivo. El horizonte completo de captura solo puede verificarse durante la ejecución y al cierre.

## Reproducción

En un clon del commit de esta entrega, desde la raíz, ejecutar en Linux con Python 3.13 y utilidades GNU.

```bash
cd evidencias/bloque4/c49-servicio-20261214
sha256sum --check --strict SHA256SUMS
python3 -IB revisar.py
```

[Control e inventario](control.json) · [Verificación](revisar.py) · [Manifiesto](SHA256SUMS). El script recalcula los saldos y la huella del inventario de instalación del bastión. Coteja los conteos, las decisiones de identidad y los tiempos registrados. Las fuentes de gestión, las copias previas, los recibos completos, la consulta de reserva y el entorno de terminal quedan privados. Sin ellos no se pueden acreditar de forma independiente las lecturas originales ni la instalación física. El repositorio privado conserva la prueba de procesos y la composición exacta en la carpeta SERVICIO-20261214 del mandato. No se publican identificadores de sesión, direcciones de gestión ni secretos.
