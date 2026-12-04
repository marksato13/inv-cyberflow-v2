# OBS-V2-20261204-R1: preparación detenida

Autorización: despliegue con respaldos/hashes, 600 s sin generadores y solo después de aprobar tres tandas frescas y hora integrada. No 49 h. **La secuencia se detuvo en la comprobación de hashes anterior a cualquier instalación.**

El bastión pasó su inspección; en Sensor1, `operacion/vigia_v2.py` tiene SHA-256 `3e1f95faf044eed077ea3d3c73ec982740fe94cda3ec0e2d5aa697b080c8b483`, distinto del anterior previsto y del nuevo. Coincide íntegramente con el archivo histórico del commit `1ee111c705096d7e971a9c03ce6dd4ff148ff9d1`; no es evidencia de modificación desconocida. La diferencia frente al anterior previsto incorpora la integración temporal (import, parada/invalidación y argumento de directorio temporal). Se conserva en diferencia-historica.patch.

El lanzador `operacion/lanzar_v2.sh:208` ejecuta Vigía desde el bastión. No se infiere de esta copia antigua de Sensor1 que los intentos anteriores carecieran de control temporal. No se modifica ningún dictamen histórico. La comprobación de DC1 todavía no se alcanzó.

No se crearon respaldos nuevos ni se sobrescribió código: la fase previa inspecciona todos los objetivos antes de crear respaldos o instalar. Se conservaron los originales y los respaldos previos. Solo se transfirieron paquete/manifiesto/script a /tmp y se extrajo la preparación a un directorio nuevo del bastión. El paquete no se publica como duplicado; el manifiesto identifica 19 fuentes reproducibles desde el commit 22fd761.

La comprobación final confirma parado:si, 0 fallos y 0 no verificados; servicios V1 activos, anillo actualizado y LAB-CLIENTES encendida sin generadores. No hubo 600 s, tandas nuevas ni generación experimental. Intervalos UTC exactos en resultado.json. Logs completos de estas consultas en comandos.jsonl; no contienen credenciales ni datos de investigación. Los originales permanecen también en `/home/gadmin/cyberflow-v2/diagnostico-c10/OBS-V2-20261204-R1`.

Reproducción offline desde un clon con historia Git:

```sh
python evidencias/bloque4/observacion-v2-real-2026-12-04/reproducir.py
```

Siguiente preparación propuesta: inventario por función/equipo y manifiesto previo que reconozca explícitamente esta copia histórica, inspección restante de DC1, respaldos íntegros y sustitución coordinada del conjunto revisado. El manifiesto anterior no debe cambiarse retrospectivamente. Cualquier siguiente intento usará ID nuevo tras revisar esta detención; no se relajan 50 µs, 100 ppm, 1,2 s ni los criterios. Despliegue y validación real siguen pendientes.
