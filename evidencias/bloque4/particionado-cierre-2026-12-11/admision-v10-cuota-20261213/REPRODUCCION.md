# Reproducción pública de la admisión con cuota

Git, Python 3.11 o posterior y biblioteca estándar. Utilizar aserciones activadas y un directorio temporal escribible. Desde una máquina sin acceso al laboratorio es posible recalcular el dictamen. Fijar `REV` al SHA completo de la entrega de cuota. No ejecutar los bloques administrativos históricos.

```bash
set -eu
: "${REV:?indicar commit de la entrega de cuota}"
git -c core.autocrlf=false clone --single-branch --branch codex/mark-admision-v10-20261213 --no-checkout https://github.com/marksato13/inv-cyberflow-v2.git admision-pagada
cd admision-pagada
git config core.autocrlf false
git checkout -q --detach "$REV"
test "$(git rev-parse HEAD)" = "$REV"
D=evidencias/bloque4/particionado-cierre-2026-12-11/admision-v10-cuota-20261213
python3 -B "$D/conciliar.py"
python3 -B "$D/verificar.py"
git status --porcelain
```

En Windows usar `python -X utf8 -B`. En Git para Windows activar `core.longpaths=true` si hace falta. Resultado esperado RC 0, árbol limpio, hashes del [manifiesto](SHA256SUMS) correctos, nueve alteraciones rechazadas y los saldos del [informe](README.md). La última línea indica preparación para solicitar autorización con `autoriza_captura=false`.

## Recalculado

1. [conciliar.py](conciliar.py) verifica el bloque administrativo fijado y las huellas de los cuatro recibos, comprueba las identidades del dispositivo y del archivo, y calcula el pago a partir de los sectores asignados. Se validan los permisos, espacio útil y aislamiento registrados. Reconstruye las [partidas](partidas.json), el [presupuesto neto](presupuesto.json) y el [contrato](contrato.json) con la política de fases instalada. Se comparan por bytes con las salidas. El código usa el valor real de F previo del recibo y el libre medido después para funciones distintas.
2. [vincular.py](vincular.py) extrae del lanzador exclusivamente el veto y la transformación de ID en Python. No ejecuta la shell operativa. Comprueba la huella materializada, las reservas de referencia y las decisiones con el código de los lectores y con la fotografía tomada en el laboratorio. La red y el reloj se sustituyen para el ensayo reproducible. No se crean montajes ni se ejecutan órdenes SSH.
3. [verificar.py](verificar.py) contrasta las entradas con los módulos y las evidencias de campo. Altera en memoria importe, ruta de respaldo, desplazamiento, modo, inodo, capacidad útil, recibo y número de enlaces. También rechaza un doble cargo de la imagen en temporales. Recalcula la decisión real del monitor con las seis lecturas registradas y los saldos finales sin descontar consumos inciertos.

## Cotejado y límites

[Lecturas físicas](lecturas.json) · [Copia de recibos](recibos.json) · [Bastión](bastion.json) · [Sensor1](sensor1.json) · [Monitor](monitor.json). La verificación física en Sensor1 ejecutó el lector instalado `plan_cierre.py` con el plan materializado, `--sha256` y `--comprobar-montaje` y el lector `fases_v2.py` con la huella del programa. Se usaron también stat, statvfs, findmnt, los datos del loop en sysfs y cotejo de hashes por equipo. La vuelta final del monitor conservó su transporte de administración y sus mediciones. El verificador público no reabre los equipos. Los hashes son controles de integridad, no firmas de un tercero.

Para repetir la revisión de los intentos anteriores se conserva el [commit de recibos sin cuota](https://github.com/marksato13/inv-cyberflow-v2/commit/2180ffb2aa75c9eb72c9312d6562252d7fbdad87) y para la [admisión inicial](https://github.com/marksato13/inv-cyberflow-v2/commit/2b1899c3cabc1e0049da180ce765c2a15d2e339e) su propio manifiesto. Sus matrices y dictámenes son históricos. Los originales PCAP y EVE, la custodia y las copias de root permanecen privados. El contenido de los recibos de cuota publicado corresponde a la copia controlada. La comprobación de procedencia física, las trazas y las observaciones de investigación requiere acceso al [archivo privado](../admision-v10-20261213/CUSTODIA.md) o al equipo correspondiente. No se infiere cobertura futura del resultado técnico.
