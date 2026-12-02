# Verificación de preparación prospectiva C10

Ejecución: pruebas locales sobre código y datos técnicos sintéticos; sin sondas nuevas, tráfico V2 ni despliegue.

- `python -m unittest tests.test_atribucion_c10 -v`: 13 pruebas, OK.
- `python -m unittest discover -s tests -p 'test_*.py' -v`: 384 pruebas, 12 omitidas, OK. Salida íntegra en `suite-completa.txt`.
- `operacion/revisar_criterios.py`: SHA-256 actual y HEAD idénticos, `f7caf1d899f0e2cb727fe03137492b940bdc21193b0732ddd70f9a9e39ebeb70`; sin diferencias en Git.
- Ejemplos `ejemplo-*.json` recalculables con `operacion/evaluar_atribucion_c10.py`; `resumen-ejemplos.json` contiene la referencia esperada.
- La tanda original de dos VIP sigue `no_pasa`: 0,251747608 ms > 0,25 ms; el adaptador conserva `estado_puerta_original` y no genera un dictamen C10.

Dos ejecuciones dirigidas iniciales durante la edición fallaron por un error de colocación de una prueba y por una expectativa duplicada en el caso prospectivo. Sus salidas completas no se conservaron. Se corrigieron los tests y se guardó la salida íntegra de la suite final. Esos fallos de desarrollo no son tandas NTP ni datos experimentales y no sustituyen ni alteran los intentos históricos.
