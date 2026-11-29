# Referencias vigentes C10 para la reproducción B1–B4

Estas **doce referencias completas** (tres por VD2, VD3, VD4 y VD6) resultan de reevaluar las entradas ya publicadas con el código del commit `ca6951525fb651cba135d70cabd0243b94cdcdfd`. No son nuevas capturas ni sustituyen los archivos `referencia/` históricos de r4, r5, r6, r7 o B3.

Orden de entrada: `bloque1/entradas-r4` → `bloque1/suricata-r5` → `bloque1/suricata-r6` → `bloque1/suricata-r7` → `bloque3/deduplicacion`. `operacion/generar_referencias_c10.py` copia esas capas a carpetas temporales y ejecuta `revisar_criterios.py`, `estado_global.py` y `dictamen_casos.py`; solo copia aquí `criterios-revisados.json`, `resultado-global.json` y `dictamen-casos.json`. `MANIFIESTO.json` conserva commit, SHA-256 de cinco programas, ruta/SHA-256/tamaño de **440 entradas**, hash de las referencias B3 anteriores y hash de cada una de las doce salidas. El campo `generado_utc` varía al regenerar; el reproductor compara los campos de criterio, dictamen y ocho casos, no impone identidad byte a byte de esa marca temporal.

La reevaluación da C10 falso y dictamen `no_aprobada` en VD2/VD3, C10 verdadero y dictamen `aprobada` en VD4/VD6, **solo con el alcance de verificación dirigida**. Las diferencias frente a las referencias anteriores son esperadas por la nueva medición estructurada de DC1; el registro previo `c10-precedencia-2026-11-29/reproduccion-predeterminada-antes.txt` las enumera y conserva el `GLOBAL NO SATISFACTORIO` que motivó esta publicación. Ningún resultado anterior fue forzado a coincidir.

Desde un clon limpio de `main`:

```text
python -X utf8 operacion/reproducir_dictamen.py
```

Debe terminar `GLOBAL SATISFACTORIO` (rc 0) con las cuatro ejecuciones y sus estados indicados. El comando emplea esta capa por omisión después de r5/r6/r7/B3.

Para reproducir el **dictamen histórico B3** se necesita también su código, no solo su referencia:

```text
git switch --detach 906cf994fa283177e6cf555bd1c9d94f3ccb69ae
python -X utf8 operacion/reproducir_dictamen.py
```

Para **r4**:

```text
git switch --detach 3755089e7a8ce449c713ed9d5cf76551296763a7
python -X utf8 operacion/reproducir_dictamen.py
```

Ambos comandos históricos terminaron `GLOBAL SATISFACTORIO` con sus archivos propios. En r4 la opción `--sin-complemento` todavía **no existía**: el primer intento con esa opción falló con rc 2 y se conserva junto al reintento válido. En la versión actual `--sin-complemento` selecciona entradas r4, pero su referencia no coincide con los criterios C10 vigentes; ese resultado se interpreta como diferencia de versión, no como fallo de los datos históricos. La reproducción completa desde PCAP/EVE filtrados usa además la release r4 y el procedimiento separado de `recalcular_desde_capturas.py`.
