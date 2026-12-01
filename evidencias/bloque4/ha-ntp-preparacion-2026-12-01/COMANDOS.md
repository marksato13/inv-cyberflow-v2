# Comandos de la inspección del 1 de diciembre de 2026

Todas las consultas remotas pasaron por `gadmin@10.10.10.30` con `ssh -o BatchMode=yes`. Los nodos fueron `admin@10.10.10.2` (A), `admin@10.10.10.3` (B), `sensor1` y `dcadmin@10.10.10.20`. No se ejecutó `configctl`, `pfctl -f`, un apply de GUI, `ntpdate` sin `-q`, cambio de reloj ni sincronización XMLRPC.

| Intervalo UTC | Comando remoto o método | Evidencia |
| --- | --- | --- |
| ~14:18–14:24 | Copia privada de `/conf/config.xml`, `/var/etc/ntpd.conf` y código PHP instalado; `cat /etc/version`; `ifconfig`; `pfctl -sn`; `pfctl -ss`; `ntpq -pn`; `ntpq -c rv` | [estado saneado](estado-ha-nat-saneado.json), [hashes privados](SHA256SUMS-originales-privados.json) |
| ~14:22–14:23 | `tcpdump -ni vmx1 udp port 123` en ambos nodos durante ~65 s; en B una consulta `ntpdate -q` desde IP física | [A](A-wan-ntp-filtrado.txt), [B](B-wan-ntp-filtrado.txt) |
| 14:27–14:34 | `ntpq -c rv` en A/B, `ntpq -pn`; `timedatectl timesync-status`, `cat /etc/systemd/timesyncd.conf`; `chronyc tracking`, `chronyc sources -v`, `cat /etc/chrony/chrony.conf` y lectura de directorios incluidos | [serie saneada](serie-temporal-saneada.json), originales privados |
| 14:28:14 en adelante | Primera serie: `sondar_ntp_kernel.py 10.10.10.1 --muestras 8 --intervalo 4 --inicio-epoch <epoch>` en Sensor1/DC1; `vigilar_reloj_c10.py - --hasta-epoch <epoch>`; `auditar_ntp_kernel.py` sobre las dos salidas | Una tanda y vigilancia completa; dos tandas NTP previstas faltantes; [serie](serie-temporal-saneada.json) |
| 14:31:52–14:33:46 | Segunda serie: los mismos scripts, dos tandas, vigilancia continua entre ellas | Dos tandas y 91 muestras de vigilante por equipo; [serie](serie-temporal-saneada.json) |
| ~14:35 | `bash /home/gadmin/cyberflow-v2/codigo/operacion/comprobar_parado.sh` en bastión | [parada V2 y V1 activo](v2-parado-v1-activo.txt) |

La CLI de pfSense muestra hora local, aproximadamente UTC−5 en estas capturas. Los timestamps de paquetes de A y B no deben compararse como si sus relojes estuvieran sincronizados. La serie estructura los inicios/fin UTC del controlador y conserva hashes de cada original privado.
