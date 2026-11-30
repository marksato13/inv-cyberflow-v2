# Sondas NTP preparatorias: reproducción

Los JSON `kernel-sensor-*` y `kernel-dc1-*` son salidas originales; se publican también los intentos fallidos 1–17. Los archivos `kernel-auditoria-intento*.json` son primeras evaluaciones. Los `kernel-auditoria-revision-intento*.json` corrigen la suma de deriva de **ambos** relojes. `kernel-alineado-evaluacion-condicional-intento12.json` usó un indicador manual de continuidad: es exploratorio, no una verificación aprobada. Nada de este directorio pertenece al conjunto de investigación.

Desde un clon limpio del commit que contiene este documento:

```bash
for n in 13 14 15 16 17; do
  python operacion/auditar_ntp_kernel.py \
    evidencias/bloque4/ntp-c10-preparacion-2026-11-30/kernel-sensor-alineado-intento$n.json \
    evidencias/bloque4/ntp-c10-preparacion-2026-11-30/kernel-dc1-alineado-intento$n.json \
    /tmp/kernel-auditoria-revision-intento$n.json
  cmp /tmp/kernel-auditoria-revision-intento$n.json \
    evidencias/bloque4/ntp-c10-preparacion-2026-11-30/kernel-auditoria-revision-intento$n.json
done
python -m pytest -q tests/test_ntp_comun.py
sha256sum -c evidencias/bloque4/ntp-c10-preparacion-2026-11-30/MANIFIESTO-SHA256.txt
```

La sonda de tráfico exclusivamente NTP, si se repite en una preparación futura autorizada, requiere Python 3 en Linux y marcas `SO_TIMESTAMPING` disponibles:

```bash
python3 operacion/sondar_ntp_kernel.py 10.10.10.1 --muestras 8 --intervalo 4 --inicio-epoch <epoch-UTC-comun>
```

Se debe lanzar en Sensor1 y DC1 con el mismo epoch, conservar ambas salidas y códigos, y auditar el par. Una sola tanda favorable **no** valida el intervalo completo ni autoriza tráfico V2. La cota de 1 000 ppm por reloj y la continuidad de la referencia precisan supervisión durante cualquier ejecución posterior.
