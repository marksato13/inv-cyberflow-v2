# Integración prospectiva de adquisición nativa en sonda NTP

No se desplegó ni se ejecutaron nuevas consultas NTP/tandas/hora. Se preserva V2-D60-20261203T050114Z y su no_aprobada.

La sonda usa cargar/leer de adquirir_reloj en ambos extremos. No hay fallback. Biblioteca esperada libcf_reloj.so; tipos int64_t[3] y retorno int. Serialización posterior. Conserva TX_SCHED/RX_SOFTWARE, comprobaciones de presencia y orden, origen, modo, leap/stratum, originate, t2/t3 y retardo. Una pausa entre consultas no se interpreta por sí sola como salto: se comparan los intervalos RAW que contienen las lecturas REALTIME.

Para W=delta REALTIME y RAW posible [L,U], residual=[W−U,W−L]. Se conserva el umbral operativo de 50000 ns: intervalo enteramente fuera implica discontinuidad demostrada respecto a ese umbral; cruce del umbral, bracket >50000 ns o RAW no creciente implica insuficiencia. Intervalo completamente dentro y brackets válidos permite continuar las comprobaciones NTP. Un fallo demostrado prevalece sobre bracket lento. No se sustrae overhead ni se seleccionan mínimos. La cota física de deriva durante consulta sigue desconocida (null): el umbral histórico no se promociona a garantía física. No se añade una tolerancia de deriva no justificada. Esta regla intervalar es prospectiva y requiere revisión; no reevalúa muestras históricas que carecen de extremos.

Rechazo conserva lo adquirido: i, RAW/REALTIME/RAW inicial/final, brackets, diferencia nominal, residual intervalar, TX/RX kernel, consulta/respuesta hex y origen. Si falla antes de adquirir un dato, ese campo no se inventa. En timeout se conserva adquisición inicial; no hay recepción válida que registrar. Error se mantiene para que auditor y controlador no cuenten la fila como válida. La sonda original perdió las marcas de la muestra histórica fallida: no pueden reconstruirse con esta corrección.

43 pruebas pasan: pausa entre extremos, adquisición lenta, salto con bracket lento, error antes de enviar, respuesta inválida con marcas retenidas; regresiones del vigilante/auditor/regla y controlador de aborto. El primer test de socket falló por MSG_DONTWAIT ausente en Windows; se corrigió el mock, sin cambiar producción. Ejecución reproducible sin red:

```
python -m unittest -v tests.test_sonda_adquisicion tests.test_ntp_comun tests.test_vigilante_reloj_c10 tests.test_regla_temporal_prospectiva tests.test_control_temporal_c10
```

Comandos operativos previstos, no ejecutados en esta revisión: sonda `python3 sondar_ntp_kernel.py IP --muestras 8 --intervalo 4 --inicio-epoch T`; vigilante `python3 vigilar_reloj_c10.py - --hasta-epoch FIN --adquirente nativo`; supervisor con CF_ADQUIRENTE_RELOJ=nativo, vip_mismo_reloj y prospectiva_v1. Antes de ejecutarlos se necesita despliegue conjunto, hashes de sonda/biblioteca/wrapper y preflight_nativo en ambos hosts. Las pruebas cubren lógica y control con fixtures; no acreditan la cadena real kernel/TX/RX bajo carga ni una nueva hora. Esa comprobación real queda pendiente de revisión/autorización. C10 y límites históricos intactos.
