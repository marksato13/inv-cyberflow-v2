# Intervención necesaria antes de solicitar autorización

**Pendiente, sin ejecución ni ampliación.** V10 es un candidato de repositorio. Sigue vigente el [inventario instalado anterior](../resolucion-20261212/despliegue-candidato.json). Los permisos de operación de una versión anterior no demuestran permiso sobre unidades nuevas. No se han cambiado reglas de sudo, discos, rotaciones, procesos ajenos, montajes ni código instalado.

## Programa y alcance defendible

La política solo admite [captura-49h.json](../../../../programas/captura-49h.json) con SHA-256 `3fc7b0331f9b0d89ce0ad2c00e305ad944739a262715d5600cda5c186016652c` y duración de 176400 s. El [plan virtual](../resolucion-20261212/planificacion-49h-sin-red.json) inyectó éxito y latencia cero. El [contraste r2](../resolucion-20261212/denominadores-brutos-y-contraste.json) cubre 36181 conexiones, 4097362 paquetes de extremo y 8194724 de Sensor1. Se conservan 36178 conexiones y 4097286 eventos por lado en la intersección y los tres y 76 fuera de ella. La guarda sigue en dos segundos.

La [mezcla por separado](../capacidad-20261212/mezcla-linux/entradas.json) ejercitó 24685 intercambios DNS, dos cortes, 600 retransmisiones y una partición grande. Aporta una unidad concreta de desviación respecto del modelo TCP ideal. Como señales de revisión se usa el volumen modelado más **una** mezcla de este tamaño, sin sumar su fondo al contador de población. Son límites de planificación prospectiva para apartarse del escenario, sin atribuir a la suma una medición conjunta.

| Contador | Derivación | Umbral |
|---|---|---:|
| Paquetes del extremo |4097362 + 120606|4217968|
| Tramas en población del sensor |8194724 + 359952 − 2 × 10000 de fondo|8534676|
| Mayor conexión por lado en el intervalo comparable |Eventos sobre la conexión grande en la [mezcla con guarda](../capacidad-20261212/mezcla-linux/comparar_extremo-disco.json)|120604|

La [validación de alcance](../../../../operacion/fases_v2.py) rechaza entrada ajena, cero, falta de contadores, exceso y fin no confirmado. Una señal de revisión deja la ejecución fuera de la capacidad respaldada y sin aprobación. No modifica criterios científicos ni descuenta paquetes. La dimensión por conexión se conoce al comparar y no constituye una protección previa de RAM. Los límites durante el recorrido siguen siendo cuota, espacio, exclusión, tiempo y memoria. Si no termina, no se recorta la partición. Conservar entradas, registros, motivo, restos y todos los denominadores disponibles. Las distribuciones arbitrarias, la simultaneidad de todas las desviaciones, el volumen real de TLS, las ventanas EVE densas y la actividad concurrente de terceros no están acreditados por esas entradas.

## Actuación administrativa delimitada

1. **Sensor1**. Autorizar únicamente una imagen nueva de 4 GiB en el filesystem existente y su montaje aislado. El destino debe estar ausente. No reutilizar una imagen de pruebas ni ejecutar el documento de ampliación de v9. El bloque siguiente queda para una ventana autorizada, como administrador de Sensor1. No se ha ejecutado.
2. **srv-dmz y DC1**. Comprobar derechos efectivos para crear, consultar y parar exclusivamente la unidad de la referencia asociada al ID. En srv-dmz se necesita leer las estadísticas de esa unidad en journal y el PCAP de extremo. En DC1, leer el PCAP y JSONL dedicados. Si la política actual resulta insuficiente, el administrador debe validar una acción restringida a binario, argumentos, interfaz, destino y límites de [lanzar_v2.sh](../../../../operacion/lanzar_v2.sh) y [cerrar_v2.sh](../../../../operacion/cerrar_v2.sh). Evitar delegar systemd-run arbitrario o sudo general. No se ha demostrado una denegación concreta. La verificación de esos permisos queda pendiente.
3. **VM-GESTION, Sensor1 y Clientes**. Respaldar bajo un ID nuevo cada fichero instalado que cambie, guardar SHA, modo y propietario de origen, instalar solo el candidato revisado y comparar el SHA de destino con [el manifiesto](SHA256SUMS). Bastión requiere lanzador, cierre, vigía, vigilancia de referencias, guardia de cierre, presupuesto, fases y contrato. Sensor1 requiere archivador, guardián, comparación, extracción, verificación, dictamen, guardia de cierre, fases y contrato. Clientes requiere v2ctl y contención. Verificar también las dependencias conservadas, el programa idéntico y los dos candados. No hace falta modificar servicios ajenos. Si falla, no arrancar y volver a la copia verificada de cada fichero afectado sin alterar datos.

### Cuota en Sensor1, solo previa autorización

Comprobar respaldo y ausencia de trabajos de cierre en curso. Ejecutar en una sesión administrativa dedicada. Cualquier salida distinta de cero obliga a conservar el punto alcanzado. La imagen se crea con exclusión dentro de una carpeta nueva controlada por root. Se formatea únicamente el fichero recién creado.

```bash
set -euo pipefail
test "$(id -u)" = 0
test "$(hostname -s)" = cyberflow-sensor
umask 077
F=$(df -B1 --output=avail / | tail -1 | xargs)
R=$(( (F+4)/5 ))
if (( R < 25623970612 )); then R=25623970612; fi
test "$F" -ge "$((R+72956152315))"
D=/var/lib/cyberflow-b4-cuota-v10
mkdir -m 0755 "$D"
I=$D/cierre.img
M=$D/auxiliares
test "$(stat -c %d "$D")" = "$(stat -c %d /)"
mkdir -m 0755 "$M"
(set -C; : > "$I")
test -f "$I" && test ! -L "$I" || exit 1
truncate -s 4294967296 "$I"
mkfs.ext4 -q -m 0 "$I"
fallocate -l 4294967296 "$I"
sync -f "$I"
mount -o loop,nodev,nosuid,noexec "$I" "$M"
mountpoint -q "$M"
test "$(findmnt -n -o FSTYPE --target "$M")" = ext4
chown m4rk:"$(id -gn m4rk)" "$M"
chmod 0700 "$M"
COSTE=$(( $(stat -c %b "$I") * 512 ))
test "$COSTE" -ge 4294967296
test "$COSTE" -le 4294971392
test "$(df -B1 --output=avail "$M" | tail -1 | xargs)" -ge 3376974740
test "$(df -B1 --output=avail / | tail -1 | xargs)" -ge "$((R+68661180923))"
printf 'F=%s R=%s coste=%s\n' "$F" "$R" "$COSTE" > "$D/pago.txt"
df -B1 -P / "$M" > "$D/disponible.txt"
findmnt --target "$M" > "$D/montaje.txt"
losetup -j "$I" > "$D/loop.txt"
test -s "$D/loop.txt"
(cd "$D" && sha256sum pago.txt disponible.txt montaje.txt loop.txt > SHA256SUMS && sha256sum -c SHA256SUMS)
```

Reversión bajo la misma autorización solo tras comprobar ausencia de descriptores y procesos de cierre, incluidos trabajos bloqueados. Sin desmontaje forzado. Ejecutar `sync -f "$M"`, `umount "$M"` y `test -z "$(losetup -j "$I")"` en esa sesión. Conservar imagen, parciales y respaldos. La propuesta no modifica fstab. Si cambia el coste real, revisar el contrato y volver a medir antes de admitir.

## Verificación que falta, sin carga experimental

**Plan común.** Con los seis dispositivos identificados y el libre inicial congelado, crear el plan real con `politica_fases=10`. El [cálculo](presupuesto.json) y los dobles no son un plan de campo. Vincular rutas reales disjuntas, bloques iniciales, inodo y ancla de continuidad EVE, tasas de revisión justificadas por montaje, hueco máximo 60 s, confirmación de generación 150 s y seguimiento de drenaje máximo 1800 s. Las últimas dos esperas no son cotas físicas. Debe cumplirse por fila `restante + temporales + drenaje = pico − imagen ya pagada`. Cargar continuidad una vez, por ejemplo en drenaje, y nunca incluir el fichero de imagen entre los consumos incrementales. Registrar aparte el saldo no atribuible a rutas que se puedan leer. Rechazar una ruta inaccesible en vez de darle consumo cero. Usar el mínimo útil de 3376974740 B en la cuota de 4294967296 B, reserva R de Sensor1, concurrencia uno, 1800 s por cotejo y 4000000 KiB. Conservar las huellas fuera del árbol mutable de ejecución.

Con PLAN y H fijados independientemente, estas son las comprobaciones de lectura. No invocar el lanzador.

```bash
# En VM-GESTION
test "$(sha256sum "$PLAN" | cut -d' ' -f1)" = "$H" &&
python3 -B "$HOME/cyberflow-v2/codigo/operacion/presupuesto_vivo.py" "$PLAN"
# En Sensor1 como propietario de la ejecución
python3 -B "$HOME/cyberflow-v2/codigo/operacion/plan_cierre.py" "$PLAN" --sha256 "$H" --comprobar-montaje
stat -c '%d:%i %U %a' "$HOME/cyberflow-v2/codigo/operacion/"cierre-{analisis,temporales}.lock
```

**Prueba mínima propuesta, aún sin ejecutar.** En mantenimiento, con entradas técnicas y sin interfaces de captura, un único caso aislado por equipo con presupuesto de 240 s de reloj por caso, sin reintentos. Registrar inicio y fin monotónicos, PID o grupo, FD, bloques físicos y disponible cada segundo. Antes de empezar limitar las salidas del doble a 1 MiB. Rechazar antes de comenzar si falta instrumentación, identidad, libre, cuota o permiso.

* En Sensor1 usar el guardián instalado y una carpeta técnica nueva, un único pulso local y un escritor de prueba que ignore TERM. El vencimiento de 150 s más 30 s de gracia y hasta 5 s de recolección deja tiempo para registrar el parcial, la estabilidad posterior durante 10 s y la ausencia de hijos y FD. Debe quedar incompleta. Comprobar también el bloqueo concurrente RC 75, SHA incorrecto, reserva insuficiente y supervivencia de ese parcial. En Clientes verificar el vencimiento local de permiso con un hijo técnico sin red y el mismo criterio de ausencia de huérfanos.
* En srv-dmz y DC1 usar una unidad técnica con proceso local inocuo, sin tcpdump, DNS, NTP ni sockets, con la política de límites del candidato y un nombre técnico inequívoco. Verificar límites efectivos, recepción de la señal, PID inicial, salida 0 registrada, unidad inactiva y grupo vacío. Si se descarga antes de emitir el recibo, conservar el fallo y preparar un mecanismo de recibo persistente antes de proseguir. La identidad y permisos del comando de producción se cotejan administrativamente, sin ejecutarlo.
* En VM-GESTION comprobar que lanzador, vigía y cierre instalado leen idéntico contrato usando dobles, incluida pérdida del canal de control, sin interrumpir SSH ni intervenir daemons. Recoger durante esa ventana, sin repetir el auditor ni la inspección EVE, crecimiento neto, contadores disponibles de escritura de servicios y restos abiertos por montaje. Si falta atribución o una provisión resulta insuficiente, mantener el bloqueo. Una ventana de 240 s puede verificar controles y detectar incumplimientos, nunca demostrar un máximo sostenido de 49 h. Durante el cierre comprobar periódicamente el saldo también entre fases y exigir intervención antes de agotar las cuatro horas provisionadas.

No se solicita ampliación. La única asignación física nueva pendiente es la cuota. Los permisos específicos que falten se determinan con el administrador de cada referencia. Las pruebas de instalación no autorizan generar tráfico ni cambiar datos de investigación.
