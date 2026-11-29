# Referencias vigentes con entradas longitudinales parciales

Capa de reevaluación de VD2/VD3/VD4/VD6 desde las entradas públicas r4 → Suricata r5/r6/r7 → B3. El código de procedencia es el commit `9511bd18bb1b4903afb046aef69dda7a588f80ac`; `MANIFIESTO.json` incluye SHA-256/tamaño de nueve programas, 440 entradas, referencias B3 y doce salidas (**473 hashes**). Se generó sobre copias temporales con `python -X utf8 operacion/generar_referencias_c10.py --salida <carpeta_vacía>`.

Esta versión hace conservadora la evaluación de un `programa.json` parcial o mal formado. Las cuatro entradas publicadas son verificaciones cortas y no cambian semánticamente respecto de la capa anterior `referencias-prolongadas-vigentes/`: los doce resultados coinciden al omitir `generado_utc`, que varía en cada reevaluación (`comparacion-referencias-v1-v2.json`). VD2/VD3 siguen `no_aprobada`; VD4/VD6, `aprobada`, con alcance corto. Ninguna certifica 49 h.

Desde un clon limpio de esta versión, `python -X utf8 operacion/reproducir_dictamen.py` debe terminar `GLOBAL SATISFACTORIO`. Para reproducir la primera lógica prolongada, usar el commit `586ce9644e361b798cb81697623f876d9ccb6539` y su comando predeterminado. Para C10 anterior, `e5b5de0c89db57db9d7d8555c63b52b1990a734c`. Las capas y comandos de B3/r4 están en `referencias-c10-vigentes/LEEME.md`. Todas las referencias anteriores permanecen intactas.
