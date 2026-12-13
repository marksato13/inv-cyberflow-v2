# Admisión V10 · Comprobante de reproducción de la cuota

**Preparado para solicitar autorización de las 49 h.** Verificado el 13 de diciembre de 2026 a las 09:47:20 de Lima. El valor `autoriza_captura=false` se mantuvo en la prueba.

[Revisión comprobada 85d77a8](https://github.com/marksato13/inv-cyberflow-v2/commit/85d77a859502dce6a279dc1dd74e101fdd62c64d) · [Informe](admision-v10-cuota-20261213/README.md) · [Reproducción](admision-v10-cuota-20261213/REPRODUCCION.md) · [Manifiesto](admision-v10-cuota-20261213/SHA256SUMS).

Descarga HTTPS nueva de la rama `codex/mark-admision-v10-20261213` desde GitHub con profundidad uno y checkout separado del SHA completo. Se incluyeron la carpeta de particionado, las dependencias de código, las pruebas y la documentación. Windows, Git 2.56.0.windows.3, Python 3.14.3 y `core.autocrlf=false`. Árbol limpio antes y después.

```powershell
$d='evidencias/bloque4/particionado-cierre-2026-12-11/admision-v10-cuota-20261213'
python -X utf8 -B "$d/conciliar.py"
python -X utf8 -B "$d/verificar.py"
git status -sb
```

Ambos programas devolvieron RC 0. Se verificaron las 84 entradas del manifiesto y se rechazaron nueve alteraciones simuladas de la evidencia y la contabilidad. Los seis saldos reprodujeron el informe. Quedaron cotejados los recibos y la vinculación al pago real.

| Objeto | SHA-256 |
|---|---|
| Manifiesto | `7ab0c1d930f614d610110c52581dbc1aa599ff2666f571ba82ad1fa86bb61c8e` |
| Contrato | `0d3fc3eb3e91f85d5e9a1a23e8084407d48fcc8e5c2d6bd26b729fd9ee036123` |
| Presupuesto neto | `86efe659939497f12f63a34bf7fe439c5cfed8dd775949793a4d16429f2d7498` |
| Partidas brutas | `343761f66811bee959db8a14fe7919b2da0de44fde262e62b9bcc081b2dfd1a3` |
| Plan técnico de los cinco consumidores | `0f9bdc67c7adedf018aae668fce05a1271ad19612367842b8e81e2311eaa8fa4` |

El verificador recalculó el plan y el dictamen desde los datos publicados. El clon no se conectó al laboratorio ni volvió a medir el dispositivo físico. Este comprobante posterior es independiente del conjunto verificado.
