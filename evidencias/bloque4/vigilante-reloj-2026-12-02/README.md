# Revisión sin nuevas mediciones: vigilante de reloj

El [informe](../../../docs/BLOQUE4-VIGILANTE-LECTURA-2026-12-02.md) distingue la lectura histórica lenta de un salto demostrado. La ejecución `NTP-PROSP-20261202T214600Z-18dd03` sigue **NO APTA**.

- `pruebas-dirigidas.txt`: 23 pruebas aprobadas, incluida la pareja histórica saneada.
- `pruebas-dirigidas-intento-windows-fallo.txt`: primer intento fallido por mock no portable de `CLOCK_MONOTONIC_RAW`, conservado.
- `pytest-completo.txt`: 441 aprobadas, 12 omitidas y 65 subpruebas aprobadas.
- `manifest-publicacion.json`: SHA-256 de código propuesto, pruebas, C10 intacto y muestra histórica.

Reproducción local sin equipos:

```sh
python -m unittest -v tests.test_vigilante_reloj_c10 tests.test_ntp_comun tests.test_regla_temporal_prospectiva
python -m pytest -q
```

La corrección permanece **sin desplegar**. No se ejecutaron nuevas sondas, tandas, captura ni tráfico V2.
