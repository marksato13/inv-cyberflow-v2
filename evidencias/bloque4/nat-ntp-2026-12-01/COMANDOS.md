# Comandos y reproducción: NAT NTP, 2026-12-01

Las consultas a pfSense pasaron por `ssh -o BatchMode=yes gadmin@10.10.10.30 ssh -o BatchMode=yes admin@10.10.10.2` (A) o `admin@10.10.10.3` (B). No se hizo una sincronización XMLRPC manual, cambio de VIP, ajuste manual del reloj ni vaciado de estados.

| Intervalo UTC | Acción | Resultado / archivo |
| --- | --- | --- |
| ~17:41–17:43 | En A/B: `cat /conf/config.xml`, `cat /var/etc/ntpd.conf`, `cat /etc/version`, `ifconfig`, `pfctl -sn`, `pfctl -ss`, `ntpq -pn`, `ntpq -c rv`, `netstat -rn -f inet`, `sockstat -4 -l`, `sysctl net.inet.carp.demotion net.inet.carp.allow net.inet.carp.preempt` | Originales privados y [resumen](resultado-saneado.json) |
| ~17:47–17:50 | Conectividad Clientes/Sensor1/DC1/srv-dmz, DNS, HTTP, SSH, `comprobar_parado.sh` | Primer alias `srv-dmz` falló; alias `srvdmz` correcto y batería completa aprobada antes del cambio |
| ~17:51 | Copia del [script de aplicación](aplicar-nat-ntp.php.txt) a A; cotejo SHA-256 `5a9bfd33a8eb82d324aaf7af0f554b321fbd0d96825b3c5d1d16cc278c3ad88a`; `php -l`; `php /tmp/cf-b4-ntp-nat-apply.php --dry-run` | Configuración vigente, Hybrid, dos reglas originales y `synchronizenat` comprobados; sin escritura |
| 17:52:45 | `php /tmp/cf-b4-ntp-nat-apply.php --apply` **solo en A** | `rc=0`, cuatro reglas guardadas; `write_config` y `filter_configure` activaron propagación normal |
| ~17:53–17:55 | En A/B: `pfctl -sn`, `pfctl -ss`, XML, `ifconfig`, `ntpq`; repetición de conectividad | Reglas /32 antes de NAT amplia; traducción a .83/.97; A MASTER/B BACKUP |
| 17:55:54–18:00:05 | En A/B: `/bin/timeout -s INT 180 /usr/sbin/tcpdump -ni vmx1 -s0 -U -w - udp port 123`; salida binaria privada | 8 paquetes A y 43 B; `rc=124` por límite de tiempo esperado, descartes de tcpdump 0. [Campos y pares publicables](paquetes-ntp-saneados.json) |
| 17:56:24–18:04:11 | Once lecturas por nodo de `ntpq -c rv` y `ntpq -pn`; estados `pfctl -ss` durante captura | [Serie saneada](ntpq-serie-saneada.json): no peer → peer → STEP automático → peer |
| ~18:05–18:10 | Repetición de XML/PF/CARP/pfsync, conectividad y parada; HTTPS gestión por 4443, HTTP externo de Clientes | [Resumen](resultado-saneado.json); A 15 MASTER, B 15 BACKUP, V2 `parado:si`, V1 activo |
| ~18:15–18:16 | En A/B: `ifconfig`, `pfctl -sn`, `ntpq -c rv`, hash de XML y `comprobar_parado.sh` | [Control final](control-cierre-saneado.json) y [hashes privados](SHA256SUMS-control-cierre-privado.json); B todavía no calificado |

El [script de reversión](revertir-nat-ntp.php.txt) se preparó, con SHA-256 en el resumen, pero **no se ejecutó** porque las comprobaciones no mostraron regresión. El script comprueba la identidad y posición de las dos reglas antes de retirarlas; no restaura XML enteros ni borra estados globales.

## Recalcular las tres tandas técnicas anteriores

Desde la raíz de un clon con este commit, ejecutar para cada directorio `intento1-tanda1`, `intento2-tanda1` y `intento2-tanda2`:

```text
python operacion/auditar_ntp_kernel.py evidencias/bloque4/nat-ntp-2026-12-01/sondas-publicables/<DIRECTORIO>/sensor.json evidencias/bloque4/nat-ntp-2026-12-01/sondas-publicables/<DIRECTORIO>/dc1.json <SALIDA.json>
```

Comparar el JSON resultante con `auditoria-recalculada.json` del mismo directorio. El [registro de verificación](sondas-publicables/verificacion.json) confirma igualdad estructural con cada auditoría privada, incluidas las tandas de 0,206, 0,260 y 0,242 ms. Estos son ensayos técnicos cortos sin tráfico V2; no certifican la hora dirigida ni las 49 h.

**Comprobación desde clon limpio:** se clonó `794854759923dd9622a011491ba4a4f5e666b0b1` con `git clone --depth 1 --filter=blob:none --sparse`, se añadieron `operacion`, `evidencias/bloque4/nat-ntp-2026-12-01` y `docs` al sparse checkout. Los 22 hashes del manifiesto publicado en ese commit coincidieron, y los tres comandos de auditoría produjeron JSON estructuralmente iguales. El primer intento técnico incompleto y la tanda de 0,260 ms permanecieron visibles.

## Procedencia y límites

El [manifiesto de originales privados](SHA256SUMS-originales-privados.json) identifica por SHA-256 los XML completos antes/después/final, PCAP, lecturas y scripts guardados bajo `TESIS/_resguardos_privados/CyberFlow/HA-2026-12-01/NAT-NTP-2026-12-01/`. Las muestras publicables permiten recalcular las tandas y los campos NTP publicados permiten repetir el emparejamiento, pero sin los PCAP y XML privados no se puede autenticar independientemente el binario de captura ni cada campo de configuración no divulgado.
