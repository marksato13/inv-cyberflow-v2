# Verificación independiente de la admisión

## Desde GitHub

Usar Git y Python 3.11 o posterior con biblioteca estándar y aserciones activas. Tomar el SHA completo del commit de publicación del que se está leyendo este documento. Ejecutar en un directorio nuevo, fuera de una captura. Ejemplo en Bash, con ese SHA en `REV`.

```bash
set -eu
: "${REV:?falta el SHA de la entrega}"
git -c core.autocrlf=false clone --no-checkout --single-branch --branch codex/mark-admision-v10-20261213 https://github.com/marksato13/inv-cyberflow-v2.git v10-lectura
cd v10-lectura
git config core.autocrlf false
git checkout -q --detach "$REV"
test "$(git rev-parse HEAD)" = "$REV"
D=evidencias/bloque4/particionado-cierre-2026-12-11/admision-v10-20261213
python3 -B "$D/verificar.py"
git status --porcelain
```

[Verificador](verificar.py) · [Manifiesto de rutas desde la raíz](SHA256SUMS). Se espera código 0, seis saldos positivos, 24 controles negativos más reserva y tasa por montaje, veto de la plantilla, conservación de los parciales, cinco retiradas, 9219 entradas y `Dictamen reproducido: BLOQUEADO`. El árbol al final debe estar limpio. El código de éxito indica que se reprodujeron los resultados registrados. En Windows usar `python` y una ruta corta. Para un clon parcial incluir todos los directorios referenciados por SHA256SUMS.

* [contrato_campo.py](contrato_campo.py) recompone desde [lecturas.json](lecturas.json) el contrato, el presupuesto y [casos.json](casos.json). Usa el mismo código de cálculo y evaluación. [saldo.py](saldo.py) conserva las reservas congeladas y aplica el último libre. Comparación byte por byte, sin `--crear`.
* Se recalculan también la lista de características desde el AST del extractor, el calendario y la población del programa, la evaluación del lector de los seis montajes con la última época del lote como reloj de reproducción, las negativas de reserva y velocidad, las decisiones de tiempo, los hashes de originales y parciales técnicos de contenido conocido, los totales de inventario y la presencia o falta de recibos. Se ejecuta solo la validación Python extraída del lanzador. [Regresiones](regresion_incidentes.py) usa dobles de /proc y bus del sistema.
* Los tiempos del kernel, el libre, las lecturas de la instalación, el efecto de sudo, las señales, el journal, la salida ausente y los respaldos se cotejan contra registros. El clon no vuelve a medir máquinas. Los históricos tienen su propia versión, en particular [la reproducción de fases en e579562](https://github.com/marksato13/inv-cyberflow-v2/blob/e5795628d9ac208bf3e6d153adaf4864c8ddc84d/evidencias/bloque4/particionado-cierre-2026-12-11/fases-20261213/REPRODUCCION.md). Usar ese commit para aquellos manifiestos.
* Verificación opcional de [releases](retiros.json) con GitHub CLI y conectividad autorizada, `python3 -B "$D/comprobar_releases.py" --descargar`, o pasar un directorio de descargas existentes en lugar de la opción. Cinco líneas con huella y cantidad, 1970 archivos. No extrae ni ejecuta contenido. Los límites de los originales protegidos se detallan en [custodia](CUSTODIA.md).

## Evidencia de campo conservada

[Inicio, aceptación previa, versiones de arnés, lecturas y control final](ultima.json) · [Parada y restos](rastros.json). Cada caso técnico se limitó antes del inicio a 240 s y el escritor doble a 1 MiB. Sin interfaces de captura ni sockets experimentales. Los casos independientes usaron carpetas nuevas. Las mediciones de CPU o disco ajenas no se contabilizan como resultados científicos. Estos comandos documentan el intento ya consumido. No forman parte de la reproducción offline.

| Equipo | Invocación del proceso técnico | Esperado y observado |
|---|---|---|
| Sensor1 | `python3 -IB campo_procesos.py sensor1 <carpeta>/doble` | [192 muestras](sensor1.json). Se esperaba incompleta. Pulso único, canal vencido, TERM a 150,230 s, KILL a 180,230 s y RC −9 recuperado. Tutor RC 1. Parcial 741376 B, estable 10 s. Fin a 191,052 s. Control satisfecho |
| Clientes | `python3 -IB campo_procesos.py clientes <carpeta>/doble` | [106 muestras](clientes.json). P1 es un doble sin red. Vencimiento a 90,045 s y terminación forzada registrada a 105,049 s. El observador falló con PermissionError al leer /proc/PID/fd e interrumpió la recogida. RC 1 corresponde al observador. RC del hijo desconocido, falta manifiesto. PIDs ausentes, fuser sin uso visible y parcial de 430080 B estable 10 s |
| DC1 | `python3 -IB campo_unidad.py dc1` | [Unidad y journal](dc1.json). PID 61718, señal 15, límite de unidad 73498402 B. Fin de observación en 3,130 s, falta RC |
| srv-dmz | `python3 -IB campo_unidad.py srvdmz` | [Unidad y journal](srvdmz.json). PID 119573, señal 2, límite de unidad 20258491257 B. Fin de observación en 3,130 s, falta RC |
| Bastión | `python3 -IB campo_contrato.py bastion` | [Contrato medido](contrato-bastion.json). Las seis lecturas de espacio cumplen en el alcance del lector. Coinciden las reservas y se rechazaron 18 alteraciones inyectadas, SHA incorrecto y pérdida de canal. Se mantiene sin confirmar la parada simulada |
| Sensor1 | `python3 -IB campo_contrato.py sensor1` | [Control instalado](contrato-sensor1.json). Dos candados y cotejo concurrente RC 75, parcial intacto. Rechazó SHA incorrecto y el montaje ausente. La cuota quedó pendiente |

Los valores de aceptación e inicio corresponden a los cuatro casos de procesos. El código exacto del [observador inicial](https://github.com/marksato13/inv-cyberflow-v2/blob/c1c0e66ecb235834bb5ed88421e62b1bb753df84/evidencias/bloque4/particionado-cierre-2026-12-11/admision-v10-20261213/campo_procesos.py), el [arnés de unidades](campo_unidad.py) y el [lector inicial de recibos](https://github.com/marksato13/inv-cyberflow-v2/blob/c1c0e66ecb235834bb5ed88421e62b1bb753df84/operacion/recibo_unidad_v10.py) se distinguen del [observador corregido](campo_procesos.py) y del [lector corregido](../../../../operacion/recibo_unidad_v10.py). Se conserva FD desconocido ante denegación y se exige legibilidad durante la estabilidad final. Si falla la retención, el lector corregido solo intenta la parada de seguridad si coinciden unidad, identidad, PID y grupo. Mantiene el fallo. Las correcciones se probaron con dobles. No se repitieron los intentos.

Las unidades técnicas usaron el UID del operador, red privada, sin privilegios nuevos, tope de 180000 s, parada de 15 s y un doble que duerme hasta 50 s. En ambos casos coinciden InvocationID, READY, PID y señal, y la unidad quedó inactiva y descargada sin grupo ni PID. El resultado de la orden `done` y los ceros de una unidad `not-found` no prueban la salida del proceso. Se exige conservar `LoadState=loaded`, `ActiveState=inactive`, `Result=success`, `MainPID=0`, `ExecMainPID` igual al inicial, `ExecMainCode=1` y `ExecMainStatus=0`.

Los contadores de escritura disponibles del cgroup raíz aumentaron 1305600000 B durante las muestras de Sensor1 y 6307840 B en Clientes. En esas series el libre bajó 635473920 B y 462848 B. Incluyen otras escrituras y dispositivos. No hay desglose retrospectivo por daemon ni serie de un segundo en los seis montajes a la vez. El presupuesto conserva íntegros los fondos de servicio y verifica crecimiento no atribuido, sin usar estas diferencias para reducirlos. En el barrido final no se observaron procesos o FD propios de los ensayos. Veintitrés directorios de FD de procesos sin marca técnica resultaron restringidos. Ningún PID o grupo identificado sigue presente. Ambos parciales mantienen su hash. La lectura administrativa se recuperó por la ruta interna después de un timeout y un rechazo en la dirección directa de Tailscale. No se cambiaron políticas de acceso.

## Instalación y reversión

El [manifiesto](despliegue.json) separa la versión anterior, el cambio coordinado y el ajuste del bastión. Se compararon las dependencias, se respaldaron los tres equipos antes de reemplazar, se conservaron UID, GID y modo de los destinos existentes y se verificaron hashes e importaciones. Los ficheros nuevos se distinguen por `antes=null`. La última lectura cotejó 56 pares equipo/archivo. No se modificó el auditor ni se volvió a evaluar EVE.

La instalación está bajo `~/cyberflow-v2/codigo`. Los respaldos están bajo `~/cyberflow-v2/revisiones` en Sensor1 y Clientes y `/srv/cf-datos/revisiones` en el bastión. Para revertir, detener el avance, verificar ausencia de trabajos y cotejar las huellas vigentes. Restaurar primero los dos basenames del bastión desde `V10-173e2bbf0e83`, verificando `ajuste.archivos.antes`. Después cotejar `V10-c1c0e66ecb23/plan.json` por `hash_plan` y aplicar las copias de `anterior/<ruta>` conservando metadatos y verificando `antes`. Si antes estaba ausente, custodiar el fichero nuevo fuera del árbol activo. No sobrescribir una divergencia ni tocar resultados, originales, servicios o respaldos.
