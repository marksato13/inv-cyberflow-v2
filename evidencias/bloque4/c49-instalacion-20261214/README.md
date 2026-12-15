# C49 · Instalación del poscierre y comprobaciones sin generación

**14 de diciembre de 2026, Lima. Bloqueado para lanzamiento.** La corrección de poscierre está instalada. El mandato de ejecución única queda sin consumir en este corte. El [rechazo anterior](https://github.com/marksato13/inv-cyberflow-v2/blob/9ad6d3c3b7c784995284b74fe45e94d4f57bfed4/evidencias/bloque4/c49-poscierre-20261214/README.md) se conserva con RC 4. La [capacidad anterior](https://github.com/marksato13/inv-cyberflow-v2/blob/cc0a6051de9bf2e1c752eeca3945ad616f514ca5/evidencias/bloque4/c49-capacidad-20261214/README.md) conserva sus propios resultados y su matriz.

[Entradas y huellas](instalacion-cbd.json) · [Reproducción](revisar_instalacion.py) · [Manifiesto](SHA256SUMS) · [Matriz](../../../docs/MATRIZ-B1-B4-V4A-2026-11-30.md)

## Qué cambió

Se verificó la parada y la reserva de gestión antes de preparar e instalar el [código de poscierre](https://github.com/marksato13/inv-cyberflow-v2/commit/cbd679725c85a368f4e28f5b5ba6522657d9eadd). Entre las 19:11:07 y 19:11:43 se respaldaron los archivos existentes, se compilaron o revisaron sintácticamente los reemplazos, se verificaron los metadatos y hashes y se instaló primero Sensor1 y luego el bastión. En cada equipo se contrastó la versión después de la sustitución y se probaron las importaciones instaladas. Los recibos privados contienen UID, GID, modos y rutas de reversión. La proyección incluye la igualdad de la identidad y el modo, el respaldo y el hash por archivo. Para el módulo nuevo no había original.

| Equipo | Cambio | Entradas cotejadas en el diagnóstico |
|---|---|---:|
| Sensor1 | Archivador con muestras de NIC y versión | 35 |
| Bastión | Presupuesto, vigía, atención de aborto, lanzador, cierre y versión | 29 |
| Clientes | Sin cambio | 6 |
| DC1 | Sin cambio y auxiliar cotejado por separado | 2 |
| srv-dmz | Sin cambio y auxiliar cotejado por separado | 0 |

Las 72 entradas cuentan un archivo por equipo. Las cuatro dependencias adicionales cargadas por el vigía se comprobaron contra el commit por separado. Los dos auxiliares de referencia tampoco se suman al denominador de 72. Se respaldó y actualizó el inventario de gestión. El diagnóstico de las 19:12 devolvió RC 0, parada 11/11, cuota comprobada, relojes sincronizados y seis montajes sin déficit. Se cotejó el acceso de lectura a cuatro fuentes de pfSense. En HV-DATA un filtro de nombre estricto dio cero. Se concilió la misma salida por hash con la regla histórica del prefijo de nombre y la ruta VMX. Hubo una sola coincidencia. La lectura administrativa de SPAN observó la sesión y el enlace a 1 Gbit/s. Queda el preflight correspondiente al intervalo real.

## Presupuesto y ensayos técnicos

A las 19:14:21 la [plantilla técnica V10](https://github.com/marksato13/inv-cyberflow-v2/blob/cbd679725c85a368f4e28f5b5ba6522657d9eadd/evidencias/bloque4/particionado-cierre-2026-12-11/admision-v10-20261213/contrato_campo.py) quedó con permiso falso e identificador sin asignar. El compilador usó la base previa al pago en Sensor1, el pago cotejado una sola vez, las medidas actuales en los otros montajes y los bloques ya asignados a las fuentes existentes. El margen presupuestado de srv-dmz fue 52 985 058 bytes. La evaluación viva conservó el fondo, el consumo no atribuido y el umbral de cada montaje. Los importes de esa evaluación y la foto inicial pertenecen a instantes diferentes.

El ciclo instalado registró primero los cuatro remotos y luego los dos montajes del bastión. Las edades de origen respecto de un único instante de evaluación estuvieron entre 0,006806 y 1,107883 s. Se mantiene el rango de 0 a 60 s inclusive. La lectura de Sensor1 devolvió cinco contadores, conservó las ausencias ante una fuente inexistente y dejó extremos monotónicos. Esto acredita el mecanismo de lectura. La cobertura, continuidad, pérdidas y comparaciones de toda la campaña requieren observaciones durante la ejecución.

Se conservaron dos fallos de importación en la preparación del banco aislado, por ausencia de control_temporal_c10 y luego regla_temporal_prospectiva en la copia. El código instalado ya contenía ambas dependencias. Se inventariaron las importaciones reales y se cotejaron contra Git. Se probaron cinco casos con bytes leídos de la instalación, SSH simulado, directorio efímero y cierre técnico en una sesión sin terminal. Los cinco pasaron con RC del banco 0. En el aborto confirmado se espera RC 4 del cierre, rechazo y candado conservado. La protección cubre al vigía vivo con confirmación de drenaje. Un vigía muerto, manifiesto ausente, pérdida de confirmación o recibo incompleto exige intervención sin repetir el cierre.

## Reproducción

Desde esta carpeta, con Linux, Python 3.13, Bash, Git y GNU coreutils, para recalcular sin equipos de campo

```bash
sha256sum -c SHA256SUMS
python3 -IB revisar_instalacion.py
```

Para incluir el cotejo de los archivos de código en el commit instalado y las cinco pruebas de [poscierre](https://github.com/marksato13/inv-cyberflow-v2/blob/cbd679725c85a368f4e28f5b5ba6522657d9eadd/tests/test_poscierre_c49.py), desde la misma carpeta

```bash
dir=$(mktemp -d)
git clone --no-checkout --filter=blob:none https://github.com/marksato13/inv-cyberflow-v2.git "$dir/codigo"
git -C "$dir/codigo" sparse-checkout set operacion captura tests programas evidencias/bloque4/particionado-cierre-2026-12-11/admision-v10-cuota-20261213
git -C "$dir/codigo" checkout --detach cbd679725c85a368f4e28f5b5ba6522657d9eadd
python3 -IB revisar_instalacion.py "$dir/codigo"
cd "$dir/codigo"
PYTHONPATH=tests python3 -B -m unittest -v \
  test_poscierre_c49.Casos.test_vigia_cierra_en_sesion_sin_terminal \
  test_poscierre_c49.Casos.test_perdida_de_canal_conserva_consultas \
  test_poscierre_c49.Casos.test_no_repetir_si_falta_recibo \
  test_poscierre_c49.Casos.test_nic_incompleta_sin_imputar_cero \
  test_poscierre_c49.Casos.test_limites_y_no_finitos
```

Se recalculan saldos, reserva, orden y edades. Se cotejan la composición del inventario, tipos de resultado, hashes, cambios de modo y consistencia de los recibos proyectados. La observación real de equipos, consola, permisos, recuperación privada, originales de investigación y comprobación independiente de los recibos íntegros requieren acceso restringido. Los hashes publicados no sustituyen esos originales.

## Pendiente al corte

La persona responsable confirmó guardia y cierre hasta relevo registrado, con respuesta cotejada en consola independiente. La estación debe vincular esa constatación al ID real únicamente con consola y latido vigentes. El control de uso único y su coordinador siguen en verificación técnica. Faltan acreditar su integración, el contrato real común, la exclusión V1 y el preflight de arranque y de la ventana efectiva. No se asignó otro ID ni se inició tráfico experimental. No hay resultados nuevos de investigación.
