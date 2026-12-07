# Indice de evidencia

| Conclusion | Evidencia |
|---|---|
| Correccion y tecnica <=240 s | [Arnes R2](../arnes-v3-r2-2026-12-06/README.md), nueve regresiones; [fallo anterior](../adopcion-v3-2026-12-06/INFORME.md) |
| Plan, comandos, intervalos y parada | [ejecucion.json](ejecucion.json): hora, lanzamiento, manifiestos, supervisor, vigia, invalidaciones y cierre |
| Candidato y hashes por equipo | [versiones.json](versiones.json), manifiestos/compatibilidad enlazados y temporal.json/control/hashes-remotos.json |
| 14 tandas y veto DC1: timeout/RATE/TX anterior | [temporal.json](temporal.json): tandas, muestras, decisiones y registro del supervisor |
| Vigilantes conformes hasta parada | temporal.json/vigilantes: 1678 lecturas por equipo |
| 263 transacciones, todas T1 | [conteos-entradas.json](conteos-entradas.json), criterios.json/conciliacion |
| C10 fallido: 16.794 ms y DNS sin cobertura inicial | [c10-entradas.json](c10-entradas.json), [criterios.json](criterios.json) |
| Dictamen no aprobado, cierre y pendientes | ejecucion.json/resultado-global, pasos-analisis, cierre; criterios.json |
| V2 parado, V1 activo, Clientes sin generadores | ejecucion.json/hora/parada-final-integrada.json |
| 420/419 historicos y exclusion de una sonda | [Tabla historica](../adopcion-v3-2026-12-06/dns-420-a-419.json), distinta de los 86 DNS nuevos |
| Reproduccion y limites | [REPRODUCCION.md](REPRODUCCION.md), [script](reproducir.py), [resultado esperado](resultado-esperado.json) |
| Integridad de entrega | [SHA256.json](SHA256.json) |

El informe identifica la ejecucion; el commit fija su entrega. Los hashes de originales en temporal.json no implican que esos contenidos privados esten publicados.
