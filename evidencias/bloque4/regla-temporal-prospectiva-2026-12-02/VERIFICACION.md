# Verificación técnica de preparación prospectiva

Alcance: pruebas locales sintéticas y estáticas; sin consultas a equipos, sin sondas, sin tráfico V2, sin despliegue. Los valores artificiales de tests no son cotas de laboratorio.

- `python -m unittest tests.test_regla_temporal_prospectiva tests.test_control_temporal_c10 tests.test_atribucion_c10 -q`: 37 pruebas, OK.
- `python -m unittest discover -s tests -p 'test_*.py' -v`: 396 pruebas, 12 omitidas, OK. Salida íntegra en `suite-completa.txt`.
- `operacion/revisar_criterios.py` conserva SHA-256 `f7caf1d899f0e2cb727fe03137492b940bdc21193b0732ddd70f9a9e39ebeb70` y no tiene diff.
- `historica_025` permanece por defecto. `prospectiva_v1` es un modo futuro sin despliegue; una tanda artificial de 0,30 ms conserva `estado_puerta_025_original=no_pasa` mientras comprueba solo aptitud estructural.
- La plantilla de fijación contiene `null` para todas las cotas: no se fijaron cotas físicas de laboratorio.
- Los originales del piloto, las tandas fallidas, las marcas y sus dictámenes no se modificaron.

La reproducción sintética demuestra lógica y procedencia, no estabilidad real de A/DC1/Sensor1, calidad de captura, C10 ni viabilidad de la hora. Antes de medir se requieren revisión de la regla, despliegue coordinado con respaldo/hash, parada y preflight efectivo; la hora necesita autorización separada.
