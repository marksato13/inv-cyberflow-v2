# B4: fuente común de DC1 y tandas técnicas, 2-dic-2026

**Resultado:** se aplicó únicamente el tag `tiempo` del origen Ansible preparado a DC1. Chrony selecciona `10.10.10.1` como única fuente y Sensor1 conserva `10.10.60.1`. La puerta diagnóstica de tres tandas a 0,25 ms **no se aprobó**: el primer intento quedó insuficiente por una demora desigual de lanzamiento; tras corregirla, la primera tanda del segundo intento dio 0,268915 ms y el control detuvo las siguientes. No hubo tráfico V2, hora dirigida, otro piloto ni captura de 49 h. Las marcas y el dictamen del piloto no cambiaron.

## Precondiciones, aplicación y reversión delimitada

La [ficha verificable](../evidencias/bloque4/fuente-comun-dc1-2026-12-02/ansible-prepost-saneado.json) reúne las horas UTC, hashes y resultados. A ~04:38 UTC el comprobador global dio `parado:si`, cero fallos y cero no verificados; LAB-CLIENTES seguía apagada y V1 activo. El `chrony.conf` vigente de DC1 coincidía con el original del respaldo íntegro privado, SHA-256 `113fe862fa38aa7f3c7ed3eb9e3ed6302e590eb0b4702562788e9ebd0d90c520`; el tar íntegro `dc1-pre-cambio-completo.tar` coincidía con SHA-256 `029008ba7c116e0f715c2a7492e1149adbc17f4a655886fc93dc0a147f8ffad7`. Los tres archivos Ansible tenían exactamente los hashes preparados. Se conservó además un respaldo inmediato, modo 0600, de `chrony.conf` en el bastión.

Desde `/home/gadmin/ansible`, en bastión, se ejecutó:

```sh
ansible-playbook -i inventory/hosts.ini site_ad_dc.yml --tags tiempo --limit ad-dc --check --diff
ansible-playbook -i inventory/hosts.ini site_ad_dc.yml --tags tiempo --limit ad-dc --diff
ansible-playbook -i inventory/hosts.ini site_ad_dc.yml --tags tiempo --limit ad-dc --check --diff
```

El primer check (04:40:11–04:40:24 UTC) dio `ok=6 changed=3 failed=0`, sin tocar el archivo ni reiniciar Chrony. El [diff conservado](../evidencias/bloque4/fuente-comun-dc1-2026-12-02/ansible-check-diff.txt) retiraba las fuentes públicas y directorios auxiliares y sustituía `pool 10.10.10.1` por `server 10.10.10.1 iburst`; el socket de firma y la zona horaria no cambiaban. Tras confirmar de nuevo el hash anterior, la aplicación (04:42:09–04:42:23 UTC) dio `ok=6 changed=3 failed=0` y reinició solo Chrony. El hash activo pasó a `0f5bbd2b1bef1908576d0e1c96093aa7738ae720b551d497583ecd9b66ba5f8e`. El check posterior (05:03:38–05:03:49 UTC) dio `changed=0`. Se conservan los [dos diffs](../evidencias/bloque4/fuente-comun-dc1-2026-12-02/ansible-apply-diff.txt) y el [postcheck](../evidencias/bloque4/fuente-comun-dc1-2026-12-02/ansible-postcheck.txt).

Para una regresión atribuible a este cambio, el respaldo inmediato del archivo antiguo está en `/home/gadmin/respaldos-cyberflow/b4-dc1-20261201/chrony.conf.antes-fuente-comun-20261202T0441Z`, SHA-256 `113fe862fa38aa7f3c7ed3eb9e3ed6302e590eb0b4702562788e9ebd0d90c520`. Se restaura solo ese archivo, se reinicia solo Chrony y se verifica fuente, firma y AD; si se abandona el cambio, se restauran también los tres archivos Ansible `.antes-b4-20261201T194220Z` de [la preparación](../evidencias/bloque4/estabilizacion-ntp-2026-12-01/ansible-preparacion.json). **No se ejecutó reversión:** la fuente está operativa y la cota de la sonda por encima de 0,25 ms no demuestra una regresión del servicio.

## Validación de DC1 y estabilización

`chronyd -p` leyó una sola directiva de fuente, `server 10.10.10.1 iburst`, y conservó `ntpsigndsocket`, `keyfile`, `rtcsync` y `makestep`. `chronyc -n sources` seleccionó `^* 10.10.10.1` cuatro segundos después del reinicio; `reach` avanzó 17→37→177→377 y permaneció en 377 en lecturas posteriores hasta 05:04 UTC, con referencia renovada. `chrony` y `samba-ad-dc` siguieron activos. El [registro de Chrony](../evidencias/bloque4/fuente-comun-dc1-2026-12-02/chrony-eventos-saneados.txt) muestra el único reinicio previsto, `MS-SNTP authentication enabled`, selección de la VIP y ajuste del **TAI offset** a 37 s; no registra un salto de reloj adicional en este intervalo. El socket `ntp_signd` estaba escuchando y accesible para el grupo `_chrony`. `samba-tool domain info` devolvió el dominio y los SRV LDAP/Kerberos resolvieron. La consulta `drs showrepl --summary` no terminó y fue interrumpida: no se declara comprobada la replicación AD. `chronyc serverstats` registró 89 paquetes NTP y **0 autenticados**: mecanismo de firma habilitado, pero intercambio firmado de un cliente **no demostrado**. Sensor1 permaneció sincronizado a `10.10.60.1`. La serie A/B previa se conserva sin repetirla.

La espera de estabilización incluyó lecturas sucesivas de fuente/reach y vigilancia durante cada intento; no se observó nuevo step o reinicio de Chrony. Esa observación no sustituye la continuidad requerida durante una hora o 49 h ni certifica precisión relativa DNS.

## Intentos de las tres tandas

El procedimiento preregistrado está en [COMANDOS.md](../evidencias/bloque4/estabilizacion-ntp-2026-12-01/COMANDOS.md): T0, T0+60 y T0+120 s; ocho muestras cada 4 s por host; vigilantes desde antes de T0 hasta al menos T0+152; cota total ≤0,25 ms por tanda y aborto ante el primer fallo. El [lanzador de esta ejecución](../evidencias/bloque4/fuente-comun-dc1-2026-12-02/ejecutar-tres-tandas.py) extendió el fin de vigilancia 8 s para evitar clasificar su final normal como muerte durante la última auditoría; no cambió guardas ni umbral. Los JSON crudos, vigilantes y códigos de cada intento se publican separados del conjunto de investigación, con los originales privados intactos. [Resumen estructurado](../evidencias/bloque4/fuente-comun-dc1-2026-12-02/intentos-resumen.json).

| Intento / T0 UTC | Sondas válidas | Pares ≤20 ms | Vigilancia | Resultado y causa |
| --- | ---: | ---: | ---: | --- |
| [1](../evidencias/bloque4/fuente-comun-dc1-2026-12-02/intento1/tanda-1796187180-auditoria.json), 04:53 | 8/8 por host | 0 | 225 lecturas por host, 0 alertas | Insuficiente. Se lanzaba SSH al llegar a T0; primeras muestras +0,910 y +0,226 s. No se ejecutaron las otras dos tandas. |
| [2](../evidencias/bloque4/fuente-comun-dc1-2026-12-02/intento2/tanda-1796187720-auditoria.json), 05:02 | 8/8 por host | 8 | 271 lecturas por host, 0 alertas | `no_viable`: 0,268578529 ms de red + 0,000336647 ms de deriva = **0,268915176 ms**, superior a 0,25 ms. Parada antes de las otras dos tandas. |

El defecto del primer intento estaba en `operacion/ejecutar_supervision_c10.py`: aguardaba hasta el ancla para iniciar ambos SSH. Ahora los inicia 5 s antes y cada sonda espera su propio `--inicio-epoch` en T0. Se añadió [regresión](../evidencias/bloque4/fuente-comun-dc1-2026-12-02/pruebas-ancla.txt), seis pruebas dirigidas pasan también contra el código desplegado. El respaldo privado del supervisor anterior tiene SHA-256 `73fc32e758111a5287445af1157e3fd207a20d2a508bae1e998bdba1c10880de`; versión nueva local y en bastión `7fdc339a2b44ebcb490fc94a93df3b6c0498533ea9c4de667a7144891a291591`. La corrección no transforma el primer fallo en una tanda válida. La segunda fue técnicamente pareada y falló el objetivo sin modificarlo. El vigilante, al terminar por el aborto, no cubre el periodo programado completo; tampoco se obtuvieron las instantáneas `ntpq`/`chronyc` por tanda después del fallo porque el lanzador abortó antes de ese paso. Las lecturas de Chrony antes/después se conservaron, pero **no equivalen** a esa secuencia de tres instantáneas.

Reproducción de cada auditoría desde el clon, sin acceso privado:

```sh
python operacion/auditar_ntp_kernel.py evidencias/bloque4/fuente-comun-dc1-2026-12-02/intento1/tanda-1796187180-sensor.json evidencias/bloque4/fuente-comun-dc1-2026-12-02/intento1/tanda-1796187180-dc1.json /tmp/cf-auditoria-1.json
python operacion/auditar_ntp_kernel.py evidencias/bloque4/fuente-comun-dc1-2026-12-02/intento2/tanda-1796187720-sensor.json evidencias/bloque4/fuente-comun-dc1-2026-12-02/intento2/tanda-1796187720-dc1.json /tmp/cf-auditoria-2.json
```

Ambos JSON recalculados coincidieron exactamente con los publicados; los JSON/JSONL publicados parsean. [SHA-256 de los 39 archivos de evidencia](../evidencias/bloque4/fuente-comun-dc1-2026-12-02/SHA256SUMS.txt). La [parada final](../evidencias/bloque4/fuente-comun-dc1-2026-12-02/parada-final.jsonl) dio `si`, cero fallos y cero no verificados entre 05:05:34–05:05:44 UTC. No quedaron sondas ni vigilantes en Sensor1/DC1; V1 permaneció activo y Clientes apagada.

En un [clon limpio del commit `5621740`](../evidencias/bloque4/fuente-comun-dc1-2026-12-02/reproduccion-clon-limpio.txt) pasaron las seis pruebas dirigidas; ambas auditorías se reprodujeron idénticas y los 38 hashes del manifiesto original coincidieron. El registro de reproducción se añadió después de ese commit, sin modificar sus muestras.

**Pendientes y límite:** la fuente común está aplicada y operativa, pero no hay tres tandas satisfactorias ni prueba de una transacción NTP firmada por un cliente AD. Antes de autorizar la hora dirigida hace falta diagnosticar la cota de red de 0,268579 ms y repetir la puerta completa bajo el protocolo, con `chronyc`/`ntpq` en cada tanda. La hora dirigida debe distinguir relojes de camino de captura y conservar DNS crudo; C10 formal ≤5 ms por los 14 bloques y los criterios longitudinales pertenecen a las 49 h. La incertidumbre de la sonda no equivale al desfase aparente C10. Ninguna de esas ejecuciones queda autorizada por este trabajo.

**Adenda posterior, 2-dic ~06:07 UTC:** [prueba funcional y diagnóstico acotado](BLOQUE4-FIRMA-Y-RED-NTP-2026-12-02.md). Una respuesta MS-SNTP de DC1 se validó criptográficamente con su cuenta máquina y control negativo, sin publicar el secreto; el cero de `serverstats` no medía respuestas firmadas. La salud local AD pasó `dbcheck`, aunque la replicación sigue sin comprobar. El objetivo de 0,25 ms permanece abierto por incertidumbre de red; los dos intentos de este informe no se reescriben ni se convierten en aprobación. Se desplegó un supervisor que conserva instantáneas incluso al abortar.
