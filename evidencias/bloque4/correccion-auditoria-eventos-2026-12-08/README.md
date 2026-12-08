# Corrección `auditoria_eventos_v2` y verificación complementaria de HORA-INT-20261207 (8-dic-2026)

El informe completo está en [`docs/BLOQUE4-AUDITORIA-EVENTOS-49H-2026-12-08.md`](../../../docs/BLOQUE4-AUDITORIA-EVENTOS-49H-2026-12-08.md).
El dictamen histórico de la hora **no cambia**: `no_aprobada`. Su evidencia sigue intacta en [`../hora-integrada-2026-12-07/`](../hora-integrada-2026-12-07/README.md).

| Fichero | Contenido |
|---|---|
| `reanalisis-eventos-hora.json` | Proyección del reanálisis posterior, marcado `dictaminal: false`. Para cada registro de A y B, desde los marcadores `inicio` y `hora-inicio`, recoge: <ul><li>comprobaciones de identidad inicial;</li><li>rotaciones seguidas;</li><li>índice de tramos (fichero, inode, rango, líneas, marcas de tiempo, SHA-256 del contenido);</li><li>verificación del almacén;</li><li>dictamen de las ventanas [P, H+156] y [D, H+156];</li><li>igualdad de la ventana filtrada de las 20:14 con la copia de las 20:54.</li></ul> No contiene líneas de registro. |
| `reanalisis_eventos_hora.py` | Script que lo generó. Necesita los brutos privados. |
| `procedencia-brutos-pfsense.json` | SHA-256 de los listados, del tar y de cada fichero extraído de A y B. Los brutos no se publican. |
| `vinculo-temporal-hora.json` | `vinculo_temporal_v1` aplicado a la hora: t0 real por perfil, retrasos, guardas y conteo perfil×tramo con t0 real frente al conteo con D nominal. |
| `calcular_presupuesto_49h.py`, `presupuesto-49h.json` | Presupuesto de 49 h por equipo y escenario. Las medidas y su procedencia están en las constantes del script. |
| `pruebas-offline.json` | Medidas de la prueba de 49 h y resultado de las pruebas en el portátil, el bastión y Sensor1. |
| `reproducir.py` | Reproducción (ver abajo). |
| `SHA256SUMS` | Hash de cada fichero de este directorio. |

## Reproducir

Desde un clon del repositorio:

```
python evidencias/bloque4/correccion-auditoria-eventos-2026-12-08/reproducir.py           # incluye 49 h (~3 min)
python evidencias/bloque4/correccion-auditoria-eventos-2026-12-08/reproducir.py --rapido  # sin 49 h
```

`reproducir.py` comprueba:

- los hashes de `SHA256SUMS`;
- la continuidad de la cadena de tramos de cada registro;
- las ventanas `sin_eventos`;
- que `vinculo_temporal_v1` y el presupuesto recalculados sobre la evidencia publicada coinciden con lo publicado;
- las pruebas offline del auditor (rotaciones, fallos, límites, bucle remoto y 49 h) y del vínculo temporal.
