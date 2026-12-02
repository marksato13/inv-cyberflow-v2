# B4: comprobación temporal prospectiva del 2 de diciembre de 2026

## Alcance y fijación previa

Se autorizó **una** comprobación técnica de tres tandas, sin tráfico V2. ID `NTP-PROSP-20261202T214600Z-18dd03`. Antes de medir se fijaron [plan, T0 y cotas causales nulas](../evidencias/bloque4/tandas-prospectivas-2026-12-02/plan-fijado.json) a las 21:47:40 UTC: código `7bb9bc2ba7417fda4916c7762c228d096a1f2a65`, protocolo `temporal-prospectiva-v1` SHA-256 `e5f73218d72c377f79790da21c7e778e9838aa1c129ac37179ea59eb048d4cd0`, `vip_mismo_reloj`, `prospectiva_v1`, Sensor1→10.10.60.1, DC1→10.10.10.1, tandas 21:53, 21:54 y 21:55 UTC, ocho muestras por equipo a 4 s. Las cotas de marcas DNS, continuidad y deriva causal permanecieron `null`: esta medición no permite atribuir el desfase aparente C10 a reloj o captura.

## Despliegue y precondiciones

Se comprobó `parado:si` antes y después del despliegue; LAB-CLIENTES figuró apagada desde HV-DATA, sin encenderla. Se desplegaron ocho módulos en el bastión con [script de respaldo, cotejo y reversión](../evidencias/bloque4/tandas-prospectivas-2026-12-02/desplegar_bastion.py), conservando versiones previas en `/home/gadmin/cyberflow-v2/respaldos/NTP-PROSP-20261202T214600Z-18dd03`. El [manifiesto de código](../evidencias/bloque4/tandas-prospectivas-2026-12-02/manifest-codigo.json) y la [lectura final por equipo](../evidencias/bloque4/tandas-prospectivas-2026-12-02/hashes-equipos-final.json) acreditan los ocho hashes esperados en bastión y los hashes sin cambio de sonda y vigilante en Sensor1 y DC1. El preflight de parada, fuentes, A MASTER/B BACKUP, identidad de ambas VIP en el mismo `ntpd` de A y vigilantes quedó [registrado](../evidencias/bloque4/tandas-prospectivas-2026-12-02/resultado-saneado/identidad-preflight-evaluada.json). No se cambiaron relojes, fuentes ni C10.

Comando de la única ejecución, desde bastión:

```sh
python3 /home/gadmin/cyberflow-v2/codigo/operacion/ejecutar_tres_tandas_ntp.py /home/gadmin/cyberflow-v2/evidencias/NTP-PROSP-20261202T214600Z-18dd03 --t0 1796248380 --modo vip_mismo_reloj --regla prospectiva_v1
```

## Resultado y causa de la parada

| Tanda UTC | Evidencia | Incertidumbre total observada | Intervalo DC1−Sensor1 | Estado |
| --- | --- | ---: | ---: | --- |
| 21:53 | 8/8 por equipo, 8 pares, identidad válida y auditoría original | 0,227219 ms | [−0,679970; −0,227451] ms | Apta *aisladamente* para diagnóstico prospectivo; no decide la serie |
| 21:54 | 8/8 por equipo y 8 pares brutos; cálculo reproducido después del aborto | 0,247354 ms | [−0,710726; −0,216722] ms | Sin auditoría oficial; no aprueba la tanda ni la serie |
| 21:55 | Sin muestras | — | — | No ejecutada por parada |

El vigilante de Sensor1 detectó a las **21:54:29,839205531 UTC** una lectura local con bracket de **67 107 ns**, superior al máximo predefinido de **50 000 ns**. De 362 lecturas de Sensor1, la mediana fue 3 953,5 ns y una excedió el límite; DC1 registró 363 lecturas, mediana 4 710 ns, máximo 18 570 ns y cero alertas. El controlador anotó el [motivo](../evidencias/bloque4/tandas-prospectivas-2026-12-02/resultado-saneado/fallo.json) a las 21:54:30,081 UTC y abortó. El registro preserva ambas series, la vigilancia VIP y las instantáneas inicial, de primera tanda y de aborto. La alerta puntual del bracket no demuestra un ajuste de reloj ni una causa del desfase C10. Los [deltas de logs](../evidencias/bloque4/tandas-prospectivas-2026-12-02/resultado-saneado/eventos-aborto-recuperados-resumen.json) acotados por marcadores de inode/tamaño no mostraron coincidencias CARP/ntpd/step en los patrones consultados; ello tampoco certifica ausencia de todo evento posible.

**Dictamen prospectivo de la serie: NO APTA.** Falló la vigilancia y faltó la tercera tanda. La puerta histórica de **0,25 ms** daría `precision_condicionada` al evaluar cada una de las dos parejas aisladas, pero **la serie histórica completa tampoco aprueba** por aborto y tercera tanda ausente. No se reetiquetan los intentos anteriores, el piloto ni C10 formal ≤5 ms. No se repitió la medición para seleccionar una pasada favorable; la hora diagnóstica y las 49 h permanecen pendientes de autorización y preflight propios.

## Reproducción y límites

La [evidencia saneada](../evidencias/bloque4/tandas-prospectivas-2026-12-02/resultado-saneado/) contiene muestras brutas de ambas tandas, auditoría de la primera, vigilantes, identidad, instantáneas resumidas y [dictamen](../evidencias/bloque4/tandas-prospectivas-2026-12-02/resultado-saneado/dictamen-prospectivo.json). Desde la raíz del repositorio se recalcula sin consultar el laboratorio:

```sh
python evidencias/bloque4/tandas-prospectivas-2026-12-02/recalcular_publicado.py evidencias/bloque4/tandas-prospectivas-2026-12-02/resultado-saneado /tmp/dictamen-prospectivo-recalculado.json
```

La igualdad con la auditoría original se comprueba en campos estables de la primera tanda. La segunda es una reconstrucción *post aborto* de muestras conservadas; no se presenta como salida del auditor integrado. Los originales completos, registros de interfaces y logs íntegros A/B, instantáneas y respaldo del código permanecen privados en bastión bajo el ID y en `_originales_privados/`; [sus hashes](../evidencias/bloque4/tandas-prospectivas-2026-12-02/resultado-saneado/hashes-originales-privados.json) permiten cotejo, pero la identidad exacta del proceso y eventos sin sanear requieren acceso a ellos. El primer intento de recuperar deltas de logs falló en un `head -c 0`; se [conservó](../evidencias/bloque4/tandas-prospectivas-2026-12-02/recuperacion-logs-intento1-fallo.txt), se corrigió la lectura de tramo vacío y se recuperaron los deltas en solo lectura, **sin nueva tanda**.

La [parada global final](../evidencias/bloque4/tandas-prospectivas-2026-12-02/resultado-saneado/parada-final-meta.json) a las **22:00:12 UTC** devolvió `parado:si`, cero fallos y cero no verificados; Clientes apagada, procesos V2 ausentes y servicios V1 permanentes activos. Los [hashes públicos](../evidencias/bloque4/tandas-prospectivas-2026-12-02/SHA256SUMS.txt) permiten verificar esta publicación.
