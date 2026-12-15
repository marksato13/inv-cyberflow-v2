# C49 · Capacidad después de la custodia de cachés

**14 de diciembre de 2026, 19:00:24 de Lima, 15 de diciembre 00:00:24 UTC. Capacidad suficiente en el corte administrativo de los seis montajes. La generación sigue bloqueada.** Se conserva la ejecución histórica no_aprobada con RC 4. No hay resultados experimentales nuevos en este informe.

[Entradas](corte-1900.json) · [Reproducción](verificar_corte.py) · [Manifiesto](SHA256SUMS) · [Corte anterior](../c49-relevo-20261214/README.md) · [Matriz](../../../docs/MATRIZ-B1-B4-V4A-2026-11-30.md)

## Resolución del déficit de srv-dmz

Mark autorizó una excepción limitada a dos índices binarios regenerables de APT y 87 paquetes descargados en caché. Se comprobaron el tipo de archivo, la propiedad, los permisos, el número de enlaces, las fechas y la ausencia de uso. Se generó un archivo privado en el bastión con 89 entradas. Se leyeron todos los miembros y se cotejaron los SHA-256 y metadatos con el inventario de origen. Bajo los bloqueos de gestión de paquetes se volvió a cotejar cada entrada, se verificó que no había servicios de actualización activos y se retiraron exclusivamente los archivos identificados. Después se verificó otra vez el archivo privado. El inventario y recibo de retirada privados conservan las rutas completas, bytes, metadatos, hashes y procedencia.

Se recuperaron 172 568 576 bytes físicos, de 25 579 589 632 a 25 752 158 208 libres. El siguiente corte de gestión observó 32 768 bytes menos. Los paquetes instalados, los índices de repositorios, las políticas de actualización, las capturas, los históricos, el journal y los discos no se modificaron por esta intervención. La copia privada ya ocupa espacio en el volumen de datos del bastión, reflejado en el nuevo libre. No se vuelve a sumar al coste futuro.

El pico previsto de srv-dmz permanece en 20 548 839 812 bytes, incluida la continuidad de los servicios. Con una reserva del 20 % del libre inicial redondeada hacia arriba se requieren al menos 25 686 049 765 bytes libres. Se midieron 25 752 125 440 bytes, 66 075 675 por encima del mínimo de libre y 52 860 540 de margen después de la reserva aplicable. **Una regeneración de cachés podría agotar esa holgura.** No se han desactivado procesos para obtener el resultado. Volver a comprobar espacio y crecimiento antes de la admisión. Si no se mantiene capacidad, conservar datos y vetar la generación.

| Montaje | Libre en bytes | Margen tras provisiones y reserva |
|---|---:|---:|
| Sensor1 | 104 317 583 360 | 10 032 431 825 |
| Bastión datos | 60 326 510 592 | 36 943 783 100 |
| Bastión raíz | 2 451 795 968 | 441 728 508 |
| srv-dmz | 25 752 125 440 | 52 860 540 |
| DC1 | 34 886 868 992 | 25 439 709 953 |
| Clientes | 4 480 999 424 | 1 349 663 497 |

Se descontó una sola vez el pago de la cuota de Sensor1. Se conservaron la base previa al pago, la reserva y los 4 126 875 648 bytes útiles cotejados. Se conservan los presupuestos anteriores como históricos.

## Alcance administrativo

La unidad de gestión de Mark informó parada RC 0 con 11 controles conformes, cinco equipos con reloj sincronizado, 71 huellas de la instalación C13 y verificación de los auxiliares de referencias. La sesión privada del modelo emitió un acuse técnico de lectura del mandato. En su entorno aislado no pudo verificar autónomamente el acceso a SSH, al bus de servicios o a la configuración local de GitHub CLI. La comprobación efectiva se efectuó con los accesos de gestión de la estación y el bastión. Se conservan separados el acuse técnico y la atención humana.

La consulta de permisos de las referencias fue conforme para seis operaciones en DC1 y tres en srv-dmz. No se ejecutaron capturas para comprobarlas. La consulta sin escritura a Sensor1 a las 19:03:30 de Lima dio RC 1 y cobertura V1 falsa para la ventana prospectiva completa con sus márgenes. Se conservó el archivo. La exclusión se debe vincular a la ventana efectiva antes de iniciar cualquier generación.

El candidato cbd679725c85a368f4e28f5b5ba6522657d9eadd se comprobó por separado con 120 pruebas offline en Linux, incluidos los casos de contención y rechazo. La versión de campo medida continúa en cfd72009c2083f6b0510b49be4c46d4a685135d0. La revisión de código, la guardia humana independiente, el vínculo exclusivo del permiso, el contrato final, la exclusión y el preflight de la ventana son condiciones de lanzamiento distintas de la capacidad.

La matriz cambia con cada corte. Para verificar los cinco hashes históricos, incluida la matriz de las 18:43, usar el [commit del corte anterior](https://github.com/marksato13/inv-cyberflow-v2/commit/f9ef956ab13965d6c692f7e6ab44b345392de9dc). El manifiesto de esta entrega corresponde a la nueva matriz.

## Recalcular sin conexión al laboratorio

Desde esta carpeta con Python 3.10 o posterior y GNU coreutils

```bash
sha256sum -c SHA256SUMS
python3 -IB verificar_corte.py
```

Se recalculan la recuperación física, los márgenes y el déficit cero en seis montajes. Se cotejan el orden temporal, las cantidades de archivos y los resultados consignados. La prueba no reproduce la adquisición, el estado remoto de los permisos, los ensayos ni la custodia. La recuperación miembro por miembro requiere acceso privado al respaldo, al inventario y a sus recibos. No se publican paquetes, datos personales, credenciales ni originales de investigación.
