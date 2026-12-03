# Preparación diagnóstica detenida, 3-dic-2026 UTC

La autorización comprendía una única generación diagnóstica de 3600 s. **No se inició generación ni captura diagnóstica.** La comprobación previa de versiones detectó ausente `/home/gadmin/cyberflow-v2/codigo/programas/diagnostico-c10-60m.json`, ruta requerida por el lanzador. No se declaró aprobado el preflight efectivo completo ni se iniciaron las tres tandas frescas. Pendiente: completar y cotejar el despliegue del programa revisado en las rutas operativas antes de retomar la preparación; no se evalúan captura, C10 ni atribución causal.

Se identificó LAB-CLIENTES mediante inventario vigente de HV-DATA: VMID 6, ruta `[datastore1] LAB-CLIENTES/LAB-CLIENTES.vmx`. Se encendió únicamente esa VM, inicialmente apagada. SSH accesible, versión base `078d3bf`; NTP inicialmente sin sincronizar durante el arranque y posteriormente `NTPSynchronized=yes`. No se cambiaron fuentes horarias.

`precondiciones-y-parada.txt` conserva consulta UTC, error de archivo ausente, hashes del lanzador y supervisor, sincronización y comprobador completo. Estado final: **V2 parado, cero fallos y cero no verificados; LAB-CLIENTES encendida sin generadores, V1 permanente activo**. No se encendió ninguna otra VM. No hubo hora dirigida, piloto, ataques ni 49 h. No se repitieron tandas.

Conteos diagnósticos: cero transacciones generadas, cero tramos ejecutados, cero muestras nuevas de sondas NTP. No hay intervalo efectivo de generación. Datos de esta preparación exclusivamente técnicos, fuera del conjunto de investigación. Las evidencias y dictámenes anteriores permanecen intactos.
