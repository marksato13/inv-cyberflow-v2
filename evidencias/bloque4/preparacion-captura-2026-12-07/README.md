# Preparación de captura DNS separada: EJEC-20261207T185521Z

**Resultado: APROBADA.** Se hizo un único intento, sin reintentos. Era una prueba de captura
separada: **no cuenta para C10**, no usó NTP, no usó perfiles y no continuó a 240 s.

## Calendario y aceptación (registrados antes de t0)

- Preregistro: 2026-12-07 18:55:25,73 UTC (`originales-no-sensibles/preregistro.json`).
- Lanzamiento: 18:55:25,80 UTC. El arnés escribió `plan.json` con t0 = 1796669741, es decir, 18:55:41 UTC.
- Captura de 30 s en Sensor1 (`ens37`, auxiliar `cf-preparacion-captura`, sha `d280be99…`) y en
  DC1 (`ens224`). Filtro: `udp port 53 and host 10.10.20.20 and host 10.10.10.20`.
- Tres consultas A de `portal.cf-v2.lab` desde Clientes (10.10.20.20) a DC1 (10.10.10.20:53) en
  t0+10, +12 y +14, con ID 48000, 48001 y 48002.
- Criterios de aceptación: los tres intercambios identificados en ambas referencias, PCAP íntegro con
  paquetes, cero descartes con contadores concordantes, procesos terminados y fin antes de t0+40.
- Código: arnés `beeffa96…`, `integridad_captura.py` `4f09751f…` y `contraste_dns.py` `91b3d26d…`,
  los blobs de 3e13e3f.

## Resultado medido

| | Sensor1 (espejo) | DC1 |
|---|---|---|
| Tramas en el PCAP | 12 | 6 |
| tcpdump: capturados, recibidos por el filtro, descartados por el kernel | 12, 12, 0 | 6, 6, 0 |
| PCAP íntegro | sí (sha `763b8316…`) | sí (sha `5bca812f…`) |
| Tramas ajenas a los tres ID | 0 | 0 |
| Duplicados exactos (mismos bytes IP) | 0 | 0 |
| rc de la captura | 0 (auxiliar) | 124 (`timeout` al cumplir 30 s, lo esperado) |

| ID | Puerto del cliente | Desvío del envío | RTT en el cliente | RTT en Sensor1 | RTT en DC1 | rcode |
|---|---|---|---|---|---|---|
| 48000 | 42300 | 0,762 ms | 1,823 ms | 1,035 ms | 0,595 ms | 0 |
| 48001 | 56734 | 0,315 ms | 1,407 ms | 0,840 ms | 0,592 ms | 0 |
| 48002 | 52990 | 0,328 ms | 1,558 ms | 0,889 ms | 0,698 ms | 0 |

El fin de la ejecución fue t0 + 30,15 s, por debajo del límite de 40 s.

**El espejo de Sensor1 no duplica.** Cada paquete aparece en dos tramos del enrutado por pfSense, y el
TTL cambia entre ellos:

- la consulta se ve en VLAN 20 con TTL 64 y después en VLAN 10 con TTL 63;
- la respuesta se ve en VLAN 10 con TTL 64 y después en VLAN 20 con TTL 63.

DC1 recibe la consulta con TTL 63 y responde con TTL 64. Los 12 paquetes IP de Sensor1 son distintos
entre sí. El emparejamiento exige la misma 5-tupla, el mismo ID y el mismo sha256 de la carga DNS que
registró el cliente. En cada tramo hay exactamente una consulta y una respuesta.

El conteo del arnés («consulta: 2, respuesta: 2» en Sensor1) es por sufijo de carga. Cuenta los dos
tramos, no duplicados.

## Parada posterior (`originales-no-sensibles/parada-posterior.txt`)

- **Sensor1:** el auxiliar no está en marcha. `comprobar` responde `intento_ya_consumido`: el candado
  de un solo uso funciona y la regla no permite una segunda captura. `ppi-motor-capture`, `suricata`
  y `cyberflow-limpieza.timer` siguen activos, y el anillo escribió hace 0 s.
- **DC1:** no hay tcpdump.
- **Clientes:** no hay procesos de la prueba ni generadores.
- **Bastión:** no hay arnés en marcha ni candado `CAPTURA_EN_CURSO`.

## Qué se publica y qué no

- `proyeccion.json`: recalculada a partir de los PCAP. Por trama da la 5-tupla, la VLAN, el TTL, el
  IP-ID, la cabecera DNS, el nombre consultado y el sha256 de la trama, del paquete IP y de la carga DNS.
  No incluye bytes de las respuestas, cuya sección de autoridad lleva la SOA de la zona interna.
- `originales-no-sensibles/`: copia byte a byte del plan, las precondiciones, el resultado, los
  manifiestos, los logs, el preregistro y la parada. Se cotejaron con `SHA256-ORIGINALES-PRIVADOS`.
- **Privados** (no se publican): `sensor.pcap`, `dc1.pcap` y `consultas.jsonl`, que llevan la consulta
  y la respuesta en hex. Sus sha256 están en `SHA256-ORIGINALES-PRIVADOS`. Están en el bastión, en
  `revisiones/PREP-CAPTURA-20261207/EJEC-20261207T185521Z/`, y en una copia privada en el equipo del autor.

## Reproducción

```
python -I reproducir.py <carpeta con sensor.pcap, dc1.pcap y consultas.jsonl> --verificar
```

Imprime `PROYECCION_IDENTICA` y sale con 0. Solo usa la biblioteca estándar.

## Lo que esto NO dice

- No aprueba C10 ni la comprobación acotada.
- No atribuye la causa física de los PCAP vacíos de ACOTADA-ABS-20261207. Muestra que, con el auxiliar
  separado y `--immediate-mode`, ambas referencias capturan el tráfico DNS identificado.
- El candidato corregido 3e13e3f/1c866f4 **no** está desplegado en el laboratorio.
