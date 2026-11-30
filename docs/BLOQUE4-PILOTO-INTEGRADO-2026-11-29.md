# Piloto integrado V2: acta de arranque y cierre en curso

> **Acta histórica.** Este texto documenta el estado al iniciar V4-a y conserva
> los pendientes de ese momento. El [resultado final observado](BLOQUE4-PILOTO-V4A-RESULTADO-2026-11-30.md)
> y la [matriz actualizada](MATRIZ-B1-B4-V4A-2026-11-30.md) sustituyen sus estados «en curso».

> **Resultado:** una sola generación, cierre completo rc 0 y dictamen formal
> `aprobada` para `piloto_final`. La duración, continuidad y deriva de 49 h
> permanecen pendientes. La auditoría adicional de anclas observadas encontró
> menos ventanas que las previstas estáticamente en ocho de 114 combinaciones;
> este límite se describe abajo y no se oculta detrás del dictamen formal.

## Alcance y versiones

La autorización cubre una sola ejecución de `programas/piloto-integrado.json`, 10 080 s de generación efectiva, sus márgenes de captura y el cierre completo V4-a. El ID es `V2-PILOTO-20261129T204311Z`. Es validación técnica separada de la captura definitiva; no autoriza las 49 h, ataques ni campañas A/B. Si el resultado falla o es indeterminado, este ID no se repite automáticamente.

La revisión de evaluación previa fue `8c1dc956ba2a0a58127044ca11c62aaaa2cecd11`. El código operativo desplegado es `92327419dd6a496222d32ad2c1031e728b5ae264`: solo añade el preflight del intervalo efectivo y rechaza reutilizar un ID; la lógica de evaluación de `8c1dc95` se conserva. Los diez hashes coinciden entre repositorio, bastión, Sensor1 y Clientes en `evidencias/bloque4/piloto-integrado-2026-11-29/version-programa-hashes.json`. El archivo de piloto tiene SHA-256 `21bf149d784908a54b8d7538d912722658968710090fb4af79ae8f04bba03245`; conserva seis perfiles, 14 bloques, semillas, niveles, pausas y guardas. El programa de 49 h sigue intacto, SHA-256 `3fc7b0331f9b0d89ce0ad2c00e305ad944739a262715d5600cda5c186016652c`.

El despliegue respaldó el código anterior como `codigo-8c1dc95-piloto-preflight-20261129` en los tres equipos. Los registros de transferencia, hashes y respaldos están en el directorio de evidencias indicado. La suite preparatoria terminó con 380 pruebas y 50 subpruebas correctas. Antes del lanzamiento, `comprobar_parado.sh` informó `parado: si` y cero fallos; los servicios permanentes V1 estaban activos.

## Puerta de arranque

El lanzador estableció el intervalo planificado del archivador desde `2026-11-29T20:43:11Z`, generación desde `20:48:22Z` hasta `23:36:22Z`, captura hasta `23:38:22Z` y tope de seguridad `2026-11-30T00:38:22Z`. Instaló en Sensor1 la exclusión V1 `*@2026-11-29T20:33:11+00:00/2026-11-30T01:45:41+00:00`; el original se respaldó en `/home/m4rk/cyberflow/configs/cyberflow.local.toml.antes-v2-20261129T204312Z`. El cierre verificará y ampliará su cobertura si las marcas reales lo requieren.

El preflight inicial y el del intervalo efectivo aprobaron 18/18 comprobaciones (`fallos: 0`). Incluyeron SPAN, interfaz y anillo, Suricata, EVE dedicada, servidor, Clientes, DC1, referencias, relojes, espacio y exclusión V1. El segundo preflight ocurrió antes de `v2ctl.py iniciar`; el código y la prueba dirigida comprueban ese orden. Los registros íntegros se conservan en el bastión y los resúmenes en `preflight-e-intervalo.txt`. Al inicio, el EVE dedicado tenía inodo `1966371`, 819 643 851 bytes y Sensor1 115 898 421 248 bytes libres.

El comando de lanzamiento fue:

```sh
cd ~/cyberflow-v2/codigo/operacion
CF_TIPO_EJECUCION=piloto_final bash lanzar_v2.sh piloto-integrado.json PILOTO 6
```

La generación empezó realmente el `2026-11-29T20:48:24.188473Z`. El preflight del generador registró cinco sondas correctas; la última terminó en epoch `1795985061.793605` y exigió no iniciar antes de `1795985301.793605`, 240 s después. El margen de captura anterior es 150 s y el final 120 s. La sonda queda registrada y separada del periodo útil. Los datos y originales siguen en los equipos del laboratorio. No se trasladan PCAP/EVE voluminosos por el cortafuegos mientras continúa la captura.

## Resultado de la ejecución y cierre V4-a

**Cierre en curso.** El manifiesto del generador declara `completa`, P1–P6 con código 0 y NTP de Clientes sincronizado. Las marcas reales del primer perfil y fin del generador son epoch `1795985304.320076` y `1795995385.633908`: **10 081,314 s** entre ellas, frente a 10 080 s efectivos programados. El archivador declaró `completa`: 2 088 PCAP y 950 747 592 B, EVE de 39 005 866 B, 0 huecos PCAP/EVE y 0 líneas EVE corruptas. Su SHA-256 de EVE es `af2134a86c0e586b30e1bf402c451856f1a581802e1d2e4339407f449414b7c7`; el del inventario, `a485251150e6a157ffe9d3a2164df7ae540b4046337e3f416ac3ad5fd58a5c97`. Primer y último paquete observados: epoch `1795985027.821302` y `1795995519.240933`.

**Intento fallido conservado.** La envoltura de medición preparada para V4-a esperó ambos manifiestos y a las 23:38:47 UTC llamó a `/usr/bin/time`, ausente en el bastión. Terminó rc 127 a las 23:38:50 **antes de iniciar `cerrar_v2.sh`**; `cierre.jsonl` no existía. Se conserva `cierre-v4a-control.txt` y `cierre-v4a-stdout.txt`. Comprobé la causa y ejecuté el cierre autorizado una vez mediante `medir-cierre-recuperado.py`, que registra tiempo, RSS local y espacio, sin cambiar criterios, carga ni datos. El primer paso real de `cerrar_v2.sh` fue `manifiestos ok` a las 23:40:56 UTC. El piloto no se repitió.

| Comprobación | Resultado | Evidencia | Límite o pendiente |
|---|---|---|---|
| Duración y 14 bloques | En curso | Generador, supervisor y manifiesto | Confirmar tiempo real de cada perfil, niveles, pausas y transiciones |
| Captura y referencias | En curso | PCAP/EVE, DC1, srv-dmz, sondeo, supervisión | Conciliar y comprobar pérdidas/continuidad |
| Extracción B1–B3 | Pendiente de V4-a | Cobertura, conciliación, ventanas, verificación | Medir anclas reales y paridad 40/40 |
| C1–C13 y C11b aplicables al piloto | Pendiente de V4-a | Criterios revisados y resultado global | Mantener aparte exigencias exclusivas de 49 h |
| Rendimiento y espacio | Pendiente de V4-a | Pasos estructurados, `/usr/bin/time -v`, muestreo de espacio | Tiempo, RSS, reintentos, hash de stats y pico temporal |
| Presupuesto de 49 h | Pendiente de tasas reales | Volumen por nivel y tamaños de fuentes/copias/referencias | Incluir margen y reserva; requiere revisión posterior |

## Procedencia y reproducibilidad

La carpeta pública `evidencias/bloque4/piloto-integrado-2026-11-29/` reunirá registros de texto, versiones, hashes y salidas saneadas. Los PCAP completos del espejo y del extremo, la EVE fuente, la captura DNS original y otros originales de laboratorio permanecerán privados: pueden contener tráfico ajeno a la población. El informe final identificará qué análisis puede repetirse con lo publicado y cuáles solo pueden cotejarse por hashes de originales privados. Ninguna prueba técnica sintética pertenece al conjunto de investigación.

La matriz única B1–B4, `PENDIENTES.md` y la matriz R1.x/R2.x se actualizarán con el resultado observado. El piloto no cierra por sí solo la continuidad, el volumen ni la supervisión de 49 h.
