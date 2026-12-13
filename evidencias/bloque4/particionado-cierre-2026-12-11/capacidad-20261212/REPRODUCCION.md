# Reproducción y alcance

## Verificar sin repetir ensayos

Desde un directorio nuevo, usar el SHA de la entrega enlazada con el dictamen. No sustituirlo por el HEAD futuro de la rama. Dependencias para la revisión numérica y de hashes en Linux o Windows, Git y Python 3.11 o posterior, biblioteca estándar. En Windows los ejemplos de shell se pueden ejecutar en Git Bash. El repositorio puede requerir acceso GitHub.

```bash
git -c core.autocrlf=false clone --single-branch --branch codex/b4-capacidad-20261212 https://github.com/marksato13/inv-cyberflow-v2.git b4-revision
cd b4-revision
git rev-parse HEAD
git status --porcelain
D=evidencias/bloque4/particionado-cierre-2026-12-11/capacidad-20261212
python3 -B "$D/presupuesto.py" --verificar
python3 -B "$D/presupuesto.py"
(cd "$D" && sha256sum -c SHA256SUMS)
git status --porcelain
```

Para fijar un SHA distinto del HEAD descargado usar `git switch --detach "$SHA_ENTREGA"` antes de verificar. Se espera árbol limpio al inicio y fin, RC 0 de verificación, dictamen bloqueado y el mismo objeto [presupuesto](presupuesto.json). La salida por defecto se puede redirigir a un archivo nuevo fuera del clon. La comprobación usa los [173 hashes previos](../resolucion-20261212/SHA256SUMS) y el [manifiesto actual](SHA256SUMS), compara el pico de las muestras con cada resumen, restaura en memoria únicamente el prefijo saneado `{BASE}` para cotejar los SHA de los JSON originales y valida denominadores. No se vuelve a ejecutar el programa de 49 h ni la muestra completa.

El doble de `presupuesto.py` llama a [presupuesto_vivo.py](../../../../operacion/presupuesto_vivo.py) y [plan_cierre.py](../../../../operacion/plan_cierre.py) del repositorio. Comprueba admisión numérica de la proyección, rechazo del libre de hoy, aceptación exacta del umbral, rechazo de un byte menos y neutralidad de 4096 B ya consumidos y pagados. Los puntos de montaje y dispositivos de ese doble son ficticios. En la primera validación local Windows rechazó las rutas POSIX del doble. Se corrigió la construcción con la raíz nativa sin tocar el validador. La primera recogida de salidas se detuvo ante un prefijo local. Se sustituyó solo ese prefijo en las mismas salidas, sin volver a ejecutar los cotejos.

## Cotejos que ya estaban resueltos

[Uziel, informe original](../resolucion-20261212/README.md) · [plan virtual](../resolucion-20261212/planificacion-49h-sin-red.json) · [entradas r2](../resolucion-20261212/resultados/sensor/cierre-bin-20261212/fixture-49h-r2/ENTRADAS.json) · [ejecución completa](../resolucion-20261212/resultados/volumen49h-r2/resultados.json.gz) · [recursos](../resolucion-20261212/resultados/volumen49h-r2/resumen-recursos.json) · [denominadores](../resolucion-20261212/denominadores-brutos-y-contraste.json) · [regeneración byte a byte](../resolucion-20261212/resultados/reproduccion-entradas-byte-a-byte.json) · [comandos históricos](../resolucion-20261212/REPRODUCCION.md)

El programa de 176400 s virtuales con latencia cero y éxito inyectado modeló 36181 conexiones TCP, 2356366317 B de carga, 4097362 paquetes de extremo y 8194724 tramas de Sensor1. Se cotejaron 36178 conexiones y 4097286 eventos con la guarda original de 2 s. Los otros 76 eventos y tres conexiones siguen contabilizados fuera de la intersección. Discrepancias 0. Se conservan también la [partición de 60 MB](../resolucion-20261212/resultados/excepcional-r2/) y las insuficiencias de escenarios anteriores.

| Recorrido completo secuencial | Tiempo s | Vm KiB | RSS KiB | SQLite final B | Journal máx. B |
|---|---:|---:|---:|---:|---:|
| Copias |1208,909|503200|493268|2701557760|22032|
| Extremo |1150,770|326176|318556|1866788864|17936|

Los tiempos secuenciales suman 2359,679 s. Cada cotejo conserva 1800 s y 4000000 KiB de memoria virtual. La base de cuota es 2701579792 B, el mayor final más journal, aunque la última muestra de 0,2 s fuera menor. Se mantiene la [propuesta](../resolucion-20261212/cuota-propuesta-medida.json) de 4 GiB. El 25 % es holgura de diseño, no máximo empírico. Exige 3376974740 B frente a 4125827072 útiles en el instrumento de bastión. Un solo proceso. Un parcial retenido resta espacio al siguiente y obliga a verificar de nuevo la disponibilidad.

## Prueba complementaria ejecutada una sola vez

[Generación y medición](mezcla.py) · [Entradas y hashes](mezcla-linux/entradas.json) · [Recursos y RC](mezcla-linux/recursos.json) · [Muestras y salidas](mezcla-linux/) · [Cotejo de copias](mezcla-linux/copias_espejo-disco.json) · [Extremo](mezcla-linux/comparar_extremo-disco.json)

Linux en el volumen de datos del bastión con Python 3.13.5. Se transfirieron únicamente el script, `tests/test_comparar_extremo.py` y `captura/{copias_espejo.py,comparar_extremo.py,lector_pcap.py,particiones_extremo.py,particiones_espejo.py,rutas_span.json}`. Se lanzó `python3 -B mezcla.py salida` desde esa raíz aislada. No se abrieron sockets de laboratorio. Para un revisor que necesite regenerar los PCAP sintéticos en otro Linux y un directorio nuevo, con /proc, SQLite de Python y gzip disponibles, la orden equivalente desde la raíz del clon es la siguiente. No forma parte de la verificación predeterminada.

```bash
python3 -B "$D/mezcla.py" ../muestra-b4-nueva --codigo "$PWD"
```

Usa semilla 281, cabeceras deterministas, tres PCAP del espejo y uno de extremo. En otra versión de zlib o Python pueden variar los bytes comprimidos. La ruta de la configuración en la salida de copias depende de la ubicación del clon. Comparar los JSON completos entre representaciones en el mismo entorno. Para cotejar con la publicación sustituir solo la raíz del código por `{BASE}`. Acreditar los mismos recuentos y semántica aunque el tiempo y el uso de memoria varíen.

| Módulo | Modo | RC | s | VmPeak KiB | VmHWM KiB | Pico físico temporal muestreado B |
|---|---|---:|---:|---:|---:|---:|
| Copias | memoria |0|21,002|228136|214440|0|
| Copias | particionado |0|48,945|68908|58504|102780928|
| Extremo | memoria |0|13,214|389300|377196|0|
| Extremo | particionado |0|33,302|315684|304232|46637056|

Cada 0,1 s se deduplican dispositivo e inodo de ficheros y descriptores del directorio temporal. Un cero solo describe ese directorio. Se registran también VmRSS, VmSize y longitud lógica. Los máximos entre tomas pueden ser mayores. El escenario usa un límite por fichero, sin simular un montaje financiado. La lectura externa del árbol durante el ensayo fue de 231010304 B y la final de 152907776 B. Esta última conserva PCAP, resultados y muestras.

* La conexión central cruza tres archivos. En dos cortes, una copia VLAN termina en un archivo y la otra abre el siguiente. Los identificadores IP se reutilizan y la serie de marcas de ambas VLAN contiene inversiones. Se inyectan 600 segmentos repetidos de contenido idéntico con nuevo IPID, 720000 B adicionales sobre 72000000 B únicos. Los dos extremos reconocen 600 retransmisiones. La guarda deja 120604 eventos por lado de 120606, con dos testigos externos conservados.
* El número de pares DNS sintéticos coincide con la suma de los seis perfiles del plan, 24685. Son mensajes UDP de prueba y no acreditan C10 físico. Hay 10000 paquetes ajenos duplicados. De 359952 tramas leídas, 339952 entran en población y las 20000 restantes permanecen en el denominador bruto. Se forman 169976 eventos completos. Comparación memoria/disco byte a byte idéntica en cada módulo, cero discrepancias de extremo.
* [Particiones de extremo](../../../../captura/particiones_extremo.py) conserva la tupla completa y series por conexión. [Copias](../../../../captura/particiones_espejo.py) indexa identidad, eventos y referencias temporales en el mismo almacén a través de los archivos. No se resetea la historia en el corte. Las búsquedas retrospectivas y los empates se cotejan con el mismo algoritmo de referencia. Ver también [fronteras históricas](../fronteras-linux.json). La conexión grande sigue consumiendo memoria al materializar su serie, por eso se mide separadamente.
* El tamaño del Sensor en r2 fue 2505295292 B gzip, un 10,97 % de la hipótesis v5 de 22837000000 B. Esta segunda prueba añade diversidad y cruces, sin combinar los dos máximos en una ejecución ni demostrar que un volumen 9,12 veces mayor quepa en SQLite. La prueba modela registros opacos en 443, sin handshake TLS real, con fondo y retransmisiones acotados. No ensaya cualquier concentración en una conexión, todos los errores ni una duración física de 49 h. Contar tramas y eventos además de bytes. Ante un volumen fuera del dominio respaldado, preservar la totalidad, declarar insuficiencia y validar el diferencial con entrada técnica antes de admitirlo. No rebajar el denominador ni extrapolar capacidad linealmente.

## Límites de verificación

El manifiesto del directorio padre en el commit de origen tenía una huella desactualizada de DECISION.md. En esta rama se actualiza solo esa línea para el nuevo dictamen. El manifiesto y los ficheros de la resolución de Uziel se conservan sin cambios. El estado del commit de origen puede consultarse por su SHA.

La aritmética, los supuestos, la comparación de salidas, los recursos muestreados y el doble se revisan con los archivos publicados. Se cotejan la fecha y magnitudes de las lecturas, la instalación registrada y el coste de la imagen. Su vigencia, los árboles protegidos y los originales científicos requieren acceso al laboratorio. Para contrastar el espacio se usaron `date -u +%FT%TZ`, `df -B1 -P / /home /var/log /tmp` en cada VM, `df -B1 -P / /srv/cf-datos` en VM-GESTION, `lsblk -b -o NAME,HCTL,SIZE,TYPE,FSTYPE,MOUNTPOINTS` en Sensor1 y `du -x -B1 --max-depth=1` sobre árboles seleccionados. No se publican los PCAP reales ni se retocan las evidencias históricas.
