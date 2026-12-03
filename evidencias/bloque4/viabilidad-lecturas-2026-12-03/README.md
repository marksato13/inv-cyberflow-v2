# Viabilidad del control local: análisis offline

[Propuesta para revisión](../../../docs/BLOQUE4-VIABILIDAD-LECTURAS-2026-12-03.md). No adopta otro protocolo ni cambia los 50 µs, C10, fuentes, prioridades o dictámenes históricos. No inicia mediciones.

Reproducir: `python evidencias/bloque4/viabilidad-lecturas-2026-12-03/reproducir.py`.

Lee seis series publicadas de tres fases nativas explícitas, conserva los intentos separados y publica sus hashes, recuentos, duración, mediana, máximo y todas las alertas. No extrapola probabilidades a partir de series censuradas al abortar. Los cinco ejemplos son aritmética sintética, fuera del conjunto de investigación; no implementan ni validan un nuevo controlador.

La arista histórica puede ser compatible con 100 ppm y seguir teniendo una lectura insuficiente bajo la regla vigente de 50 µs. Falta la muestra posterior: no se reinterpreta el intento como apto. Resultado histórico no_aprobada conservado.

Validación de esta entrega: reproducción exacta del JSON, cinco casos con aserciones, seis hashes de entradas publicados y comprobación de enlaces locales. No se repite la suite operativa porque no se modifica código operativo. El procedimiento de validación de una futura implementación está especificado en la propuesta; sigue pendiente.

La única consulta remota es comprobar_parado.sh con UTC: V2 parado, cero fallos/no_verificados, Clientes encendida sin generadores y servicios V1 activos. Fuentes privadas no necesarias para recalcular esta aritmética; sí limitan atribuir causas de planificación y autenticar la adquisición histórica. Ninguna traza nueva demuestra una causa del evento.
