# Admisión operativa V10 · 13 de diciembre de 2026

**Preparado para solicitar autorización de las 49 h.** Corte de las 09:42:40 de Lima. La cuota de Sensor1 quedó verificada, los seis montajes conservan reserva y los cinco componentes aceptaron la misma huella técnica. Sin pendientes de preparación en este corte. El inicio sigue deshabilitado mediante `autoriza_captura=false`. No se generó tráfico experimental ni se inició otra hora o la captura de 49 h.

[Dictamen](../DECISION.md) · [Matriz B1–B4](../../../../docs/MATRIZ-B1-B4-V4A-2026-11-30.md) · [Reproducción](REPRODUCCION.md) · [Manifiesto SHA-256](SHA256SUMS).

## Pago y estado físico de Sensor1

El administrador ejecutó una vez el bloque fijado en [ADMISION.md](https://github.com/marksato13/inv-cyberflow-v2/blob/e5795628d9ac208bf3e6d153adaf4864c8ddc84d/evidencias/bloque4/particionado-cierre-2026-12-11/fases-20261213/ADMISION.md#cuota-en-sensor1-solo-previa-autorización). **No volver a ejecutarlo.** El archivo y el montaje existen. No se modificó el disco virtual de 200 GiB. La propuesta de 384 GiB queda histórica.

[Recibos de pago, disponible, montaje y loop](recibos.json) · [Lecturas independientes, permisos y versiones](lecturas.json) · [Validación de cierre en Sensor1](sensor1.json).

| Comprobación | Resultado |
|---|---|
| Integridad | Cuatro hashes concordantes. SHA-256 del bloque `ab2c667d0f96ea4120b13720235fa446513aaf6bab7e8e2218277dd30ac9bfd0` |
| Imagen | `/var/lib/cyberflow-b4-cuota-v10/cierre.img`, 4294967296 B lógicos. 8388616 sectores asignados de 512 B, coste físico 4294971392 B |
| Identidad | Dispositivo de respaldo 64512, inodo 3541789 y un enlace. `/dev/loop0`, dispositivo 1792, desplazamiento 0, 8388608 sectores lógicos. El archivo de respaldo de sysfs coincide |
| Montaje | `/var/lib/cyberflow-b4-cuota-v10/auxiliares`, ext4, rw, nodev, nosuid, noexec. Propietario y grupo del operador, 0700, escritura y acceso comprobados. Imagen de root, 0600 |
| Espacio de auxiliares | 4143677440 B de filesystem, 4126875648 B útiles. Mínimo contractual 3376974740 B. Margen útil 749900908 B |
| Cierre | Dos candados disponibles. En Sensor1, comprobación de montaje con la huella materializada y validación de fases, ambas RC 0. Se mantiene el rechazo de concurrencia RC 75 ya demostrado |

Los recibos se copiaron a las 09:36:42 bajo la cuenta del operador tras la creación administrativa. El verificador cotejó el contenido de la copia, los tamaños y los metadatos de los originales de root, además de las propiedades del dispositivo consultadas independientemente. No se escribió en la imagen para probar capacidad. El montaje se verificó en el sistema activo. No se presupone persistencia tras reinicio. Si desaparece, el arranque debe quedar bloqueado hasta comprobar identidad y estado. No recrear ni formatear la imagen.

## Presupuesto por montaje

[Partidas y fases brutas](partidas.json) · [Provisiones netas por fase](presupuesto.json) · [Lectura final del monitor](monitor.json). Todas las cifras en bytes. Se congeló el libre de los otros cinco montajes entre las 09:38:58 y las 09:39:01. Sensor1 conserva el libre previo al pago consignado por el administrador. La reserva es el mayor entre el piso por montaje y el 20 % del libre base redondeado hacia arriba.

| Montaje | Libre base | Libre final | Crecimiento aún provisionado | Reserva | Saldo final |
|---|---:|---:|---:|---:|---:|
| Sensor1 / |111474274304|107173486592|68661180923|25623970612|12888335057|
| Bastión /srv/cf-datos |62698627072|62698536960|7465527492|15917200000|39315809468|
| Bastión / |2480406528|2480398336|1346394218|663673242|470330876|
| Clientes / |4581548032|4581531648|2235136042|916309607|1430085999|
| DC1 / |35087036416|35086905344|2469785240|7017407284|25599712820|
| srv-dmz / |26127122432|26127101952|20548839812|5225424487|352837653|

El pico bruto de Sensor1 es 72956152315 B. Se restan 4294971392 B ya asignados. Los 68661180923 B restantes y la reserva se comparan con el libre posterior. SQLite, particiones y auxiliares comparten esa cuota con concurrencia uno. La diferencia entre el libre previo menos la imagen y el libre inmediatamente posterior fue 12288 B. Al congelar las lecturas fue 5087232 B. No se atribuye toda la diferencia a la imagen. El saldo final conserva íntegras las provisiones restantes, incluso si ya hubo consumo de otros servicios. Las fotografías inicial y final no son una serie continua de tasas.

Las holguras menores corresponden a srv-dmz y a la raíz del bastión. Conservar los artefactos voluminosos fuera de esas raíces y separar transferencias y publicación de una captura activa. Mantener los límites de tasa, reserva y crecimiento sin atribuir de V10. Ante exceso se conserva la evidencia y se declara capacidad insuficiente, sin modificar etiquetas, intervalos o denominadores.

## Contrato y controles instalados

[Contrato de admisión](contrato.json) con SHA-256 `0d3fc3eb3e91f85d5e9a1a23e8084407d48fcc8e5c2d6bd26b729fd9ee036123`. El archivo incorpora el recibo, su coste, el libre previo, la reserva y el vínculo con las mediciones. El [plan materializado](presupuesto-plan.json) incluye la huella de la fuente y sustituye el marcador de ID por `V2-TECNICA-CUOTA-20261213T143900Z`, identificador técnico sin ejecución experimental asociada. Por eso cambia su hash.

El lanzador, el vigía, el vigilante de referencias, el lector del plan de cierre y el monitor coincidieron en `0f9bdc67c7adedf018aae668fce05a1271ad19612367842b8e81e2311eaa8fa4`. [Recibo de VM-GESTION](bastion.json) · [Recibo de Sensor1](sensor1.json). Copias técnicas bajo `revisiones/CUOTA-V10-0d3fc3eb3e91` en el volumen de datos del bastión y en el árbol del operador de Sensor1.

Se ejecutaron solo los bloques Python de veto y materialización del lanzador. El veto funcionó. El vigía se alimentó con la fotografía de los seis montajes, sin crédito por datos futuros, y las referencias compararon sus reservas con las de la política. Se conservó el ancla EVE del antecedente sin otra inspección. El monitor realizó además una vuelta con su lector real de espacio y dispositivos y el mismo SHA, en 2,795 s, RC 0, latido presente y sin alerta. La espera posterior se sustituyó por una marca de finalización tras esa única vuelta. El candado de transferencia quedó libre. No se dejó una vigilancia en ejecución.

Se conservan [el comprobante del corte anterior](../CLON-RECIBOS-V10.md), [los casos de parada y vigilancia](../admision-v10-recibos-20261213/controles.json) y los recibos de [Clientes](../admision-v10-recibos-20261213/clientes.json), [DC1](../admision-v10-recibos-20261213/dc1.json) y [srv-dmz](../admision-v10-recibos-20261213/srvdmz.json). La ejecución técnica de Clientes terminó incompleta como estaba previsto, hijo −9 y supervisor 0. Ambas unidades mantuvieron código 0, identidad y grupo vacío antes de liberar la referencia. Los fallos anteriores se conservan en sus cortes originales. No se repitieron esos casos.

## Alcance posterior

Una eventual autorización requiere un ID propio y la huella de su plan efectivo. El operador debe comprobar de nuevo las condiciones de arranque vigentes, montaje, espacio y candados. El cierre mantiene la [atención de guardia documentada](../admision-v10-recibos-20261213/README.md#atención-del-cierre) con consola independiente, vigilancia del latido, acuse del aviso a las 3 h 30 min y relevo explícito. Ante riesgo de reserva, pérdida de medición o cuatro horas se impide el avance. El monitor no termina por sí solo un paso activo. El operador debe contener el proceso propio identificado antes de agotar tiempo o reserva y conservar parciales.

[Protocolo](../../../../docs/PROTOCOLO.md) · [Programa de 176400 s](../../../../programas/captura-49h.json) · [Seis orígenes, 14 intervalos y 28 características](../admision-v10-20261213/esquema.json) · [Población y planificación](../resolucion-20261212/planificacion-49h-sin-red.json) · [Denominadores y exclusiones](../resolucion-20261212/denominadores-brutos-y-contraste.json). Las pruebas de capacidad conservan su naturaleza técnica. Cobertura longitudinal, rotaciones, C10 de la futura ejecución, volumen real, cierres y calidad científica solo podrán evaluarse durante esa ejecución y al finalizarla.
