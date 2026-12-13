# Reproducción técnica desde un clon limpio

Linux con Python3, Git y utilidades ya disponibles. No requiere originales privados ni abre sockets experimentales. Los ensayos de filesystem necesitan sudo,mkfs.ext4,mount y espacio en un directorio técnico nuevo; no ejecutar variantes intento1 como validación.

```sh
git clone --single-branch --branch codex/uziel-cierre-20261212 https://github.com/marksato13/inv-cyberflow-v2.git cyberflow-repro
cd cyberflow-repro
git rev-parse HEAD
git status --porcelain
R="$PWD"
T="$R/evidencias/bloque4/particionado-cierre-2026-12-11/resolucion-20261212"
python3 -B "$T/herramientas/reproducir_plan_portable.py" --codigo "$R" --salida "$R/../plan-tecnico-nuevo"
python3 -B "$T/herramientas/generar_pcap_portable.py" --codigo "$R" --plan "$R/../plan-tecnico-nuevo" --orden "$T/resultados/orden-entradas-original.json" --salida "$R/../pcap-tecnico-nuevo"
python3 -B "$T/herramientas/hash_entradas.py" "$R/../pcap-tecnico-nuevo"
python3 -B "$T/herramientas/particion_excepcional.py" --codigo "$R" --salida "$R/../particion-tecnica-nueva"
```

Comparar las dos sumas descomprimidas con resultados/reproduccion-entradas-byte-a-byte.json. El orden explícito reproduce la fixture medida; sin --orden el arnés usa un orden determinista ordenado y puede producir otra disposición física con los mismos recuentos. gzip puede incluir distinto mtime; se compara TODO el PCAP descomprimido, sin normalizar registros.

Pruebas afectadas: ejecutar unittest discover -s tests -p para cada uno de test_presupuesto_integrado.py,test_plan_cierre.py,test_cotejo_acotado.py,test_vigia.py,test_generador_v3.py,test_copias_espejo.py,test_comparar_extremo.py,test_entrada_descubierta.py. Ocho suites/71pruebas en código b86e206 limpio. Las pruebas de guardia crean procesos sleep técnicos propios, los paran y comprueban manifiestos; no invocan el programa de captura vivo.

Muestras de volumen: resultados/volumen49h-r2/resultados.json.gz, por cotejo dbstat.json y salida.json. Los comandos exactos ejecutados y sus límites están en herramientas/medir_cotejos-r2.py. Ese script conserva rutas originales del ensayo y no es un lanzador portable; adaptar únicamente rutas a una salida NUEVA, conservar las órdenes de cotejo, entradas,1800s/RAM4000000KiB y medición de tmp+FD. No bajar denominadores ni cambiar guardas. Se ejecuta un cotejo a la vez.

El procedimiento de filesystem agregado está en herramientas/probar_backend_cuota.py. Usa una imagen técnica64MiB para probar ENOSPC de dos archivos combinados, no una propuesta para49h. El procedimiento de la llamada literal del bloque con el nuevo contrato es herramientas/probar_llamada_cierre_fs.py. Requiere ruta absoluta de código y directorio técnico NUEVO; sus fixtures y parciales se conservan. No ejecutar sobre un dispositivo de bloque ni un directorio con datos existentes. Los ensayos instalados y la instalación usan sudo propio para leer las rutas protegidas, no credenciales de Mark.

La representación temporal binaria depende de la revisión del código/Python; los intentos antiguos se conservan con su revisión. Las mediciones de recursos y tiempos pueden cambiar de máquina. La reproducción científica de R2/pasiva/EVE reales sigue dependiendo de los originales privados y de su acceso autorizado, que no se publican aquí.

No ejecutar lanzar_v2.sh ni iniciar otra hora/49h como parte de esta reproducción.
