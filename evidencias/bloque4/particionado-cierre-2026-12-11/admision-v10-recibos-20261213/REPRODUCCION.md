# Reproducción sin máquinas del laboratorio

Git, Python 3.11 o posterior, biblioteca estándar y aserciones activadas. El verificador usa una carpeta temporal escribible y dobles de procesos, transporte, tiempo y systemd. Ejecutar en directorio nuevo y fijar `REV` al SHA completo de la entrega que incluye este documento.

```bash
set -eu
: "${REV:?indicar el commit de la entrega}"
git -c core.autocrlf=false clone --single-branch --branch codex/mark-admision-v10-20261213 --no-checkout https://github.com/marksato13/inv-cyberflow-v2.git revision-recibos
cd revision-recibos
git config core.autocrlf false
git checkout -q --detach "$REV"
test "$(git rev-parse HEAD)" = "$REV"
python3 -B evidencias/bloque4/particionado-cierre-2026-12-11/admision-v10-recibos-20261213/verificar.py
git status --porcelain
```

[Script](verificar.py) · [Regresiones](prueba_retencion.py) · [Manifiesto con rutas desde la raíz](SHA256SUMS) · [Informe](README.md). En Windows usar `python -X utf8 -B`. La prueba en Windows adapta la interpretación de rutas del validador POSIX. En el bastión se ejecutó el validador Linux sin esa adaptación. No ejecutar los programas de campo para reproducir la entrega.

**Resultado esperado.** RC 0 del verificador y árbol limpio. Clientes incompleta esperada, hijo −9 y supervisor 0. Dos recibos con RC 0 y grupo vacío. Seis saldos positivos. Coincidencia de las cinco huellas del contrato técnico y dictamen BLOQUEADO por cuota pendiente. Conservar el SHA histórico del corte anterior para reproducir su propio manifiesto.

## Qué se recalcula

* SHA-256 de cada archivo entregado y de los módulos cotejados. En [Clientes](clientes.json) se recompone el hash de supervisor, el de las 107 líneas en el manifiesto, las 108 del observador, el patrón de ceros del parcial, el original y el inventario. Se comprueban códigos, orden de eventos, señal forzada, estabilidad y ausencia posterior. La lectura desconocida se conserva.
* Para [DC1](dc1.json) y [srv-dmz](srvdmz.json) se reconstruyen los JSON de inicio y fin en la serialización del auxiliar y se comparan con las dos huellas leídas en el equipo. Se contrastan la identidad anterior y la retenida, los códigos, señal, tiempos y grupo. La regresión exige rechazar cambio de instancia, PID, señal, grupo, salida, carga o huella.
* La política de fases reconstruye el presupuesto y la plantilla. El mismo bloque del lanzador materializa el ID técnico. Se comparan byte por byte el plan y las decisiones de control, incluidas las 30 alteraciones de crecimiento o disponibilidad y las cinco decisiones temporales. Se comprueban los recibos contra la guardia de cierre usando copias técnicas. La única manipulación del recibo incompleto ocurre en un directorio temporal.

## Qué se coteja y qué queda privado

Las lecturas de filesystem, señales del kernel, permisos efectivos, procesos, journal, hashes remotos, respaldos y hora del sistema se cotejan contra las proyecciones publicadas. El clon no inspecciona las máquinas ni acredita por sí solo la ejecución física. No se incluye el stderr bruto del transporte, datos de cuentas, políticas sudo, claves, archivos de investigación ni PCAP o EVE. La validación independiente de paquetes y las mediciones originales requiere la [custodia privada](../admision-v10-20261213/CUSTODIA.md). No se simula el pago como evidencia ni se reconstruyen observaciones perdidas.

## Procedencia del campo, sin reejecución

Clientes usó `python3 -IB campo_procesos.py clientes <directorio-nuevo>/doble`, código de [173e2bb](https://github.com/marksato13/inv-cyberflow-v2/commit/173e2bbf0e83fc155a672fe0fae37cb53e66efda) con lector de FD corregido. Se bloqueó la creación de sockets en el árbol del caso con libseccomp. Las referencias usaron `python3 -IB unidad_b1.py <rol>` con los roles dc1 y srvdmz, en entornos técnicos aislados con libsystemd. El auxiliar se instaló con el mecanismo administrativo ya existente en ambos equipos. El registro de las llamadas y límites está en [unidad_b1.py](unidad_b1.py). El bastión usó `python3 -IB ensayar_instalado.py <directorio-operacion> <directorio-nuevo>`. Para la reproducción local el verificador crea el directorio, reconstruye las entradas y llama a la función del arnés con dobles.

Incidencias conservadas en la interpretación. En Windows, el entorno restringido denegó la creación de ficheros dentro del temporal de regresión. La regresión se completó en un temporal escribible. Se adaptó la CLI de rutas POSIX para ese entorno y se respetó el orden de serialización original de las unidades. Estos ajustes no reejecutaron ni modificaron los casos de campo.
