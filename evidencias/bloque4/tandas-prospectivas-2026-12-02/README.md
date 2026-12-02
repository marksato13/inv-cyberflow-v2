# Tandas prospectivas: publicación técnica saneada

ID `NTP-PROSP-20261202T214600Z-18dd03`. [Informe y dictamen](../../../docs/BLOQUE4-TANDAS-PROSPECTIVAS-2026-12-02.md). La comprobación se abortó durante la segunda tanda; no hubo repetición. La serie es **no apta**. No hubo tráfico V2.

- `plan-inicial.json` y `plan-fijado.json`: protocolo, versión, ID, T0 y cotas causales `null`, registrados antes de medir.
- `manifest-codigo.json`, `hashes-equipos-final.json`, `desplegar_bastion.py`: versiones, respaldo y cotejo por bastión, Sensor1 y DC1.
- `resultado-saneado/`: muestras de las dos primeras tandas, auditoría original de la primera, vigilantes, identidad, instantáneas resumidas, fallo, parada y dictamen prospectivo. La segunda tanda se recalculó después del aborto y carece de auditoría original.
- `recuperacion-logs-intento1-fallo.txt` y `recuperar_logs_aborto.py`: preservan el error inicial de lectura de tramo vacío y el procedimiento posterior de solo lectura. Los logs completos son privados.
- `SHA256SUMS.txt`: hashes de los archivos públicos de este directorio, excluido él mismo.

Recalcular desde un clon limpio con Python 3:

```sh
python evidencias/bloque4/tandas-prospectivas-2026-12-02/recalcular_publicado.py evidencias/bloque4/tandas-prospectivas-2026-12-02/resultado-saneado /tmp/dictamen-prospectivo-recalculado.json
cmp /tmp/dictamen-prospectivo-recalculado.json evidencias/bloque4/tandas-prospectivas-2026-12-02/resultado-saneado/dictamen-prospectivo.json
```

Los originales completos y respaldos están bajo el mismo ID en el bastión y en `_originales_privados/` local, **excluido de Git**. La publicación incluye hashes de los originales, pero no los logs ni la configuración privada íntegra de pfSense; su inspección independiente exige acceso autorizado a ellos. `dictamen-preliminar.json` se conserva para trazar el proceso de análisis; el dictamen final es `dictamen-prospectivo.json`.
