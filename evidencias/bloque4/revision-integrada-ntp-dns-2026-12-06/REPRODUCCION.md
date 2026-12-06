# Reproducción de la revisión integrada

Usar un clon limpio del commit de esta entrega. Dependencias: Python 3.14.3 y pytest 9.0.3 (biblioteca estándar para sonda/auditor/extractor y reproducción DNS). Desde la raíz:

    python evidencias/bloque4/revision-integrada-ntp-dns-2026-12-06/reproducir.py

El script verifica SHA-256 de todos los archivos seleccionados y módulos modificados, recalcula relaciones DNS desde los paquetes proyectados y ejecuta las pruebas integradas e históricas. Los sockets/procesos son dobles; no usa SSH real ni genera tráfico. No se requiere acceso a originales privados para esta reproducción. Se registran resultados de la pasada en clon limpio por separado.

Se recalculan validación de adquisición/protocolo, preservación de incertidumbre, transiciones del supervisor completo, serie, controlador, vigía y decisión global de fallo; también las relaciones DNS publicadas. Los hashes/conteos de originales y fidelidad del saneamiento local se **cotejan** contra el registro publicado; no se recalculan sin acceso privado. Los tests de C10 y cierre ejercitan código real con sus fixtures; no vuelven a ejecutar la hora histórica.

Para custodios de los originales, con rutas de entrada de solo lectura y salida NUEVA:

    python captura/extraer_dns_revision.py RUTA_SEGMENTOS_SENSOR RUTA_REFERENCIA_DC1 SALIDA_NUEVA

Rechaza salida existente, formato no soportado, cabecera/registro/trama truncada y DNS relevante ilegible; no genera un resultado conforme parcial. El extractor compara candidatos antes/después y verifica identidad de los campos conservados. Se debe revisar el extracto antes de publicar, seleccionando explícitamente sus archivos. Los originales no se suben.

No ejecutar los CLI operativos contra equipos: el código integrado es candidato de revisión, no adoptado. Las pruebas no prueban capacidad, exactitud metrológica ni tiempos de parada reales.

Resultado desde clon limpio: [verificacion-clon.json](verificacion-clon.json), commit e3878bb, rc=0: 140 pruebas y 22 subcasos; 2520 paquetes y todas las relaciones DNS recalculadas. El commit posterior solo incorpora este registro, documentación y hashes; no cambia el código probado.
