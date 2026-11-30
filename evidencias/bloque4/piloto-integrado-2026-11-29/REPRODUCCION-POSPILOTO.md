# Reproducir la revisión posterior del piloto

Estas comprobaciones son **offline** y de solo lectura sobre el extracto saneado
publicado. No generan tráfico ni cambian C1–C13, el programa o los originales.
En Windows, use una ruta corta y `core.longpaths=true`:

```powershell
git clone -c core.longpaths=true https://github.com/marksato13/inv-cyberflow-v2.git C:\cfv4revision\repo
cd C:\cfv4revision\repo
gh release download piloto-v4a-2026-11-29 --pattern cf-piloto-v4a-extracto-v2.tgz --dir C:\cfv4revision
New-Item -ItemType Directory -Force C:\cfv4revision\paquetes | Out-Null
tar -xzf C:\cfv4revision\cf-piloto-v4a-extracto-v2.tgz -C C:\cfv4revision\paquetes
$e='evidencias/bloque4/piloto-integrado-2026-11-29'
$p='C:\cfv4revision\paquetes\V2-PILOTO-20261129T204311Z'
python -X utf8 "$e/auditar-paquete.py" --paquete $p --salida C:\cfv4revision\privacidad.json
python -X utf8 programas/auditar_anclas.py programas/piloto-integrado.json --salida C:\cfv4revision\estatica-piloto.json
python -X utf8 programas/auditar_anclas.py programas/captura-49h.json --salida C:\cfv4revision\estatica-49h.json
python -X utf8 "$e/auditar-anclas-pospiloto.py" --paquete $p --estatica C:\cfv4revision\estatica-piloto.json --salida C:\cfv4revision\anclas.json
python -X utf8 "$e/auditar-c10-bloques-piloto.py" --paquete $p --salida C:\cfv4revision\c10-bloques.json
python -X utf8 "$e/contrastar-c10-evaluador.py" --paquete $p --diagnostico C:\cfv4revision\c10-bloques.json --salida C:\cfv4revision\c10-evaluador.json
python -X utf8 "$e/auditar-c10-relojes.py" --paquete $p --c10 C:\cfv4revision\c10-bloques.json --salida C:\cfv4revision\c10-relojes.json
python -X utf8 "$e/sensibilidad-presupuesto.py" --paquete $p --evidencia $e --salida C:\cfv4revision\sensibilidad.json
```

Resultados esperados: 2 200 hashes de paquete correctos; 8 combinaciones bajo
mínimo, 7 sin transacción útil, 14 casos en la unión; C10 global 4,906178 ms y
primeros cuatro bloques 5,298495/5,198717/5,133629/5,038381 ms; holguras de
Sensor1 positivas, srv-dmz negativas y DC1 positivas bajo máximos por minuto.
Los archivos versionados fueron regenerados **byte por byte** desde la release:

| Archivo | SHA-256 |
|---|---|
| `auditoria-anclas-estatica.json` | `f02a9db3a8f83f905f099e08dc2e4b03d97c41e420f1d5f365c88627d3725d26` |
| `auditoria-anclas-pospiloto.json` | `17c1cd40606dc8a9bd85356bfb31ab06999eaf58e2e88ff09d68f9255219451b` |
| `auditoria-anclas-49h-estatica.json` | `03769fb57f14ebbe1fbe772fb3c7e2308b65eb6081c52f1440a0b1629666014b` |
| `c10-bloques-piloto.json` | `a0090c1be44fb50d0bd5603b5e477412a688b755b642e40cee47bca8e4aa339e` |
| `c10-comparacion-evaluador.json` | `e5ec0b8a869cf09a4d264dccbb98cfbb2c7b3d65b51253351113d3c9d1f1202f` |
| `c10-variacion-relojes.json` | `809cf1caa8441ed57558a33d43b658537b6259995e68e98a5e56dd31e282ffca` |
| `sensibilidad-presupuesto-revisada.json` | `4f3aabc52f5334282437c914ab2316d0101568ecd26b9b49d47213ab4b707a09` |

La sensibilidad utiliza la lectura `capacidad-equipos-pospiloto.json` del
2026-11-30T05:26:39Z. La relectura posterior de capacidad es un nuevo estado
del laboratorio, no cambia los máximos ni el método. C10 por bloque aquí es
**diagnóstico**; el dictamen formal original conserva SHA-256
`1074e486843442ce1ad3ecadb07fc8b8c7fa937a8be53f7fe2cbf675deb3c45d`.
Los PCAP/EVE completos siguen privados por tráfico ajeno; el extracto mantiene
marcas y longitudes necesarias para estos análisis.

La ejecución desde un segundo clon limpio del commit `8e81a90`, sin archivos
locales adicionales, quedó resumida en
[`REPRODUCCION-CLON-LIMPIO-POSPILOTO.json`](REPRODUCCION-CLON-LIMPIO-POSPILOTO.json):
todos los resultados enumerados coincidieron byte por byte con los publicados.
