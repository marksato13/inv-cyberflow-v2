# Sonda incremental y nueva secuencia condicionada

Preparacion: codigo base 106b58f, fuentes exactas en fuentes-sha256.json. Cambios: peticion antes del envio; retorno de envio; RX inmediatamente tras recibir; TX al extraerlo. Timeout y fallo final conservan hechos parciales sin completar marcas ausentes. Exceso operativo no equivale a salto fisico; este ultimo permanece null.

Validacion final: 449 pruebas y 65 subcasos aprobados; 12 omitidas por Windows (comprobador bash). Suite anterior restringida: 24 fallos/432 aprobadas, por bloqueo de Bash y sockets; registro integro conservado. Suite sin restricciones inicial 448/65; tras ultima asercion y campos, suite final 449/65. Ninguna asercion debilitada.

Despliegue: bastion, Sensor1 y DC1, respaldos integros operacion-antes.tar.gz en respaldos/SONDA-INCREMENTAL-20261203-R2 por host. Hashes en despliegue.jsonl. Biblioteca recompilada en Sensor1 y copiada a DC1; ABI, carga ctypes, relojes y ldd compatibles en ambos. Primer intento de preparacion fallo antes de modificar codigo al exigir hashes de archivos nuevos en bastion; conserva su respaldo y registro.

Ejecucion reservada: INCREMENTAL-20261203T140233Z. Protocolo prospectivo nativo, limites intactos. Preflight laboratorio aprobado, ventana prevista 14:15-15:15 UTC, tres tandas frescas desde 14:05 UTC. Resultado pendiente; esta preparacion no acredita generacion ni cierre.

Originales y respaldos privados permanecen en cada equipo; no se publican configuraciones completas. Los datos tecnicos no pertenecen al conjunto de investigacion. Intento anterior V2-D60-20261203T050114Z no_aprobada intacto.
