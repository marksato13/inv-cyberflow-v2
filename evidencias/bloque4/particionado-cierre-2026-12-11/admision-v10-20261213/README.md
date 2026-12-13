# B4 · Admisión operativa V10 · 13 de diciembre de 2026

**Bloqueado para solicitar autorización de las 49 h.** Corte de espacio a las 07:30:46–07:30:50 y de procesos hasta las 07:32:04, hora de Lima. El presupuesto cabe en los seis montajes bajo los supuestos de V10. El despliegue está cotejado. Falta acreditar la cuota de Sensor1, el fin del doble en Clientes y los recibos de las dos unidades de referencia. La plantilla impide arrancar. No hubo tráfico experimental, otra hora, ampliación ni inicio de las 49 h.

[Decisión](../DECISION.md) · [Matriz B1–B4](../../../../docs/MATRIZ-B1-B4-V4A-2026-11-30.md) · [Reproducción](REPRODUCCION.md) · [Conservación](CUSTODIA.md) · [SHA-256](SHA256SUMS)

## Qué falta para levantar el bloqueo

1. **Sensor1, consola administrativa de cyberflow-sensor.** El intento sin interacción devolvió RC 1 por autenticación de sudo antes de ejecutar el bloque. El directorio y el montaje siguen ausentes en [la última lectura](ultima.json). Con respaldo verificado y sin cierre en curso, ejecutar únicamente [Cuota en Sensor1 de ADMISION.md, versión fijada](https://github.com/marksato13/inv-cyberflow-v2/blob/e5795628d9ac208bf3e6d153adaf4864c8ddc84d/evidencias/bloque4/particionado-cierre-2026-12-11/fases-20261213/ADMISION.md#cuota-en-sensor1-solo-previa-autorización). SHA-256 del bloque LF con salto final `ab2c667d0f96ea4120b13720235fa446513aaf6bab7e8e2218277dd30ac9bfd0`. Si algo ya existe o falla, conservar ese punto sin reintentar. No usar imágenes previas. El administrador conserva los cuatro recibos y sus hashes. Tras cotejarlos, validar como operador la correspondencia de loop, dispositivo, ext4, permisos 0700 del operador, coste físico 4294967296–4294971392 B y útil ≥3376974740 B con [plan_cierre.py](../../../../operacion/plan_cierre.py). Fijar el libre previo y la reserva desde el recibo real de pago, actualizar las otras mediciones, ancla y huella del contrato común antes de admitirlo. Conservar deshabilitada la captura.
2. **Clientes.** Quedó sin `manifiesto-fin.json` por una excepción del observador al leer descriptores. El ajuste conserva el dato desconocido y deja al supervisor terminar. Falta un único caso técnico con el observador corregido, directorio nuevo, sin red y límite anterior de 240 s. Debe constar `incompleta` por `sin_permiso_captura`, RC del hijo −9, fin del tutor en la ventana del arnés, 10 s de estabilidad, cero residuos y parcial íntegro. Sin repetición automática.
3. **DC1 y srv-dmz.** Resolver con cada administrador la retención de la unidad propia hasta recoger el estado de salida. Se pudo crear, leer y detener el doble. Se registró `PermissionError` al intentar recoger el recibo. La operación a verificar es `org.freedesktop.systemd1.Manager.RefUnit` por el bus de sistema para `cf-v2-dns-<id>.service` en DC1 y `cf-v2-ext-<id>.service` en srv-dmz. La interfaz existe en ambos. El registro carece de traza suficiente para atribuir el rechazo a una regla concreta. Si la política impide retener, usar un auxiliar administrativo delimitado a nombre, PID, InvocationID, grupo y señal de la unidad propia que mantenga la referencia mientras guarda el recibo. Evitar privilegios generales. Falta verificar una unidad inocua por equipo con nombre nuevo, mismo límite y señal, registro de salida antes de liberar la referencia y ausencia del grupo. Ninguna prueba de captura es necesaria para esos recibos.

La última comprobación consiste en cotejar la misma huella y reservas en los consumidores instalados, incorporando el pago efectivo y estas evidencias. Mantener los alcances ya satisfechos. La futura continuidad, los conteos reales y C10 durante las 49 h solo podrán medirse bajo una autorización posterior.

## Versión y contrato

[Candidato de campo c1c0e66](https://github.com/marksato13/inv-cyberflow-v2/commit/c1c0e66ecb235834bb5ed88421e62b1bb753df84) · [Corrección 173e2bb](https://github.com/marksato13/inv-cyberflow-v2/commit/173e2bbf0e83fc155a672fe0fae37cb53e66efda) · [Archivos, propietarios, modos, dependencias y respaldos](despliegue.json).

| Equipo | Python | Destinos y dependencias cotejados al final | Versión efectiva |
|---|---|---|---|
| VM-GESTION | 3.13.5 | 10 + 10 | c1c0e66 con lanzador y recibo de 173e2bb |
| Sensor1 | 3.12.3 | 9 + 19 | c1c0e66 |
| Clientes | 3.12.3 | 2 + 4 | c1c0e66. El cambio posterior afecta al arnés de pruebas |
| DC1 | 3.13.5, systemd 257 | 0 + 2 | Programa y lector DNS conservados |
| srv-dmz | 3.12.3, systemd 255 | Sin módulos persistentes de V10 | Unidad transitoria y prueba en carpeta separada |

La [plantilla ensayada](contrato.json) tiene SHA-256 `9bc07557d7d5883ae4edc01f28b6818bef99c0dd2e2771bd0f640dea9f15b332`. Identifica el candidato de las pruebas. La corrección posterior se acota en el manifiesto. El programa de [176400 s](../../../../programas/captura-49h.json) queda fijado en `3fc7b0331f9b0d89ce0ad2c00e305ad944739a262715d5600cda5c186016652c`. El lanzador exige cuota comprobada y autorización expresa, sustituye el ID de la ejecución y fija el SHA del plan resultante. Vigía, referencias y cierre deben usar esa misma copia. En el corte actual `autoriza_captura=false` y `estado_cuota=pendiente`. No sustituir estos vetos a mano.

## Espacio en bytes

[Lecturas iniciales](lecturas.json) · [Presupuesto por fase y partida](presupuesto.json) · [Últimas lecturas](ultima.json) · [Saldos recalculados](saldo.json) · [Fundamento de las provisiones](../fases-20261213/ESCRITORES.md).

| Montaje | Libre inicial | Libre posterior | Pico íntegro | Reserva congelada | Saldo posterior |
|---|---:|---:|---:|---:|---:|
| Sensor1 / |109012643840|111544160256|72956152315|25623970612|12964037329|
| Bastión /srv/cf-datos |62698971136|62698885120|7465527492|15917200000|39316157628|
| Bastión / |2481500160|2480750592|1346394218|663673242|470683132|
| Clientes / |4582330368|4582227968|2235136042|916466074|1430625852|
| DC1 / |35099934720|35091124224|2469785240|7019986944|25601352040|
| srv-dmz / |26136555520|26127552512|20548839812|5227311104|351401596|

El corte de las 02:50:16–19 fija F y R = máximo entre el piso de cada montaje y el 20 % de F redondeado hacia arriba. El saldo posterior resta al libre medido el pico entero y esa R. Se mantiene el fondo completo incluso si ya hubo consumo. El descenso neto de srv-dmz fue 9003008 B y el de la raíz del bastión 749568 B. Ambos caben aun atribuyendo todo el descenso al fondo sin explicar. Mantener los traslados grandes fuera de esas raíces y separar la publicación de cualquier captura. No se propone ampliar los 200 GiB de Sensor1. Los 384 GiB y los presupuestos sustituidos son históricos.

La cuota **aún por pagar** está incluida una vez en el pico. `imagen_pagada` en la plantilla representa el escenario posterior al pago. La verificación de campo del lector sin cuota no acredita ese pago. Tras la preasignación, las provisiones futuras de Sensor1 quedan en 68661180923 B además de R. SQLite, sus auxiliares y las particiones comparten el mismo espacio con concurrencia uno. Las tasas de aviso en MiB/s son 8 para Sensor1, 4 para datos del bastión, 2 para las dos referencias y 1 para Clientes y raíz del bastión. Son umbrales operativos. Los contadores agregados del grupo raíz no distinguen cada servicio. No se descuentan rotaciones esperadas ni se proyecta como máximo una ventana corta.

Al cierre, [el monitor](../../../../operacion/vigilar_cierre_v10.py) comprueba el espacio en ciclos con 20 s de espera. A los 12600 s avisa mediante `intervencion-cierre`. Revisar progreso, espacio, temporales y tiempo pendiente en ese momento. A los 14400 s o ante reserva en riesgo (R más 60 s a la tasa), falta de muestra o dispositivo distinto, suspende el avance. El cierre exige una señal reciente de menos de 60 s. La comprobación entre etapas no termina por sí sola una orden en curso. El operador debe intervenir antes de agotar tiempo o reserva, detener solo el trabajo propio de forma controlada, conservar candado, entradas, registros y parciales, y recalcular antes de continuar.

## Límites del programa

[Protocolo](../../../../docs/PROTOCOLO.md) · [28 características, seis orígenes experimentales y 14 intervalos](esquema.json) · [Plan virtual](../resolucion-20261212/planificacion-49h-sin-red.json) · [Denominadores y exclusiones](../resolucion-20261212/denominadores-brutos-y-contraste.json) · [Alcance técnico y mezcla](../fases-20261213/ADMISION.md).

El cotejo técnico conserva 36181 conexiones y 4097362 paquetes de extremo, con 36178 conexiones y 4097286 eventos por lado en la intersección. Quedan fuera tres conexiones y 76 eventos por lado. Se mantienen guardas, perfiles, jornadas, orden de características y C10. Los contadores de capacidad son 4217968 paquetes del extremo, 8534676 tramas de población del sensor y 120604 eventos en la conexión comparable mayor por lado. Una ausencia, exceso o cierre sin confirmar exige conservar todos los datos y declarar capacidad insuficiente sin aprobación. Estos límites no asignan etiquetas de normalidad ni de anomalía. Los ensayos técnicos y los antecedentes de investigación permanecen separados.
