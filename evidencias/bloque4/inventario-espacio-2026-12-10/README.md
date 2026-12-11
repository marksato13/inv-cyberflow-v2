# Inventario de espacio y archivo verificado (10-dic-2026)

El informe completo está en `docs/INVENTARIO-ESPACIO-49H-2026-12-10.md`. Esta carpeta guarda sus anexos. No contiene PCAP, EVE ni registros en bruto: solo nombres, tamaños, metadatos y hashes.

## Anexos

| Fichero | Contenido |
|---|---|
| `indice-archivo.json` | Los 7 conjuntos archivados en el USB, con el SHA-256 de cada tar y su resultado |
| `manifiesto-consolidado.csv` | Correspondencia origen–destino fichero a fichero (5192 filas) |
| `reverificacion-archivo-20261210.txt` | Nueva verificación de los tar en el USB |
| `exclusiones-y-errores.csv` | Lo que no se archivó, se perdió o falló |
| `duplicados-verificacion.json` | Duplicados del bastión y de Sensor1, comprobados fichero a fichero |
| `codigo-informe.json`, `versiones-*.tsv` | Los `codigo-*`: commit completo, confirmación en GitHub, ficheros extra y contenido de cada `VERSION` |
| `restauracion-linux.json`, `restauracion-windows-exfat.json` | Pruebas de restauración en una carpeta nueva |
| `presupuesto-49h-v2.json`, `presupuesto_v2.py`, `libre-20261210.json` | Presupuesto de 49 h actualizado |
| `lista-eliminacion-propuesta.tsv` | Lista de eliminación propuesta, **sin ejecutar** |
| `ampliar-disco-*-20261210.sh` | Scripts de ampliación que Mark ejecutó con sudo |
| `archivar.py`, `huellas_remoto.py`, `verificar_copia.py`, `comparar_restauracion.py`, `restaurar_windows.py`, `codigo_informe.py`, `generar.py` | Herramientas usadas |

## Reproducción

Hace falta el USB conectado como `D:` y la carpeta de trabajo con las huellas.

```powershell
python generar.py D:\CYBERFLOW-ARCHIVO-20261208 <carpeta_de_trabajo>
python verificar_copia.py D:\CYBERFLOW-ARCHIVO-20261208 --miembros
```

Las integridades de esta carpeta están en `SHA256SUMS`.
