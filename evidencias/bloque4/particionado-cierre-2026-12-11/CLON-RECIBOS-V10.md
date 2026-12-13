# Comprobación desde GitHub · 13 de diciembre de 2026, 09:13:20 de Lima

El [commit 2180ffb](https://github.com/marksato13/inv-cyberflow-v2/commit/2180ffb2aa75c9eb72c9312d6562252d7fbdad87) se descargó en un clon nuevo, rama `codex/mark-admision-v10-20261213`, profundidad uno, checkout separado y `core.autocrlf=false`. Se incluyeron el directorio de particionado, la documentación y los directorios del código y sus dependencias. Git 2.56.0.windows.3 y Python 3.14.3. Árbol limpio antes y después de la [reproducción](admision-v10-recibos-20261213/REPRODUCCION.md).

```powershell
git rev-parse HEAD
python -X utf8 -B evidencias/bloque4/particionado-cierre-2026-12-11/admision-v10-recibos-20261213/verificar.py
git status -sb
```

Resultado del verificador RC 0. Las 78 huellas del [manifiesto](admision-v10-recibos-20261213/SHA256SUMS) coinciden. SHA-256 del manifiesto `5b5035bf0fe5cbe7ad6fc422fe7835b7e09a25b8ea79d8312975f379e8f2ea2e`.

* Clientes, hijo −9 y supervisor 0. Manifiesto incompleto esperado. Se conciliaron el prefijo de 107 y las 108 lecturas del archivo final y se verificaron 10 s de estabilidad.
* DC1 y srv-dmz, PID 68931 y 133954 respectivamente. Los documentos de inicio y fin se reconstruyeron con las huellas registradas. RC 0 y grupo vacío en ambos recibos.
* Los seis saldos y el contrato técnico del [informe](admision-v10-recibos-20261213/README.md) coincidieron. Los cinco consumidores utilizaron la huella `18ea010422bf1e6eae73d7f6b3fc85de73b0502917097a44ae503fcb3c390e06`.
* Las pruebas con dobles verificaron la retención y los rechazos. El clon no ejecutó pruebas de campo ni accedió a datos privados.

**BLOQUEADO.** Única condición pendiente en este corte, la cuota física de Sensor1 y su incorporación comprobada al contrato. La huella técnica no habilita una captura. Este recibo posterior se conserva fuera del conjunto que se verificó.
