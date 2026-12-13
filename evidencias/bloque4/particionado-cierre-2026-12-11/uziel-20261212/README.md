# Evidencias de continuidad del cierre — Uziel281, 12-dic-2026

El único dictamen vigente está en [../DECISION.md](../DECISION.md). Esta carpeta contiene evidencia; no concede una aprobación paralela.

## Coordinación y alcance

La tarea existente MARK-CIERRE-001 se reasignó excepcionalmente a Uziel281 por autorización expresa de Uziel en este chat, sin usar credenciales de Mark. El evento remoto conservó responsable, estado, recursos y autorización anteriores: commit de coordinación 3cac77f7ceed4e53959c940ffb96d0bbaf7f35bd. Se reservaron todo V2, laboratorio y colaboracion/sesiones/MARK-CIERRE-001 en planificación. No se duplicó la tarea ni se liberó UZIEL-ACCESOS-001.

Checkout propio: /home/uziel/trabajo-cyberflow/v2-uziel-cierre-20261212; rama codex/uziel-cierre-20261212; base 916e79cc5dde8abea749b0f22e4e54ca02bcbb84. Código instalado final: 31f152f3eedd0ef7c826d5734fb9e40e48f572e6; capa sobre 43c2745, cuyo VERSION no se falseó. Solo se desplegaron los nueve archivos del manifiesto. Pruebas técnicas con entradas nuevas y SSH simulado; no se ejecutó cerrar_v2.sh sobre una ejecución viva.

## Pasivo y EVE

auditor-final-saneado.json contiene plan/fin/dictamen y estados sin las líneas originales. La comprobación actual de almacenes usa verificar_almacen y lee solamente la evidencia cerrada; no consulta pfSense ni relanza el auditor. Los originales y los intentos fallidos siguen en /srv/cf-datos/auditor-pasivo-cobertura-20261211-r1. La denegación inicial de lectura a uziel se resolvió mediante sudo nominativo de solo lectura, sin cambiar permisos.

eve-inspeccion-privilegiada.json contiene dispositivo/inodo, descriptor coincidente, flags, reglas efectivas pertinentes, espacio y tamaño de journal. No contiene eventos EVE, PCAP, credenciales ni configuración privada completa. logrotate se ejecutó únicamente con --debug: no hubo rotación, truncado ni reinicio de Suricata.

## Verificaciones nuevas e incidencias

- Cuatro pruebas nuevas: límite SQLite y conservación tras fallo, exclusión mutua, ambos lados del umbral de libre, timeout con RC 124. No se repitieron las 51 regresiones ni el cotejo Linux previo ya satisfechos.
- El primer arnés omitía CF_FALLO_PASO en su transporte falso y el bloque set -u terminó sin pasos. Se conserva incidencia-integracion-1.json; se corrigió el arnés, no los criterios.
- En el bastión, el bloque completo registró RC 74 en ambos cotejos porque /tmp no financiaba la cuota inicial y su reserva. El resto de pasos quedó en el registro. Se conserva integracion-intento2.json y su incidencia. No se redujo la cuota para aprobar esa ejecución.
- En staging propio de Sensor1 se validó la integración completa. Tras cambiar la raíz a común y ajustar la provisión independiente se comprobó también el bloque sobre código INSTALADO: diez pasos, RC 0, dos llamadas al wrapper, un análisis a la vez, 32 conexiones fabricadas. Esto prueba integración, no capacidad de 49 h ni población representativa de todos sus perfiles.
- El primer despliegue con cuota de 56,087 GB se preserva con sufijo .927b6fe; el presupuesto conservador posterior mostró déficit. Se mantuvo íntegra la provisión anterior y se fijó 1 GiB adicional, sin tocar criterios científicos.
- Una preparación de la actualización final se rechazó antes de respaldar por tratar incorrectamente como ausente el manifiesto ya instalado. No hubo cambios parciales en ese intento; el resultado se conserva en despliegue-rechazo-precondicion-31f152f.json. Se corrigió esa precondición usando el hash exacto previamente verificado y se completó la actualización.
- Los cuatro equipos tienen respaldo en /var/lib/cyberflow-respaldos/cierre-particionado-31f152f-20261212; el respaldo .927b6fe conserva la base 43c2745. instalar_overlay.py y coordinacion_despliegue.py documentan respaldo, instalación, verificación y reversión. No se necesitó revertir: todas las comprobaciones finales pasaron.
- El margen final de presupuesto es condicional a sus provisiones, no un techo medido de servicios. Los límites pendientes están en DECISION.md y presupuesto-v7.json.

## Reproducción acotada

Las pruebas nuevas se ejecutan con:
python3 -B -m unittest discover -s tests -p test_cotejo_acotado.py -v

El arnés integracion_cierre.py fabrica archivos en un temporal nuevo y extrae el bloque analítico real de operacion/cerrar_v2.sh. Su SSH falso ejecuta únicamente ese bloque local. No ejecutar el cierre operativo vivo para reproducirlo. Con cuota real más reserva necesita un montaje con ese libre disponible; un RC 74 en un montaje insuficiente es un resultado válido de rechazo. Mantener los resultados anteriores y usar otro nombre de salida por intento.

SHA256SUMS cubre los artefactos publicados de esta carpeta. Los hashes de originales privados están en auditor-final-saneado.json; esos originales no se incluyen y sus metadatos no reemplazan los bytes para una reauditoría completa.

## Parada y continuidad

El proceso pasivo original terminó; no se relanzó. Las pruebas nuevas, los transportes y los instaladores fueron síncronos y terminaron. Se conservaron servicios, históricos, originales y procesos ajenos. No se generó tráfico de prueba, capturas, 240 s, otra hora ni 49 h. El límite de 1.800 s del wrapper corresponde a cada cotejo offline, no a una autorización de captura.

La tarea permanece bloqueada con su reserva hasta completar los controles de preparación explícitos del dictamen. No se cierra como conforme global ni se retira una reserva por silencio.
