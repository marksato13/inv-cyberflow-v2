# Registro de comprobaciones

- Regresión de selección: el par con puntuación antigua 0,20 ms pierde al aplicar 0,30 ms de cota completa frente al par de 0,23 ms; se mantiene la aserción del par elegido.
- Serie sintética: cobertura íntegra da `condicionada_no_certifica`; tanda ausente, hueco, falta de extremo, salto local y cambio de refid dan `no_pasa` o problemas estructurados.
- CLI de alarma: el intento real 17 guarda su JSON y sale con rc 3 al usar `--exigir-tanda`.
- Diagnóstico por transacción: prueba sintética confirma cancelación de offset constante en ΔRTT.

La primera prueba CLI dentro de pytest falló el 30-nov a las 16:23:50Z: Windows devolvió `OSError: [WinError 6] Controlador no válido` al duplicar el identificador de **stdin heredado** por `subprocess.run`. Cambiar solo `stdout/stderr` a `DEVNULL` dejó el mismo fallo a las 16:24:04Z. Se corrigió el arnés pasando también `stdin=DEVNULL`; no se quitó ninguna aserción ni se alteró el CLI probado. Se conservan `dirigidas-fallo1-*` y `dirigidas-fallo2-*`. La pasada posterior `dirigidas-correctas-*` dio **8/8**.

La [suite completa final](suite-resumen.json) terminó con rc 0: **392 pruebas y 53 subpruebas**, 77,84 s de pared (77,67 s registrados por el plugin); `suite-resultados.tsv` enumera cada caso. La primera pasada completa, también correcta antes del último ajuste estructural, se conserva como `suite-antes-ajuste-final-*` (67,13 s). La [pasada dirigida final](dirigidas-final-resumen.json) dio 8/8 tras ese ajuste. El plugin cuenta 445 resultados aprobados en total. Los informes registran `afc4de0` como commit base y `arbol_con_cambios=true`, pues se ejecutaron antes del commit de esta revisión.

El vigilante se transmitió a bastión, Sensor1 y DC1 con SHA-256 idéntico `94fdffeb1d77fda051c1dcb159517860a9a1b282d53f3c808be0ed8d00dce8c7`; la prueba de 8 s produjo rc 0 en ambos, 9 lecturas por host, cero alertas y hashes de cada JSONL conservados en `vigilante-smoke-rc.txt`. No se ejecutaron nuevas tandas NTP ni tráfico V2.
