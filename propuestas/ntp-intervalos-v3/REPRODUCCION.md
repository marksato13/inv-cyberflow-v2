# Reproducción offline

Desde un clon limpio del commit enlazado en la entrega, en la raíz:

    python propuestas/ntp-intervalos-v3/reproducir.py

Python 3.14.3 y pytest 9.0.3 fueron usados. El modelo y unittest solo requieren biblioteca estándar; instalar pytest==9.0.3 para la suite histórica si falta. No requiere acceso a equipos ni PCAP privados. El script comprueba SHA-256, ejecuta 14 pruebas del modelo y los seis archivos de regresiones históricas, y sale con 0 únicamente si todo pasa. Las duraciones y rutas de pytest pueden variar; el resultado esperado es 14 OK y 76 passed, 8 subtests passed. No se inicia generación ni ningún ensayo real.

Entradas: fixtures explícitos en test_modelo.py; código y tests históricos del mismo commit. Salidas registradas: pruebas-modelo.json y pruebas-cadena-historica.json, con rutas locales sustituidas por etiquetas. Los logs contienen el comando y retorno reales. Se recalculan intervalos, propagación de incertidumbre, rechazo y decisiones simuladas; se vuelve a comprobar el comportamiento histórico mediante sus pruebas. No se recalculan aquí los paquetes, C10 real ni la hora histórica: su dictamen se conserva y su reproducción separada está en evidencias/bloque4/entrega-saneada-arranque-2026-12-06.

SHA256.json cubre los archivos seleccionados excepto el propio manifiesto. El commit fija también la dependencia de código histórico. La comprobación desde clon limpio se informa separadamente en la entrega.

Verificación registrada en [verificacion-clon.json](verificacion-clon.json): clon inicialmente limpio del commit 21310905745b41e6b36de6dc22656722632f53b5, rc=0, 14 pruebas del modelo y 76 regresiones/8 subcasos. El commit posterior añade únicamente este registro y su referencia/hash; no modifica el código probado.
