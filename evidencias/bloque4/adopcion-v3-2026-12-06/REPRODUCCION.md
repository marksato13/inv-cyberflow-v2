# Reproducción sin red

Desde clon limpio del commit de publicación:

    python evidencias/bloque4/adopcion-v3-2026-12-06/reproducir.py

Solo biblioteca estándar; probado con Python 3.14.3. Requiere el código operativo del candidato incluido en el mismo repositorio. Verifica manifiesto, recalcula la duración y el dictamen no aprobado, 48 consultas NTP proyectadas, vigilancia completa observada y tabla 420→419+1. No ejecuta SSH, despliegue, sondas ni generadores. Resultado esperado: rc=0 y dictamen no_aprobado; rc=0 significa reproducción correcta, no aprobación del ensayo.

Para repetir únicamente las regresiones offline:

    python -m pytest tests -q -p no:cacheprovider

Prueba registrada en Windows: 495 passed, 12 skipped, 72 subtests passed. Los 12 omitidos son tests de comprobar_parado, aprobados con unittest Linux en los tres equipos. Los logs de compatibilidad incluyen nombres de tests, Python y retorno. No son cotas físicas ni mediciones de rendimiento del laboratorio.

Los scripts de despliegue y ejecutor técnico se publican como evidencia de lo ejecutado, **no deben ejecutarse para reproducir esta entrega**. El ejecutor original contiene el defecto documentado de no aplicar su máximo temporal al resultado final.

Verificado desde clon limpio del commit 27776d8: rc=0 y dictamen reproducido no_aprobado. [Registro](verificacion-clon.json). El commit posterior solo añade este registro y su referencia/hash.
