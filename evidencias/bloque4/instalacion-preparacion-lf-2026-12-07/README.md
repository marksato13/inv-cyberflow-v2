# Instalación del auxiliar `cf-preparacion-captura` en Sensor1 (07-dic)

**Actualización, 18:55 UTC.** Mark ejecutó el instalador LF (paso 5) como root y terminó con
`PREPARACION_CAPTURA_INSTALADA_VERIFICADA`. El relevo lo verificó por SSH como m4rk:

- el auxiliar tiene sha `d280be99…` y es root:root 0755;
- la regla es root:root 0440 y `sudo -n -l` muestra exactamente las tres órdenes;
- `sudo -n … comprobar` devolvió rc 0.

La salida de la instalación está en `estado/instalacion-lf-salida.txt`. La preparación única se hizo
después: `../preparacion-captura-2026-12-07/`.

Estado anterior, verificado a las 18:05 UTC: no estaba instalado, no se había hecho ninguna captura
y el intento único del auxiliar no estaba consumido.
## Qué pasó, en orden (no se sustituye nada)

| # | Paso | sha256 | Resultado |
|---|---|---|---|
| 1 | Auxiliar copiado a Sensor1 desde la **copia de trabajo de Windows** | `97d2702d…` (CRLF) | Shebang `#!/usr/bin/python3 -I\r\n`: no arranca en Linux. **Retirado; no usar** |
| 2 | `instaladores/instalar_preparacion_sensor.py` (root) | `b9b2e774…` | `visudo -c` global falló por `cyberflow-operacio` y `cyberflow-operacion` en 0640; retiró lo creado; respaldo `/var/lib/cyberflow-respaldos/PREP-CAPTURA-20261207-instalacion` |
| 3 | `instaladores/reanudar_instalacion_preparacion.py` (root) | `2ae68d40…` | Corrigió esos dos ficheros 0640→0440 con respaldo (`…-instalacion/reparacion-permisos`); `visudo -c` pasó; la validación `sudo -n … comprobar` falló por el CRLF del paso 1 (`Unknown option: -`); retiró auxiliar y regla |
| 4 | Auxiliar LF copiado desde el blob | `d280be99…` | Arranca en Sensor1 y rechaza sin root (`PermissionError root_requerido`, rc 1): shebang correcto (`estado/verificacion-auxiliar-lf.json`) |
| 5 | `instaladores/instalar_preparacion_sensor_lf.py` | `78c6ae2a…` | **Pendiente**: necesita root en Sensor1 |

Estados originales de esos pasos: `estado/`. La verificación en vivo de este relevo:
`estado/verificacion-en-vivo-20261207T1805Z.json`.

## Causa del CRLF y prevención

El blob publicado del auxiliar (`operacion/cf_preparacion_captura.py` en 3e13e3f) **siempre fue LF**
(`d280be99…`). `.gitattributes` (`* text=auto eol=lf`) normaliza el repositorio, pero la copia de
trabajo en Windows estaba en CRLF y git no la marca como modificada, porque al normalizarla coincide con
el blob. El paquete se armó copiando esa copia de trabajo y no el blob. Prevención:

- `operacion/empaquetar_desde_commit.py`: empaqueta desde `git show <commit>:<ruta>`, rechaza cualquier
  CR y escribe `MANIFIESTO.json` con commit y sha256.
- `tests/test_empaquetar_desde_commit.py`: rechaza un shebang CRLF, ignora una copia de trabajo sucia
  y comprueba que el auxiliar publicado en HEAD es el LF `d280be99…`. Hubo 4 passed.

No cambia ningún hash: el auxiliar instalable sigue siendo `d280be99…`, el mismo que espera el instalador LF.

## Qué instala el instalador LF (paso 5)

- Crea el respaldo nuevo `/var/lib/cyberflow-respaldos/PREP-CAPTURA-20261207-instalacion-lf`. Se para si ya existe.
- Instala `/usr/local/sbin/cf-preparacion-captura` como root:root 0755. Se para si ya existe.
- Escribe `/etc/sudoers.d/cf-preparacion-captura` como root:root 0440 con una sola línea:
  `m4rk ALL=(root) NOPASSWD: /usr/local/sbin/cf-preparacion-captura comprobar, /usr/local/sbin/cf-preparacion-captura capturar 30, /usr/local/sbin/cf-preparacion-captura parar`
- Ejecuta `visudo -cf` sobre la regla, `visudo -c` global y `runuser -u m4rk -- sudo -n … comprobar`.
  Si algo falla, retira el auxiliar y la regla que acaba de crear.
- Escribe `resultado.json` y `revertir.py` en el respaldo. `revertir.py` comprueba el hash y la regla,
  ejecuta `parar` y retira solo el auxiliar y la regla. Conserva el estado, el candado y la evidencia.
- No captura. No concede sudo general.

## Por qué no lo instaló el relevo

La cuenta `m4rk` por SSH tiene `(ALL : ALL) ALL` **con contraseña** (`sudo -n true` → «a password is
required»). Ninguna regla NOPASSWD existente permite escribir en `/usr/local/sbin` ni en
`/etc/sudoers.d`. Las reglas `cf-captura-acotada` y `cf-capturar` son otros auxiliares con otro filtro y
otro fin, y usarlas cambiaría lo publicado. No hay un mecanismo administrativo ya autorizado y no se
piden contraseñas. Lo ejecuta Mark como root en Sensor1.

## Preparación de captura (cuando esté instalado)

En el bastión, el arnés `revisiones/PREP-CAPTURA-20261207/operacion/preparacion_captura_real.py` se
actualizó al blob de HEAD (`beeffa96…`). La copia anterior (`c3d33e39…`) no tenía la comprobación
`fuera_plazo` (>40 s) y se conserva en `respaldo-20261207T180700Z/`. `integridad_captura.py` y
`contraste_dns.py` coinciden con HEAD.
