# C49 · Gestión independiente de la estación

**14 de diciembre de 2026, 19:34 de Lima. Bloqueado para lanzamiento.** El control del bastión se verificó sin captura. No hubo nuevo ID, consumo, generación, programación, ataque ni entrenamiento. Se conservan el dictamen anterior no_aprobada con RC 4, originales, respaldo de cachés e imagen de cuota. [Instalación y versiones](https://github.com/marksato13/inv-cyberflow-v2/blob/d0aa81eef0bf5522ae298b51f983653abcbdfac3/evidencias/bloque4/c49-instalacion-20261214/README.md) · [Mediciones saneadas](control.json) · [Verificación](revisar.py) · [Manifiesto](SHA256SUMS) · [Matriz](../../../docs/MATRIZ-B1-B4-V4A-2026-11-30.md).

## Qué se comprobó

- El agente interactivo y el observador permanecieron activos después de desconectar el cliente. La persistencia de usuario estaba habilitada. Las lecturas directas del agente aislado devolvieron RC 1 para el bus, RC 1 para la configuración de GitHub CLI y RC 255 para el cliente SSH antes de contactar con el sensor.
- Un proceso de gestión distinto, ejecutado por la cuenta del bastión sin TTY ni sesión SSH asociada, completó diez comprobaciones con RC 0. Incluyen servicios, persistencia, identidad, permiso de escritura declarado para dos repositorios, titularidad y cuatro identidades remotas. Se recuperó el recibo desde otra conexión. No se hizo una prueba de apagado del equipo ni una simulación de caída de energía. La unidad de diagnóstico ya terminó.
- Se registraron la respuesta de la persona responsable, su compromiso de atender la captura y el cierre hasta relevo aceptado y el latido del visor independiente. Ese visor dependía de una sesión SSH con el mismo origen que la estación. Se preparó un acceso local para la consola virtual y se comprobó que rechaza una sesión remota. El cambio de consola exige constatar la nueva presencia y la recepción del aviso antes de confiar en ella.
- El cotejo de SPAN agregó destino a 1 Gbit/s, MTU 9198, interfaz activa en modo promiscuo, servicios activos y edad del PCAP más reciente inferior a 15 s. Es una fotografía administrativa. El intervalo real exige sus propias comprobaciones.

## Ensayos y límites

El coordinador técnico congelado pasó 32 casos de vínculo, 28 de coordinación y 20 de auditoría pasiva con dobles. Se conserva un RC 2 de desarrollo del envoltorio modificado durante una prueba. El primer clon limpio presentó otro error en una lectura inmediata del candado. El escritor original redondea a tres decimales. Se aisló un caso en que la marca redondeada puede quedar en el futuro respecto al lector. No se registraron ambos instantes del error inicial, por lo que la explicación no es concluyente. La nueva prueba verifica el rechazo mientras la marca es futura y su aceptación al llegar a ella. No cambió el control operativo. Desde otro clon limpio pasaron las 32 y 28 pruebas. Las veinte de rotaciones ya satisfechas no se volvieron a ejecutar por un cambio exclusivo al banco del candado. No sumar repeticiones a los 80 casos ni extrapolar continuidad real.

Se verificó la sintaxis de una unidad sin reinicio automático, fuera de las rutas activas. Está sin instalar ni programar. El coordinador incorpora un consumo local y confirmación en el registro antes de entregar el único intento al lanzador. Ante consumo parcial, pérdida del descriptor o discrepancia se conserva el intento y no se vuelve a iniciar. La sesión del agente no tiene la capacidad de gestión de la unidad. Sigue pendiente su integración con los recibos de campo, la acreditación de la guardia independiente de la estación, el contrato real, la exclusión V1 y el preflight efectivo. Se conserva la versión instalada cbd6797.

## Reproducción

Desde la carpeta de este informe, con Python 3 y GNU coreutils

```bash
sha256sum -c SHA256SUMS
python3 -IB revisar.py
```

Se recalculan los conteos, la duración de la prueba de gestión, los extremos del ejemplo de redondeo y las relaciones de la proyección. Solo se cotejan los RC, el funcionamiento del canal y la procedencia de campo consignada. La reproducción completa del banco utiliza la herramienta de coordinación del repositorio privado. La revisión privada 7d39d4bce84caaf152e236f426beb9f3652940cf incluye código, instrucciones y manifiesto. Las identidades, rutas administrativas, registro de reservas, avisos, recibos íntegros y originales permanecen privados. Este corte no acredita continuidad de 49 h ni resultados del conjunto de investigación.
