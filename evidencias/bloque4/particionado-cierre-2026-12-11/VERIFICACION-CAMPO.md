# Comprobación pendiente de calendario y EVE

Se conserva el dictamen indeterminado histórico. La política de próximos ensayos sigue documentada en [POLITICA.md](../cierre-prolongado-2026-12-11/POLITICA.md). El cotejo técnico Linux no observa los equipos del laboratorio.

Al intentar el inventario de solo lectura se obtuvo timeout en TCP 22 por LAN y por Tailscale. Una sesión de validación Linux previa perdió su conexión al bastión y su resultado final quedó sin recuperar. El problema observado de acceso precede a cualquier prueba de privilegios. No se atribuye a sudo ni a una regla de pfSense sin evidencia.

## pfSense A y B

Cuando vuelva el acceso de gestión, leer en ambos equipos `/etc/crontab` y las reglas efectivas de `newsyslog` e inclusiones para `/var/log/system.log` y `/var/log/ntpd.log`. La orden de solo lectura para comprobar reglas es:

```sh
/usr/sbin/newsyslog -n -v /var/log/system.log /var/log/ntpd.log
```

Conservar hora UTC, cadencia real y zona de cron, regla de hora/tamaño, retención, modo de compresión y resultado por fuente. Si la regla depende del tamaño, un calendario cron solo indica cuándo se comprueba, y el número de rotaciones depende del crecimiento. Fijar los extremos absolutos solo cuando haya evidencia suficiente para elegir una ventana. El criterio conserva el inicio y final de las cuatro fuentes, las dos rotaciones naturales por `system.log` y el código de salida. No forzar rotaciones ni lanzar la observación con este documento.

## Sensor1

Comprobar inclusiones y regla efectiva sin rotar. Si el usuario de operación carece de acceso al inventario, las órdenes precisas para el administrador son:

```sh
sudo -n logrotate --debug /etc/logrotate.conf
sudo -n journalctl --disk-usage
systemctl show suricata --property=MainPID,ActiveState,SubState
stat --format='%d %i %s %Y' /var/log/suricata/v2/eve.json
```

Contrastar el dispositivo e inodo con el descriptor del escritor, comprobar que el archivo dedicado no esté incluido en una regla activa de truncado o rotación y conciliar la ubicación con la copia de captura, archivos comprimidos, temporales y servicios por montaje. La última foto disponible es un antecedente. La tasa de reposo no acredita el techo durante captura.

El criterio de operación mantiene el EVE en solo anexión hasta las guardas C9. Cambio de inodo, reducción, pérdida del ancla, seguimiento vencido, reinicio o espacio proyectado inferior a la reserva exigen parada y conservación de parciales. La puerta offline ya preparada debe conectarse al cierre antes de que exista esa garantía operativa. Este inventario y su contraste no necesitan enviar paquetes de prueba.
