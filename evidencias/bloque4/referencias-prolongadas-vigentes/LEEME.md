# Referencias vigentes tras la evaluación longitudinal

Las doce referencias de VD2, VD3, VD4 y VD6 se recalcularon desde las entradas públicas r4 → Suricata r5/r6/r7 → B3, con el código del commit `1ee111c705096d7e971a9c03ce6dd4ff148ff9d1`. Son **reevaluaciones de verificaciones dirigidas cortas**, no una captura de 49 h ni evidencia de continuidad prolongada. El código actual cambia la descripción de los pendientes C7/C9/C11/C12/C13 y trata la ausencia de `exclusion-v1.json` como insuficiencia; conserva C10. Los dictámenes son VD2/VD3 `no_aprobada` y VD4/VD6 `aprobada`, siempre con alcance corto.

`MANIFIESTO.json` documenta el commit, SHA-256 y tamaño de nueve programas, 440 entradas con ruta/hash/tamaño, las referencias B3 previas y los doce archivos de salida. `generado_utc` cambia al repetir. El generador opera sobre copias temporales y no modifica ninguna entrada ni referencia histórica:

```text
python -X utf8 operacion/generar_referencias_c10.py --salida <carpeta_vacía>
```

Desde un clon limpio de esta versión, `python -X utf8 operacion/reproducir_dictamen.py` aplica esta capa por omisión y debe terminar `GLOBAL SATISFACTORIO`. Para reproducir la versión C10 anterior se usa el commit `e5b5de0c89db57db9d7d8555c63b52b1990a734c` con su comando predeterminado; su propia capa `referencias-c10-vigentes/` permanece publicada. Para B3 y r4, véanse los commits y comandos en `referencias-c10-vigentes/LEEME.md`. Comparar una referencia antigua con código actual puede producir diferencias legítimas de versión: no se fuerzan dictámenes anteriores.
