# Registro prospectivo: cadena incremental

Preparacion UTC 2026-12-03. Base 106b58f mas correccion incremental identificada por fuentes-sha256.json. Una secuencia autorizada: suite, despliegue con respaldos, dependencias/ABI, preflight efectivo y tres tandas frescas vip_mismo_reloj/prospectiva_v1. Solo si cumplen, 3600 segundos de diagnostico legitimo y cierre. Sin reintentos automaticos. Nativo explicito, ocho muestras por host, emparejamiento conjunto, limites vigentes (50 us incluido), cotas causales no justificadas null. C10 e historicos intactos.

La etiqueta heredada discontinuidad_demostrada expresa un intervalo residual fuera del umbral operativo, no prueba un salto fisico. La deriva fisica justificada y el salto fisico demostrado permanecen null. Insuficiencia detiene la secuencia.

Peticion conservada antes de sendto; retorno despues de enviar; RX inmediatamente despues de recvmsg; bytes/origen antes de adquisicion final; TX al obtenerse. Timeout no inventa RX ni adquisicion final. Fallo final conserva RX. Conservacion por muestra en memoria y posterior JSON; no promete durabilidad frente a SIGKILL previo a la salida. Pruebas sinteticas fuera de investigacion.

Preparacion: primer empaquetado fallo al incluir un nombre inexistente vigilar_vips_ntp.py. No se transfirio ni desplego ese paquete parcial. Se corrigio al componente real validar_reloj_vips.py.
