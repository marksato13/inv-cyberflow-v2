# C49 · Preparación del relevo en VM-GESTION

**Bloqueado antes del lanzamiento.** El 14 de diciembre de 2026 a las 18:43:50 de Lima (23:43:50 UTC) comenzó la comprobación administrativa. Duró 12,80 s. La referencia de coordinación es MARK-C49-001/RELEVO-UNICO-20261214. Se mantiene una única autorización condicionada, sin consumo, nuevo ID, programación ni generación. Ningún mensaje compartido equivale a una orden de captura.

[Lecturas](lecturas.json) · [Cálculo](capacidad.py) · [Manifiesto](SHA256SUMS) · [Matriz](../../../docs/MATRIZ-B1-B4-V4A-2026-11-30.md) · [Resultado histórico](../c49-poscierre-20261214/README.md)

## Qué se comprobó

El operador de diagnóstico de VM-GESTION, bajo la identidad de gestión de Mark, comprobó el acceso de escritura a V2 y planificación y consultó la reserva remota. Se verificaron las cinco identidades Linux, los relojes declarados sincronizados, 71 huellas de la instalación previa, el programa, la cuota y los seis montajes. El control de parada terminó con RC 0 y 11 de 11 comprobaciones conformes. En srv-dmz el inventario del árbol de código tiene cero entradas. Los auxiliares administrativos instalados de las dos referencias se verificaron aparte. Los permisos de escritura en Git no autorizan una segunda ejecución.

Se cotejaron la sesión SPAN, los puertos de origen y destino, el enlace a 1 Gbit/s, la NIC de captura en modo promiscuo, el inventario por nombre y VMX de Clientes, el ancla y la actualidad de estadísticas EVE y la legibilidad de los dos registros en cada uno de los dos equipos del auditor. Estas lecturas previas no prueban la integridad longitudinal ni sustituyen el preflight de la ventana efectiva.

La instalación C13 conserva la versión `cfd72009c2083f6b0510b49be4c46d4a685135d0`. El [candidato separado](https://github.com/marksato13/inv-cyberflow-v2/commit/cbd679725c85a368f4e28f5b5ba6522657d9eadd) cuenta con [46 pruebas Linux previas](../c49-poscierre-20261214/linux.json). No se aplicó a la instalación activa en esta intervención. La corrección de vigilancia, el registro de NIC y la atención del aborto deben conciliarse y comprobarse en la versión definitiva antes de lanzar. El primer intento se conserva con RC 4 y dictamen no_aprobada.

## Capacidad proyectada para un nuevo contrato

Bytes disponibles y exigidos por V10 en el instante de medición. La provisión incluye servicios, temporales y drenaje. El margen resta provisión y reserva al libre. En Sensor1 la base anterior al pago y la reserva se conservan. La imagen ya consumió 4 294 971 392 bytes y se descuenta una sola vez. El filesystem de la cuota tenía 4 126 875 648 bytes útiles. La imagen y el montaje quedaron intactos.

| Montaje | Libre | Provisión pendiente | Reserva | Margen |
|---|---:|---:|---:|---:|
| Sensor1 | 103 924 379 648 | 68 661 180 923 | 25 623 970 612 | 9 639 228 113 |
| Bastión datos | 60 522 299 392 | 7 465 527 492 | 15 917 200 000 | 37 139 571 900 |
| Bastión raíz | 2 451 853 312 | 1 346 394 218 | 663 673 242 | 441 785 852 |
| srv-dmz | 25 579 675 648 | 20 548 839 812 | 5 115 935 130 | −85 099 294 |
| DC1 | 34 887 417 856 | 2 469 785 240 | 6 977 483 572 | 25 440 149 044 |
| Clientes | 4 481 044 480 | 2 235 136 042 | 896 208 896 | 1 349 699 542 |

En srv-dmz, el mínimo de libre es el mayor entre el pico más el piso y el redondeo hacia arriba de cinco cuartos del pico. El pico suma 20 258 491 257 de referencia, 268 435 456 de servicios y 21 913 099 de continuidad. La reserva del 20 % crece con la capacidad libre de partida. El mínimo resultante es **25 686 049 765 bytes**. Por ello deben ganarse **106 374 117 bytes** al corte, aunque el saldo con la reserva actual sea de −85 099 294. El objetivo práctico propuesto es disponer de 26 686 049 765 bytes para absorber variaciones, sin convertir el margen adicional en criterio. Se mantuvo el original histórico de 407 711 744 bytes físicos en ese equipo. No se retiraron archivos ni se modificaron discos.

Para el próximo contrato se deberán congelar lecturas vigentes y justificar el crecimiento previo de cada montaje. Entre el corte original de admisión y este diagnóstico bajó el libre en bastión datos y srv-dmz por encima de sus fondos históricos. El presupuesto de la campaña anterior no se puede reutilizar. El análisis de capacidad de un nuevo programa utiliza libre observado y no descuenta el coste de históricos como parte de la futura referencia. La evaluación de consumo no atribuido y las identidades de los montajes siguen siendo obligatorias.

## Operación y próximos controles

El diagnóstico de gestión se solicita de forma explícita. Solo Mark puede pedir una medición desde su asistente. Los dos participantes pueden ver el corte de capacidad. El panel se probó con ambas identidades simuladas a 320, 390 y 1280 píxeles y con la identidad real de Mark por HTTPS. El cálculo del diagnóstico no depende de un modelo. Los mensajes del equipo no reciben acceso a credenciales ni a un intérprete.

Antes de continuar se requiere recuperar espacio, verificar la versión final con respaldos y hashes, realizar el acuse humano independiente para vigilancia y cierre, preparar el contrato común con hash y consumo exclusivo, asegurar la exclusión de V1 y superar el preflight efectivo. Se mantiene el programa de 176 400 s, seis perfiles, siete jornadas, 14 bloques y 252 semillas. El cierre de la campaña, sus 28 características y la cobertura completa quedan sin evaluar. El procedimiento histórico de un solo uso no se reutiliza. No se ejecutan en automático pruebas con tráfico, reintentos, ataques ni entrenamiento.

## Reproducción

Desde la raíz de la rama de esta entrega, con Python 3.10 o posterior y GNU coreutils, sin dependencias Python externas, ejecutar

```bash
cd evidencias/bloque4/c49-relevo-20261214
sha256sum -c SHA256SUMS
python3 -IB capacidad.py
```

Se recalculan los seis montajes y se comparan todos los saldos con el recibo. Solo srvdmz debe aparecer con déficit. Las lecturas provienen de una unidad de diagnóstico bajo demanda, invocada con `systemctl --user start cf-c49-diagnostico.service`. El script de control de parada fue `bash ~/cyberflow-v2/codigo/operacion/comprobar_parado.sh`. Estos comandos de campo corresponden al bastión y no son necesarios para la reproducción pública.

La disponibilidad medida, la parada, el estado del laboratorio, la reserva, las identidades y la instalación son valores cotejados. Su comprobación independiente requiere acceso autorizado a la infraestructura o a los recibos privados. Quedan fuera las credenciales, mensajes y datos de terceros, rutas de administración internas, paquetes y EVE originales. Los hashes acreditan integridad de los objetos identificados y no sustituyen un respaldo.
