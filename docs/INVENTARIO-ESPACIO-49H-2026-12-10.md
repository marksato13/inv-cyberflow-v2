# Inventario de espacio, archivo verificado y presupuesto de 49 h (10-dic-2026)

Este informe recoge el inventario de espacio del bastión (VM-GESTION, `gadmin`) y de Sensor1 (`m4rk`). Incluye:

- la copia verificada de una parte de las evidencias antiguas a un USB;
- el presupuesto de las 49 h tras ampliar los discos;
- la lista de eliminación propuesta.

**No se ha borrado nada del laboratorio.** La lista de eliminación espera la aprobación de Mark.

Los anexos están en `evidencias/bloque4/inventario-espacio-2026-12-10/`. Las tablas de este informe salen de los ficheros de esa carpeta.

## 0. Cambios desde el 08-dic

- **Mark amplió los discos el 10-dic.**
  - Bastión: el disco `sda` pasó de 20 a 100 GB. Los 80 GB nuevos son la partición `sda3`, ext4 con etiqueta `cf-datos`, montada en `/srv/cf-datos` mediante `fstab`. Tiene 79,6 GB libres. La raíz no se tocó y sigue con 0,94 GB libres.
  - Sensor1: el disco pasó de 180 a 200 GB y la raíz LVM se amplió en caliente. Quedan 126,6 GB libres.
  - Los scripts aplicados son `ampliar-disco-*-20261210.sh`, en los anexos.
- **Copia al USB detenida por decisión de Mark.** El USB es `D:\CYBERFLOW-ARCHIVO-20261208\`, en exFAT. Quedaron archivados y verificados 7 conjuntos de Sensor1 (6,03 GB). El resto se conserva en el laboratorio y no entra en la lista de eliminación.
- **Los reinicios del 09/10-dic vaciaron `/tmp` en ambos equipos.** Se perdieron temporales que no se habían archivado. El detalle está en `exclusiones-y-errores.csv`.

## 1. Rutas, tamaños y clasificación

Tamaños en GB decimales, medidos el 10-dic con `du --apparent-size` y con huellas por fichero.

### Bastión (`/home/gadmin`)

| Ruta | GB | Clase | Destino propuesto |
|---|---:|---|---|
| `/home/gadmin/cyberflow-v2/codigo-*` (40 directorios) | 2,745 | código reconstruible | eliminar, grupo A |
| `/home/gadmin/cyberflow-v2/codigo-a5c70ab` | 0,001 | código reconstruible, subconjunto del commit | conservar |
| `/home/gadmin/cyberflow-v2/codigo-antes-v3-20261125`, `codigo-desconocida` | 0,0005 | evidencia única, sin commit | conservar |
| `/home/gadmin/cyberflow-v2/codigo` | 0,127 | activo | conservar |
| `/home/gadmin/cf-e4/archivo-sensor1/4c-cancelada-20261109T1058Z` | 1,665 | duplicado de Sensor1 | eliminar, grupo B |
| `/home/gadmin/cf-e4/archivo-sensor1/4c-x3-cancelada-20261109T1350Z` | 1,533 | duplicado de Sensor1 | eliminar, grupo B |
| `/home/gadmin/cf-e4/archivo-sensor1/4c-x3b-cancelada-20261109T1625Z` | 1,540 | duplicado de Sensor1 | eliminar, grupo B |
| `/home/gadmin/cf-b4/pcap` | 0,714 | duplicado de Sensor1 | eliminar, grupo B |
| `/home/gadmin/cf-vivo-20261112/bateria/bateria-vivo.tar` | 1,418 | duplicado de Sensor1 | eliminar, grupo B |
| `/home/gadmin/cf-vivo-20261112/fb-complementaria/fb-complementaria.tar` | 0,563 | duplicado de Sensor1 | eliminar, grupo B |
| `/home/gadmin/pruebas-aep-20261208`, `/home/gadmin/ampliar-disco-bastion-20261210.sh` | 0,0002 | temporal propio | eliminar, grupo A |
| Resto de `/home/gadmin/cyberflow-v2` (`bloque1`, `ejecuciones`, `revisiones`, `despliegues`, `respaldos`, `diagnostico-c10`, `evidencias`) | 0,30 | evidencia única | conservar |
| Resto de `cf-e4`, `cf-b4`, `cf-vivo-20261112`; `relay-v2`, `archivo_tmp`, `cf-stage` | 0,5 | evidencia única, no archivada | conservar |
| `staging-r10`, `staging-r11`, `ewc`, `hp-cowrie-20261115`, `debs-*`, `ansible`, `zbx-ubuntu`, `registro-*`, `egreso_wazuh` y otros | ~1,2 | otros proyectos | intacto |
| `/var/log/journal` | 1,5 | journal | intacto |

### Sensor1 (`/home/m4rk`)

| Ruta | GB | Clase | Destino propuesto |
|---|---:|---|---|
| `/home/m4rk/cyberflow-v2/codigo-*` (40 directorios) | 2,748 | código reconstruible | eliminar, grupo A |
| `/home/m4rk/cyberflow-v2/codigo-a5c70ab`, `codigo-antes-v3-20261125` | 0,0015 | subconjunto / evidencia única | conservar |
| `/home/m4rk/cyberflow-v2/codigo` | 0,126 | activo | conservar |
| `/home/m4rk/cf-vivo-20261112/bateria-vivo.tar` | 1,418 | duplicado interno: está contenido íntegro en `bateria/` | eliminar, grupo A |
| `/home/m4rk/cf-vivo-20261112/fb-complementaria.tar` | 0,563 | duplicado interno: está contenido en `fb-complementaria/` | eliminar, grupo A |
| `/home/m4rk/pruebas-aep-20261208`, `/home/m4rk/ampliar-disco-sensor1-20261210.sh` | 0,0002 | temporal propio | eliminar, grupo A |
| `/home/m4rk/cf-preflight-20261028`, `cf-p1`, `piloto`, `cf-prep-20261028`, `cf-paso2-20261101T0254Z`, `cf-3b-20261101T0721Z`, `cf-campana-A-20261029` | 6,025 | evidencia única, **archivada y verificada en el USB** | conservar; retirar solo con la segunda copia (§5) |
| `/home/m4rk/cf-e4` (incluye los originales de los duplicados del bastión) | 18,948 | evidencia única, no archivada | conservar |
| `/home/m4rk/cf-vivo-20261112`, sin los dos `.tar` | 5,126 | evidencia única, no archivada | conservar |
| `/home/m4rk/cyberflow-v2/{reanalisis,extractos-*,publicacion*,paquetes-r4,bloque1}` | 4,73 | evidencia única, no archivada | conservar |
| `/home/m4rk/cyberflow-v2/{capturas,pruebas,revisiones,…}` | ~2,4 | evidencia reciente o activa | conservar |
| `/home/m4rk/cyberflow/artifacts/linea-base/multilayer-v3.csv` | 3,79 | **CSV activo** del acumulador | intacto |
| `/home/m4rk/cyberflow` (resto), `feed-v2`, `venv314`, `ruedas314` | ~5 | servicios en uso | intacto |
| `/var/log/suricata/eve.json` y `eve.json.1-*.backup` | 4,75 | EVE activo y respaldos EVE | intacto |
| `/var/log/journal` | 2,3 | journal | intacto |

## 2. Manifiesto origen–destino

Los 7 conjuntos archivados se verificaron fichero a fichero contra las huellas tomadas en el origen. Se compararon el SHA-256, los bytes, el modo, el uid/gid, la mtime y el destino de los enlaces.

| Conjunto (origen) | Ficheros | Entradas | GB | Tar en `D:\CYBERFLOW-ARCHIVO-20261208\sensor1\home__m4rk\` | SHA-256 del tar | Resultado |
|---|---:|---:|---:|---|---|---|
| `/home/m4rk/cf-preflight-20261028` | 89 | 91 | 0,130 | `cf-preflight-20261028.tar` | `551ac864…` | verificado, 0 problemas |
| `/home/m4rk/cf-p1` | 1008 | 1183 | 0,155 | `cf-p1.tar` | `277fbd0d…` | verificado |
| `/home/m4rk/piloto` | 170 | 184 | 0,189 | `piloto.tar` | `ed80d9bb…` | verificado |
| `/home/m4rk/cf-prep-20261028` | 478 | 492 | 0,653 | `cf-prep-20261028.tar` | `8d423b6b…` | verificado |
| `/home/m4rk/cf-paso2-20261101T0254Z` | 859 | 938 | 0,898 | `cf-paso2-20261101T0254Z.tar` | `1c677514…` | verificado |
| `/home/m4rk/cf-3b-20261101T0721Z` | 1076 | 1115 | 2,020 | `cf-3b-20261101T0721Z.tar` | `61445fe2…` | verificado |
| `/home/m4rk/cf-campana-A-20261029` | 1137 | 1189 | 1,980 | `cf-campana-A-20261029.tar` | `233b58b9…` | verificado |
| **Total** | **4817** | **5192** | **6,025** | | | **7/7** |

- Los hashes completos están en `indice-archivo.json`. La correspondencia fichero a fichero está en `manifiesto-consolidado.csv`: 5192 filas con origen absoluto, tar de destino, miembro, bytes, modo, uid, gid, mtime, SHA-256 de origen y de destino, y estado.
- El 10-dic se recalcularon los SHA-256 de los 7 `.tar` en el USB con `verificar_copia.py`: 7/7 correctos (`reverificacion-archivo-20261210.txt`).
- **Errores y exclusiones explícitos** (`exclusiones-y-errores.csv`):
  - conjuntos no archivados porque la copia se detuvo;
  - temporales de `/tmp` perdidos con los reinicios;
  - dos intentos fallidos, conservados en el USB;
  - xattr y ACL no se guardan; atime y ctime se excluyeron a propósito.
- **Duplicados.** Las copias del bastión se compararon con sus originales de Sensor1 fichero a fichero, y los `.tar` internos de Sensor1 con sus carpetas. Resultado en `duplicados-verificacion.json`: todas las copias son iguales, sin ficheros que solo existan en la copia.

## 3. `codigo-*`

Detalle en `codigo-informe.json`.

- **Commits:** los 80 directorios reconstruibles (40 por equipo) se compararon con `git archive <commit>`, usando el commit completo de 40 caracteres. **Son idénticos**: 0 ficheros distintos y 0 ficheros de git ausentes.
- **Remoto:** la API de GitHub confirma los 42 commits distintos en `marksato13/inv-cyberflow-v2`.
- **`VERSION`:** el único fichero que no sale de git es `VERSION`, que guarda el commit corto. Su contenido se conserva en `versiones-bastion.tsv` y `versiones-sensor1.tsv`.
- **`__pycache__`:** los demás extras son `__pycache__`, que se regeneran.
- **No reconstruibles:**
  - `codigo-a5c70ab` es un subconjunto de su commit, con 28 ficheros menos; se conserva.
  - `codigo-antes-v3-20261125` y `codigo-desconocida` no tienen commit; se conservan.
  - El `codigo` activo lleva ficheros posteriores a su `VERSION` (078d3bf): en el bastión son 59 scripts de `operacion/` y `programas/`, y en Sensor1 15 más `libcf_reloj.so`. Se conserva.
- **Configuración:** ningún `codigo-*` contiene configuración propia fuera de git.

## 4. Metadatos y restauración

- **En el USB:** los metadatos de Linux (modo, uid/gid, mtime en ns, enlaces) **solo se conservan dentro de cada `.tar`**, en formato pax. exFAT no puede representarlos.
- **Restauración en Linux:** `cf-preflight-20261028.tar` se restauró en Sensor1, en la carpeta nueva `/tmp/restauracion-prueba-20261208`, con `tar -xpf`. **91 de 91 entradas iguales al origen**, sin diferencias en tipo, SHA-256, bytes, enlace, modo, uid, gid y mtime_ns (`restauracion-linux.json`). El reinicio posterior vació esa carpeta.
- **Restauración en Windows/exFAT:** `cf-p1.tar` se restauró en `D:\CYBERFLOW-ARCHIVO-20261208\prueba-restauracion-windows-20261208\cf-p1`. **1008 de 1008 ficheros con el mismo SHA-256.** La mtime queda redondeada a 2 s como máximo, y el modo y el uid/gid no se pueden representar (`restauracion-windows-exfat.json`).
- **Conclusión:** para restaurar con metadatos, hay que extraer el `.tar` en Linux.

## 5. Propuesta de segunda copia independiente

Solo afecta a lo que se quiera **retirar** del laboratorio. Hoy son los 7 conjuntos archivados (6,03 GB). Con los discos ampliados **no hace falta retirar nada para las 49 h**, así que la retirada es opcional.

- **Opción recomendada: otro disco externo**, distinto del USB actual y guardado en otro sitio.
  1. Copia la carpeta completa: `robocopy D:\CYBERFLOW-ARCHIVO-20261208 <DESTINO>\CYBERFLOW-ARCHIVO-20261208 /E /COPY:DAT /R:2 /W:5`.
  2. Verifícala: `python <DESTINO>\CYBERFLOW-ARCHIVO-20261208\herramientas\verificar_copia.py <DESTINO>\CYBERFLOW-ARCHIVO-20261208 --miembros`. Debe acabar en «todo correcto».
- **Alternativa: nube privada** (OneDrive o Google Drive), solo **cifrada**, con 7-Zip AES-256 y una contraseña que custodia Mark. Los PCAP y EVE del laboratorio **no** pueden ir a los repositorios públicos.
- **Regla:** solo se retira un original de Sensor1 si existen dos copias verificadas, este USB y la segunda copia.

## 6. Presupuesto de 49 h actualizado

Reglas del cálculo (fichero `presupuesto_v2.py`):
- Parte del presupuesto del 08-dic: capturas PCAP en .gz, crecimiento del EVE V2, copia del EVE, registros y pruebas, y temporales del cierre como cota no medida.
- Añade en Sensor1 lo que faltaba:
  - `multilayer-v3.csv` de V1: medido por hora sobre el propio CSV, 3,5 MB/h en reposo y 4,4 MB/h con la carga de la hora. Se usa ×1, ×1,5 y ×2 según el escenario;
  - registros de V1 acotados por logrotate: `motor_decision.log` y `ciclos.jsonl` con `maxsize 200M` y `rotate 14`, y `feed-v2/*.jsonl`; cota de 0,5 a 0,8 GB;
  - journal: 2,3 GB en 44 días, unos 2,2 MB/h, con tope de 4 GB; cota de 0,11 a 0,30 GB.
- **Reserva:** necesidad ≤ 0,8 × libre de partida.

| Equipo | Escenario | Necesidad 49 h | Libre necesario con reserva | Libre hoy | Resultado |
|---|---|---:|---:|---:|---|
| Sensor1 | media | 36,6 GB | 45,8 GB | 126,6 GB | cabe |
| Sensor1 | p95 | 63,7 GB | 79,7 GB | 126,6 GB | cabe |
| Sensor1 | pico | 96,5 GB | 120,6 GB | 126,6 GB | **cabe sin limpieza**, con 6 GB de margen |
| Bastión (`/srv/cf-datos`) | tal cual | 3,3 GB | 4,1 GB | 79,6 GB | cabe |
| Bastión (`/srv/cf-datos`) | con segmentos .gz | 0,38 GB | 0,48 GB | 79,6 GB | cabe |

**Condiciones abiertas:**
1. Las salidas del supervisor del bastión siguen escribiéndose en `~/cyberflow-v2/`, que está en la raíz con 0,94 GB libres. **Hay que apuntarlas a `/srv/cf-datos` antes de las 49 h.**
2. La lectura completa de `vigilante-vips.jsonl` es un problema de RAM, no de disco. Sigue pendiente.
3. Los temporales del cierre en Sensor1 siguen siendo una cota no medida, de 20 a 56 GB dentro de la necesidad.

## 7. Lista de eliminación para aprobación

Fichero `lista-eliminacion-propuesta.tsv`, con una ruta absoluta por línea. **Nada se ha ejecutado.**

| Grupo | Contenido | Bastión | Sensor1 | Garantía |
|---|---|---:|---:|---|
| **A** | 40 `codigo-*` reconstruibles por equipo, más temporales propios | 2,745 GB | 2,748 GB | commit en GitHub y `VERSION` guardado |
| **A** | 2 `.tar` duplicados internos | — | 1,981 GB | contenido íntegro en sus carpetas |
| **B** | Copias del bastión de originales que siguen en Sensor1 | 7,432 GB | — | verificadas fichero a fichero contra el original |
| | **Total** | **10,18 GB** | **4,73 GB** | |

**No se propone eliminar:**
- la evidencia única no archivada;
- los 7 conjuntos archivados, hasta que exista la segunda copia;
- el CSV activo, los servicios, los journals, los respaldos EVE ni las carpetas de otros proyectos.

Con los discos ampliados, la limpieza **no es necesaria para las 49 h**. Es mantenimiento opcional.
