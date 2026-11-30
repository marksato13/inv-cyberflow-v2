# Preparación posterior al piloto: almacenamiento y diagnóstico C10

**Alcance.** El piloto único `V2-PILOTO-20261129T204311Z`, su dictamen formal aprobado y sus originales no se modifican. No se generó tráfico V2, no se ejecutó la prueba dirigida ni se inició la captura de 49 h. Este registro es preparación técnica, separado del conjunto de investigación.

El [manifiesto SHA-256](../evidencias/bloque4/piloto-integrado-2026-11-29/MANIFIESTO-PREPARACION-SHA256.txt)
relaciona código, programa, informes y evidencias publicadas en esta revisión.

## 1. srv-dmz: 16 GiB locales instalados

La [lectura anterior](../evidencias/bloque4/piloto-integrado-2026-11-29/srvdmz-ampliacion-antes.txt) identificó `SRV-DMZ-CYBERFLOW` en `esxi-hv-servicios`, `datastore1`, disco 1 de **20 GiB**, SATA 0:0, VMDK thin sin snapshot, VM encendida. El invitado tenía `sda3` como PV único de `ubuntu-vg/ubuntu-lv`, `/` en ext4, sin extents libres. `df -B1 /`: 18 187 325 440 B de filesystem, **10 061 168 640 B libres**. La referencia original `/home/adminsrvdmz/cyberflow-v2/extremo/V2-PILOTO-20261129T204311Z.pcap` tenía 133 454 453 B, inodo 398809 y SHA-256 `8fa9308d27e84f7926f7c90fc97aed8bdd3f16c6bf6d4c473bf5839c87d937f2`.

Mark aumentó en ESXi **ese disco** a **36 GiB = 38 654 705 664 B**. `srv-dmz` aún veía 20 GiB; un rescan de `/sys/class/block/sda/device/rescan` hizo visible el tamaño nuevo sin apagar la VM. Se ejecutó [el procedimiento versionado](../operacion/ampliar_srvdmz_36g.sh): comprobación del hash, respaldo de tabla GPT (`sda-antes.sfdisk`, `sda-antes.gpt`) y LVM (`ubuntu-vg-antes.conf`) en `/home/adminsrvdmz/cyberflow-v2/resguardos/ampliacion-srvdmz-20261130T064107Z`, `growpart /dev/sda 3`, `pvresize`, `lvextend` y `resize2fs` en línea. No se borró ni movió el PCAP. Los respaldos permanecen privados en el invitado; su presencia y [SHA-256](../evidencias/bloque4/piloto-integrado-2026-11-29/srvdmz-respaldos-hashes.txt) se comprobaron.

El [registro íntegro de ejecución](../evidencias/bloque4/piloto-integrado-2026-11-29/srvdmz-ampliacion-ejecucion.txt) terminó con `rc=127` por un carácter `CR` adicional al final de la transmisión PowerShell→SSH, **después** de completar todos los pasos y la comprobación de hash. No se repitió la mutación. La [verificación independiente posterior](../evidencias/bloque4/piloto-integrado-2026-11-29/srvdmz-ampliacion-verificacion.txt) confirmó disco 36 GiB, `sda3` 35 775 299 072 B, LV 35 773 218 816 B, ext4 35 093 504 000 B, **26 282 557 440 B libres**, PV sin extents libres y la misma referencia de 133 454 453 B, inodo 398809 y SHA-256. El [resumen estructurado](../evidencias/bloque4/piloto-integrado-2026-11-29/srvdmz-ampliacion-resumen.json) conserva cifras y estado. La diferencia libre antes/después es **16 221 388 800 B**; la capacidad útil no crece 16 GiB exactos por metadatos y reserva de ext4.

| Cota de 49 h en srv-dmz | Requerido, con margen y reserva | Libre posterior | Holgura |
|---|---:|---:|---:|
| Máximo por patrón sostenido | 14 111 073 387 B | 26 282 557 440 B | **+12 171 484 053 B** |
| Máximo global por minuto sostenido | 21 258 491 257 B | 26 282 557 440 B | **+5 024 066 183 B** |

Ambas cotas son sensibilidades, no consumo observado durante 49 h. El preflight de esa ejecución debe repetir `df`, medir la referencia y exigir la reserva local. Sensor1 y DC1 mantienen la revalidación independiente de la revisión anterior; una ampliación de srv-dmz no valida sus espacios futuros. La [comprobación V2](../evidencias/bloque4/piloto-integrado-2026-11-29/parado-tras-ampliacion.jsonl) dio `parado: si`, cero fallos; V1 permanente quedó activo.

## 2. Programa congelado para una prueba dirigida aún no autorizada

El [programa técnico](../programas/diagnostico-c10-60m.json) `V2-DIAG-C10-60`, SHA-256 **`3b33964d2e9b5541a79a3e8ca30387bcbebf52a16fc229f53c94b3c77eaccfc7`**, valida con `generador/programa.py`. Tiene **3 600 s efectivos**, una jornada D y **un bloque D-B1** de 3 600 s, partición `prueba`, seis perfiles P1–P6 en nivel `base` como el comienzo de J1-B1 definitivo. Conserva modelos, destinos, respuestas, pausas P3/P6 y factores originales. Las **18 semillas** de espera/contenido/red se derivan con la función vigente `sha256(cyberflow-v2|49h|2026-11-25|V2-DIAG-C10-60|D-B1|perfil|flujo)`; están explícitas en el JSON y no reutilizan las del piloto o la captura. Ninguna semilla de `captura-49h.json` cambia.

Cinco tramos analíticos contiguos, `T1=[0,720)`, `T2=[720,1440)`, `T3=[1440,2160)`, `T4=[2160,2880)` y `T5=[2880,3600)`, permiten examinar la tendencia inicial. **No son bloques formales de C10**. E1=230 s se aplica al comienzo de D-B1 para extracción, sin reducirse; las ventanas y tx observadas se evaluarán con sus reglas vigentes. Se mantienen márgenes de captura de 150 s antes y 120 s después, sonda SPAN previa separada, referencias independientes srv-dmz/DC1, EVE dedicada, stats, relojes, espacio, exclusión V1 y preflight del intervalo efectivo **antes** de generar tráfico. La generación futura, solo con autorización nueva, usaría `CF_TIPO_EJECUCION=verificacion_dirigida` y un ID propio; no se modifican cargas para aprobar la prueba.

La [auditoría estática del programa técnico](../evidencias/bloque4/piloto-integrado-2026-11-29/diagnostico-c10-60m-anclas-estaticas.json)
da al menos 337 posiciones posibles por perfil y 109 posiciones P6 ON. Esto
comprueba la geometría de bloque/guarda, no filas emitidas ni DNS observadas.

## 3. Medición temporal y viabilidad

**Revisión vigente:** [la medición con marcas del kernel y sus intentos completos](BLOQUE4-NTP-KERNEL-C10-2026-11-30.md) mejoró algunas tandas, pero no logró la precisión de 0,25 ms de forma repetible. Los comandos y resultados siguientes son el protocolo y la línea base históricos de esta preparación; no sustituyen la decisión vigente. La prueba dirigida sigue sin ejecutarse ni autorizarse.

**Referencia común candidata:** `10.10.60.1`, alcanzable por UDP/123 desde Sensor1 y DC1. No se altera la sincronización vigente: Sensor1 usa `timesyncd` con esa referencia; DC1 usa `chrony` con `a.ntp.br`. Los [estados](../evidencias/bloque4/piloto-integrado-2026-11-29/ntp-estado-sensor-pretrafico.txt) [de ambos](../evidencias/bloque4/piloto-integrado-2026-11-29/ntp-estado-dc1-pretrafico.txt) se guardaron por separado. Una consulta NTP de diagnóstico no sustituye `timedatectl`/`chronyc` ni ajusta relojes.

Comandos de preparación y futura ejecución. La distribución por `scp` se hará
con hash verificado antes de una ejecución autorizada; los sondeos se lanzarán
en paralelo desde el bastión y se guardarán con el ID nuevo. Rutas exactas de
origen y destino para ese paso:

```powershell
scp operacion/sondar_ntp_comun.py gadmin@10.10.10.30:/home/gadmin/cyberflow-v2/sondar_ntp_comun.py
scp operacion/evaluar_ntp_comun.py gadmin@10.10.10.30:/home/gadmin/cyberflow-v2/evaluar_ntp_comun.py
ssh gadmin@10.10.10.30 'scp /home/gadmin/cyberflow-v2/sondar_ntp_comun.py sensor1:/tmp/cf-sondar-ntp-comun.py'
ssh gadmin@10.10.10.30 'scp /home/gadmin/cyberflow-v2/sondar_ntp_comun.py dcadmin@10.10.10.20:/tmp/cf-sondar-ntp-comun.py'
Get-FileHash operacion/sondar_ntp_comun.py -Algorithm SHA256
ssh gadmin@10.10.10.30 'sha256sum /home/gadmin/cyberflow-v2/sondar_ntp_comun.py /home/gadmin/cyberflow-v2/evaluar_ntp_comun.py; ssh sensor1 sha256sum /tmp/cf-sondar-ntp-comun.py; ssh dcadmin@10.10.10.20 sha256sum /tmp/cf-sondar-ntp-comun.py'
```

En una shell del bastión, en cada minuto UTC programado:

```bash
mkdir -p "/home/gadmin/cyberflow-v2/diagnostico-c10/$ID"
cd "/home/gadmin/cyberflow-v2/diagnostico-c10/$ID"
ssh sensor1 'date -u +%FT%TZ; timedatectl show -p NTPSynchronized; timedatectl timesync-status'
ssh dcadmin@10.10.10.20 'date -u +%FT%TZ; timedatectl show -p NTPSynchronized; chronyc tracking; chronyc sources -v'
ssh sensor1 'python3 /tmp/cf-sondar-ntp-comun.py 10.10.60.1 --muestras 6 --intervalo 1.1' > sensor-M00.json & p_sensor=$!
ssh dcadmin@10.10.10.20 'python3 /tmp/cf-sondar-ntp-comun.py 10.10.60.1 --muestras 6 --intervalo 1.1' > dc1-M00.json & p_dc1=$!
wait "$p_sensor"; rc_sensor=$?; wait "$p_dc1"; rc_dc1=$?
printf 'rc_sensor=%s rc_dc1=%s\n' "$rc_sensor" "$rc_dc1" > sondas-M00-rc.txt
python3 /home/gadmin/cyberflow-v2/evaluar_ntp_comun.py sensor-M00.json dc1-M00.json comparacion-M00.json
```

Antes de la prueba se registrarán los códigos de salida de ambos procesos y
se exigirá igualdad de los tres hashes. En el preflight actual se transmitió
el script por stdin, sin instalarlo permanentemente.

Para la ejecución futura: lanzar ambas sondas **en paralelo** en cada minuto UTC desde `M-5` hasta `M+65`, conservar cada JSON, salida y código, emparejar muestras cuyos puntos medios estén a ≤2 s, registrar cambios de fuente/stratum, leap, `time.time` frente a monotónico, saltos y frecuencia. El paquete NTP exige modo servidor, stratum 1–15, originate coincidente, receive/transmit no nulos y retardo válido. Cada muestra guarda `t1` cliente envío, `t2` servidor recepción, `t3` servidor transmisión, `t4` cliente recepción, punto medio, offset y RTT.

Para cada equipo (X), el offset `servidor − X` se acota sin suponer simetría por `[t3−t4, t2−t1]`; su centro es `((t2−t1)+(t3−t4))/2` y la semianchura es `((t4−t1)−(t3−t2))/2`. Para el reloj **DC1 − Sensor1**, restar los intervalos: `[L_sensor−U_dc1, U_sensor−L_dc1]`; la cota de red conjunta es `(RTT_sensor+RTT_dc1)/2` una vez restado el procesamiento NTP. A ella se añade la cota de deriva durante la separación de puntos medios y la continuidad comprobada del servidor. Si la deriva o un salto no pueden acotarse, la comparación queda **indeterminada**, no se resta como corrección automática del desfase PCAP. Las medianas de consulta y respuesta por tramo se informan aparte, con ≥30 DNS comprobadas y cobertura del primer y último cuarto en cada tramo; se conserva el valor global.

El objetivo **<0,25 ms de incertidumbre conjunta** permite discriminar un desplazamiento de ~0,7 ms observado en el piloto con una cota inferior a un tercio de su magnitud. Es una resolución diagnóstica, **no** un nuevo umbral C10. Las [sondas estrictas de Sensor1](../evidencias/bloque4/piloto-integrado-2026-11-29/ntp-comun-sensor-pretrafico.json) [y DC1](../evidencias/bloque4/piloto-integrado-2026-11-29/ntp-comun-dc1-pretrafico.json) dieron 6/6 respuestas válidas a 1,1 s. El [cálculo reproducible](../evidencias/bloque4/piloto-integrado-2026-11-29/ntp-comun-viabilidad.json) halló un par a 1,415 s de separación y cota **≥0,454 ms solo por red**, sin cota de deriva. Una ráfaga exploratoria de 0,1 s tuvo solo 3/12 respuestas útiles en cada equipo; por eso se fijó 1,1 s. **La referencia candidata es alcanzable, pero la precisión exigida no es viable con las medidas actuales**. Antes de autorizar tráfico hay que mejorar la referencia o la medida (proximidad, marcas, estabilidad y cota), repetir el preflight temporal y obtener <0,25 ms con deriva acotada. Si no se alcanza, el protocolo sigue cerrado pero su puerta de ejecución no pasa; no se maquillará como prueba concluyente.

**Aceptación diagnóstica, si se autoriza después:** 3 600 s efectivos, cinco tramos con ≥30 DNS comprobadas y primer/último cuarto cubiertos, medianas absolutas ≤5 ms por tramo y global, cero pérdidas/huecos/reinicios atribuibles, referencia y PCAP íntegros, incertidumbre relativa <0,25 ms durante el intervalo. Un fallo o insuficiencia se conserva. Esto no certifica C10 de 49 h: allí rige la mediana absoluta ≤5 ms **por cada uno de 14 bloques de 3,5 h**, ≥30 DNS por bloque y cobertura de sus cuartos; el dictamen histórico `piloto_final: aprobado` permanece intacto.

## 4. Intervalos y conteos vinculados

El [registro estructurado](../evidencias/bloque4/piloto-integrado-2026-11-29/registro-intervalos-conteos.json), regenerable con [el script](../operacion/registrar_intervalos_piloto.py) y el [extracto saneado del release](https://github.com/marksato13/inv-cyberflow-v2/releases/tag/piloto-v4a-2026-11-29), relaciona intervalo UTC de bloque y primeras/últimas filas por **entidad, perfil, bloque, partición, nivel y motivo exacto de exclusión**. Incluye conteos de filas, filas útiles, paquetes, eventos L7 y tx en ventana; por separado, transacciones del generador iniciadas/correctas/DNS/en E1 por entidad, perfil, bloque, partición y nivel. Incorpora inventario de entidades con regla de población y SHA-256 de cada entrada. No confunde 4 743 tx iniciadas/correctas con 4 751 incidencias `tx_en_ventana`, que pueden contar una transacción en más de una ventana.

Totales: **5 956 filas** (5 932 en partición `piloto`, 24 fuera de programa), **4 137 útiles**; 1 794 con `E1:frontera`, 19 con `E1:arranque;E5:fuera_del_programa`, seis con `E5:fuera_del_programa`; 4 743/4 743 transacciones correctas. El inventario saneado tiene seis IP de población, tres de gestión excluida, dos de respuesta del servicio y 145 otras excluidas. Una primera ejecución del agregador falló al buscar `generador_inicio_epoch` en el nivel superior del lanzamiento; se corrigió para usar `real.generador_inicio_epoch` y se contrastaron los totales con los originales. Ninguno de esos conteos se extrapola a la captura definitiva.

El registro SHA-256 `00721378818a227c6bb5b246f69cd928caeef368bc09396bf30508ecd8c8634d`
se regeneró **idéntico byte a byte** desde el extracto conservado. Comando desde
un clon del repositorio, con el paquete de la release descomprimido:

```text
python operacion/registrar_intervalos_piloto.py <ruta-paquete>/V2-PILOTO-20261129T204311Z registro-intervalos-conteos.json
```

La [prueba dirigida del cálculo NTP](../evidencias/bloque4/piloto-integrado-2026-11-29/pruebas-preparacion-c10.txt)
pasó 2/2 casos (KoD/originate inválidos y fallo de precisión/pareo); el
programa validó seis perfiles, cinco tramos y 18 semillas únicas. El programa
definitivo mantuvo SHA-256 `3fc7b0331f9b0d89ce0ad2c00e305ad944739a262715d5600cda5c186016652c`.

**Aún depende de 49 h:** intervalos efectivos de siete jornadas, conteos y exclusiones por partición entrenamiento/calibración/desarrollo, ventanas emitidas y actividad real por bloque/perfil/nivel, C10 por 14 bloques, continuidad, pérdida y almacenamiento longitudinal. **Aún depende de ataques/campañas autorizados por separado:** etiquetas, episodios, FPR, incertidumbre del experimento, comparaciones A/B y ablación. El piloto y la prueba técnica no se integran en el conjunto de investigación.
