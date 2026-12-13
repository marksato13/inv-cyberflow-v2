# Recibo de reproducción de V10 · 13 de diciembre de 2026, 07:39:12 de Lima

Revisión descargada de GitHub [2b1899c3cabc1e0049da180ce765c2a15d2e339e](https://github.com/marksato13/inv-cyberflow-v2/commit/2b1899c3cabc1e0049da180ce765c2a15d2e339e). [Informe](admision-v10-20261213/README.md) · [Matriz](../../../docs/MATRIZ-B1-B4-V4A-2026-11-30.md) · [Reproducción completa](admision-v10-20261213/REPRODUCCION.md) · [Manifiesto](admision-v10-20261213/SHA256SUMS).

**Resultado reproducido, BLOQUEADO.** SHA-256 del manifiesto `0f48eb242a5a8fbed0619be634605711be86249b05c476e4d6d9712d860a45a9`. Este recibo se publica después en un archivo separado para mantener intacta la revisión ensayada.

Git 2.56.0.windows.3, Python 3.14.3, Windows. Clon nuevo de profundidad 1 y una rama, `codex/mark-admision-v10-20261213`, desde el remoto HTTPS, con `core.autocrlf=false`. Checkout independiente del SHA indicado. Selección de la carpeta de particionado y los directorios de operación, captura, extracción, pruebas, origen V1, programas, generador, servidor y documentación. Árbol limpio al inicio y al final.

```powershell
$n='evidencias/bloque4/particionado-cierre-2026-12-11/admision-v10-20261213'
python -X utf8 -B $n/verificar.py
python -B $n/comprobar_releases.py ../v10-recuperacion
git status -sb
```

* Verificador RC 0. 84 hashes correctos. Cotejo de los 21 destinos, 28 características y 14 intervalos. Seis montajes, 24 alteraciones rechazadas, reserva y tasa por montaje, tres tiempos de cierre y veto de la plantilla. Saldos posteriores coincidentes con [saldo.json](admision-v10-20261213/saldo.json).
* Sensor1 incompleta esperada, cuota ausente, Clientes sin fin acreditado, DC1 y srv-dmz sin RC acreditado. Sin procesos ni descriptores técnicos visibles en los registros. Se conservan los límites de acceso a 23 directorios de FD.
* Inventario cotejado de 9219 miembros privados. La reproducción pública no lee esos originales.
* Segundo comando RC 0. Leyó las descargas de GitHub ya verificadas, conservadas fuera del árbol. Coinciden las cinco huellas de contenedor, los gzip y los 491, 492, 484, 480 y 23 archivos internos con sus metadatos, según [retiros.json](admision-v10-20261213/retiros.json). No se repitió la transferencia ni se retiraron otros archivos.
* Salida final de Git `## HEAD (no branch)` sin modificaciones. Sin acceso a las máquinas del laboratorio durante la reproducción.
