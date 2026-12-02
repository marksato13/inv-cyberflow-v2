# B4: errores de inspección y estado de Clientes

**Alcance, 2026-12-02 00:43 UTC:** revisión del comprobador de parada y nueva lectura de acceso a HV-DATA. La observación A/B, el piloto, el respaldo íntegro de DC1 y el origen Ansible se conservaron sin repetir ni aplicar. No se generó tráfico V2.

## Defecto y corrección

En `comprobar_parado.sh`, `pgrep ... || true` en bastión convertía tanto el retorno **1** (sin coincidencias) como los retornos **>1** (error) en salida vacía y resultado `ninguno`. Sensor1, Clientes y srv-dmz tenían el mismo riesgo con `pgrep ... || echo NINGUNO`; la consulta DNS de DC1 ocultaba el retorno de `systemctl` mediante `| wc -l`. El anillo de Sensor1 se inspeccionaba mediante `ls | head`, que también podía ocultar un fallo de enumeración.

El [código corregido](../operacion/comprobar_parado.sh) clasifica `pgrep` retorno 0 con salida como proceso demostrado, retorno 1 como ausencia y cualquier otro retorno, o retorno 0 sin detalle, como `no_verificado`. Preserva código y diagnóstico en JSON. Cada consulta remota comprueba su propio retorno SSH/comando. Las consultas a `systemctl`, anillo y versión dejan la misma distinción: servicio inactivo demostrado es `fallo`; consulta que no se pudo efectuar es `no_verificado`. No queda una alternativa ni tubería que convierta un error en `ninguno`. Un fallo demostrado prevalece sobre otra evidencia insuficiente; ambos contadores siguen visibles y cualquier estado distinto de `si` retorna 1.

Pasaron [siete pruebas dirigidas](../evidencias/bloque4/comprobador-parada-2026-12-02/pruebas-dirigidas.txt): ausencia, proceso presente, error local, fallo simultáneo con nodo no verificado, error remoto de `pgrep`, error de `systemctl` de DC1 y error de servicios de Sensor1. La copia operativa en bastión tiene SHA-256 `8abd58dec9a3c54c2ea24049c8986a37b3ed7e0114a46de30d93c48562ee4db5`, con respaldo de la versión anterior y del ajuste intermedio ([hashes y comandos](../evidencias/bloque4/comprobador-parada-2026-12-02/hashes-y-comandos.md)).

## Resultado real y Clientes

La [ejecución desde la ruta desplegada](../evidencias/bloque4/comprobador-parada-2026-12-02/parado-desplegado.jsonl) sigue dando **`parado:indeterminado`, 0 fallos demostrados y 1 nodo no verificado**. Bastión, Sensor1, srv-dmz y DC1 no mostraron V2; `ppi-motor-capture`, Suricata y limpieza V1 estaban activos, con PCAP reciente. Clientes devolvió `No route to host` en `10.10.20.20:22`, no una lectura de procesos.

El inventario exportado identifica históricamente `LAB-CLIENTES` en `esxi-hv-datos` con VMID 6 y dos NIC `vmxnet3` en `PG-VLAN20-CLIENTES`; el core transporta VLAN 20 por ambos enlaces actuales del host. **No se confirmó el VMID vigente, energía ni NIC actuales:** el host responde por HTTPS desde bastión pero rechaza TSM-SSH con `Connection refused`; desde la estación no hay conexión TCP/443 al Host Client. La herramienta de navegador detuvo la inspección porque no pudo establecer con certeza la URL actual. Véase el [registro saneado de acceso](../evidencias/bloque4/comprobador-parada-2026-12-02/acceso-hv-data.txt). No se encendió la VM ni se alteró su red.

**Intervención administrativa necesaria:** habilitar temporalmente TSM-SSH en **HV-DATA `172.17.25.3`** desde su consola o Host Client accesible al administrador, y avisar; el bastión ya tiene configurado `root` y la clave `francos-red-export`. Como alternativa, facilitar una sesión administrativa de lectura de ESXi accesible desde bastión. Con esa vía, consultar `vim-cmd vmsvc/getallvms` para obtener VMID vigente, `power.getstate`, `get.summary` y `device.getdevices`. Si la VM está apagada, registrar la lectura **sin encenderla**; si está encendida, comprobar NIC, portgroup, IP y ruta, recuperar solo el acceso necesario con respaldo y verificar procesos internos. Después repetir la parada global. Hasta entonces, Clientes y la parada global permanecen indeterminados.

El hash activo de `chrony.conf` en DC1 continúa `113fe862fa38aa7f3c7ed3eb9e3ed6302e590eb0b4702562788e9ebd0d90c520`. Se conserva el [respaldo y plan de reversión](BLOQUE4-CLIENTES-RESPALDO-DC1-2026-12-01.md); no se aplicó el cambio de fuente. A MASTER/B BACKUP no recibieron operaciones ni nueva serie de observación. La hora dirigida, otro piloto y las 49 horas no se iniciaron.

## Nueva consulta tras anunciarse acceso administrativo

A las **01:07:27 UTC del 2-dic**, el bastión volvió a consultar `esxi-hv-datos`: TCP/443 abierto, TCP/22 aún `Connection refused` ([registro](../evidencias/bloque4/comprobador-parada-2026-12-02/consulta-acceso-0107.json)). No hay `govc` ni perfil administrativo configurado en la estación o bastión, y la estación no llega a la red de gestión. Por tanto, la disponibilidad anunciada no corresponde todavía a una sesión administrativa utilizable por esta vía. No se debe inferir VMID, energía ni NIC vigentes del VMID 6 histórico.

El [comprobador repetido](../evidencias/bloque4/comprobador-parada-2026-12-02/parado-0107.jsonl) mantuvo **`indeterminado`, 0 fallos demostrados, 1 no verificado (Clientes)**; V1 siguió activo. DC1 mantuvo el mismo hash activo. Sigue pendiente que el administrador habilite TSM-SSH en `172.17.25.3` o indique una sesión Host Client/API de lectura accesible desde bastión. No se encendió `LAB-CLIENTES`.
