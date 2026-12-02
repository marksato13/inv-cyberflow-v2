# Tres tandas con vigilante corregido, 2-dic-2026

Ejecución única `NTP-PROSP-RELOJ-20261202T2345`, código `ca3697a`: **apta_para_diagnostico**, sin fallos ni insuficiencias. Tandas 23:48, 23:49 y 23:50 UTC: 0,245421886; 0,238637924 y 0,213425636 ms. Cada tanda conserva ocho muestras por host y auditoría; las tres registran `precision_condicionada` para la comparación histórica de 0,25 ms. No certifican C10 ni atribuyen causas.

Vigilante instalado con respaldo en bastión, Sensor1 y DC1; auditor instalado en bastión. `despliegue/despliegue.json` registra rutas y hashes antes/después. `plan-previo.json` se registró antes de las sondas; conserva 50 µs, 1,2 s, 100 ppm y cotas causales null. Identidad de VIP y preflight válidos; A MASTER/B BACKUP. Parada previa y final: `si`, cero fallos/no verificados, Clientes apagada y V1 activo. No hubo tráfico V2, hora dirigida, piloto ni 49 h.

Un intento previo de preparación falló al consultar localhost por SSH (Host key verification failed), antes de modificar código o medir. Se conservó el script original en `/tmp/cf-reloj-ejecutar.py` y el directorio `despliegues/NTP-PROSP-RELOJ-20261202T2343` en bastión. Se corrigió la consulta local; no fue una repetición de tandas.

Reproducir desde la raíz del repositorio:

```sh
python evidencias/bloque4/tandas-vigilante-2026-12-02/reproducir.py
```

Recalcula las tres auditorías y exige igualdad exacta del dictamen de serie. Originales privados completos en bastión bajo `evidencias/NTP-PROSP-RELOJ-20261202T2345` y copia local `_originales_privados/`, fuera de Git. Los logs completos e interfaces de pfSense requieren acceso privado para revisión independiente; se publican hashes, identidad saneada, eventos evaluados, muestras, vigilancia e instantáneas resumidas. El intento anterior NO APTO y C10 permanecen intactos.
