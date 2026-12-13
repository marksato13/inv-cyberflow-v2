# Verificación reproducible de la entrega v10

[Resultado](README.md) · [Admisión](ADMISION.md) · [Manifiesto](SHA256SUMS) · [Generador del presupuesto](presupuesto.py)

## Recalcular sin repetir pruebas de campo

Usar el SHA completo del commit de entrega. La rama de revisión parte de [fc5e838](https://github.com/marksato13/inv-cyberflow-v2/commit/fc5e83889b3aafd71bb0d0823cfbbc25ed0d90d9). Ejecutar en un directorio nuevo con Git, Python 3.11 o posterior y biblioteca estándar. El manifiesto tiene rutas relativas a la raíz y bytes LF. El verificador no llama a SSH, no modifica entradas ni requiere acceso al laboratorio.

```bash
git -c core.autocrlf=false clone --branch codex/b4-fases-20261213 --single-branch https://github.com/marksato13/inv-cyberflow-v2.git b4-fases
cd b4-fases
git config core.autocrlf false
git rev-parse HEAD
# Si la rama avanzó, fijar antes de verificar el SHA completo comunicado con la entrega.
# git checkout --detach "$SHA_ENTREGA"
A=evidencias/bloque4/particionado-cierre-2026-12-11/fases-20261213
python3 -B "$A/presupuesto.py" --verificar
python3 -B "$A/presupuesto.py" > ../presupuesto-recalculado.json
cmp "$A/presupuesto.json" ../presupuesto-recalculado.json
sha256sum -c "$A/SHA256SUMS"
git status --porcelain
```

Se espera RC 0 de verificación, mensaje `OK: fases, saldos, fronteras, mediciones y hashes. BLOQUEADO.`, comparación idéntica y árbol limpio. El estado de preparación es distinto del RC de reproducción.

El código calcula partidas por fase, reservas, mínimos, diferencias netas, continuidad, sensibilidad de ocho horas, opciones nominales y conciliación con v9. Comprueba los extremos de admisión, los agregados de las cuatro pruebas, la cantidad de consultas, los denominadores de referencia, el hash del programa y las entradas enumeradas. Las mediciones de los equipos y los RC guardados son valores cotejados. Sus valores no se vuelven a medir al verificar los hashes.

## Entradas y pruebas dirigidas

Se usó Linux en el volumen de datos del bastión, Python 3.13.5 y SQLite 3.46.1. Las cuatro carpetas fueron nuevas y privadas. Se usaron copias seleccionadas de los módulos y comandos equivalentes a los siguientes desde la raíz. El único argumento de cada script es una ruta de trabajo **inexistente**. Para inspeccionar lo publicado basta el apartado anterior. Esta receta permite reproducir las diferencias en un entorno técnico aislado con procfs, pidfd y procesos locales. No ejecutar sobre originales. No inicia captura, perfiles reales, NTP ni tráfico de prueba.

```bash
set -euo pipefail
umask 077
A=evidencias/bloque4/particionado-cierre-2026-12-11/fases-20261213
D=$(mktemp -d)
bash -n operacion/lanzar_v2.sh
bash -n operacion/cerrar_v2.sh
for caso in lectores parada integracion recibos; do
    python3 -B "$A/$caso.py" "$D/$caso" > "$D/$caso.json" 2> "$D/$caso.stderr"
done
printf 'Conservar resultados de la reproducción en %s\n' "$D"
```

| Código e insumos técnicos | Evidencia Linux y resultado exigido |
|---|---|
| [Lectores](lectores.py) y [constructor de tramas](../../../../tests/test_comparar_extremo.py), semilla 20261213, cuatro PCAP gzip | [lectores-linux.json](lectores-linux.json). Cinco conteos de 32768, índice de 4, cero escrituras en esos recorridos, 33 filas y ausencia de PCAP expandido. Huellas de las cuatro entradas en el JSON |
| [Parada](parada.py), origen determinista de 524288 B e inventario previo | [parada-linux.json](parada-linux.json). Normal RC 0. Compresor demorado, escritor persistente, pérdida de pulso y ausencia de activación con RC −9, recibo incompleto, hash del original y parcial conservado, inventario idéntico, sin mutación durante 80 ms tras wait. El caso de gzip con saldo 80 B conservó 21 B parciales. El testigo siguió activo |
| [Integración](integracion.py) y [primera lectura](campo.json) | [integracion-linux.json](integracion-linux.json). Cada fila rechaza un byte menos. Rechaza una reserva alterada, un equipo ausente y la cola excesiva. Rotación de 950 B, gzip de 296 B. Mismo CSV antes y después de reubicar auxiliares, otro parcial intacto, seis eventos en el cotejo, exceso e incidente simultáneos con dictamen no_aprobada |
| [Recibos](recibos.py), estados de referencia simulados y procesos Linux propios | [recibos-linux.json](recibos-linux.json). Acepta los dos recibos consistentes. Rechaza PID diferente, señal, RC fallido, RC ausente y unidad descargada. Un observador técnico terminó con −15, el hijo que perdió al tutor con −9 y el testigo siguió activo. El doble pidió parar antes del piso de 1 GB |

Los cuatro guiones concluyeron con RC 0. Los códigos negativos corresponden a procesos de fallo deliberado. Las pruebas se ejecutaron por diferencias durante el desarrollo. Primero se midieron los lectores y el guardián, luego se cotejaron ubicación, contadores y límites. El último caso verificó el refuerzo de identidad y recibos, incluida pérdida del padre. La sintaxis Bash se comprobó sobre la revisión final. No se repitió el cierre prolongado ni se probó una unidad de sistema real. Las duraciones, huellas de parciales interrumpidos, número de bloques, RSS y gzip según versión no son constantes universales.

El caso de canal perdido inyecta la ausencia de latido sin cortar la red. Pulso y gracia de las pruebas aceleradas, 0,25 s cada uno. Activación inicial de prueba, 0,35 s. Se midieron 0,258 s para el compresor lento y el persistente, 0,508 s para pérdida de canal y 0,604 s sin activar. En el supervisor de Clientes se simuló el vencimiento inicial y se midieron 16,005 s hasta recoger al hijo persistente con la gracia real de 15 s. Son pruebas del mecanismo. Para verificar plazos instalados se mantiene la [comprobación acotada pendiente](ADMISION.md).

## Qué exige originales privados

* [Cotejos completos, límites y reproducción anterior](../capacidad-20261212/REPRODUCCION.md), [resultados de recursos](../resolucion-20261212/resultados/volumen49h-r2/resumen-recursos.json), [instrumento ext4](../resolucion-20261212/resultados/filesystem-propuesto-4GiB.json) y [mezcla](../capacidad-20261212/mezcla-linux/entradas.json) se heredan. No constituyen continuidad física de 49 h.
* Los PCAP sintéticos se regeneran con los guiones. Los PCAP privados de investigación, registros completos de V1, EVE, journal, supervisor y servicios no se publican. Sin ellos no se puede volver a atribuir por escritor la ocupación neta, rehacer los máximos de campo a partir de paquetes originales ni comprobar continuidad, rotaciones, configuraciones, permisos y estado físico actuales.
* Las [fotos inicial](campo.json) y [final](campo-final.json) recogen `TZ=America/Lima date -Iseconds` y `df -B1 -P /` en cada equipo, añadiendo /srv/cf-datos en el bastión. `du -s -B1` se restringió a las cuatro carpetas técnicas recién creadas. Solo se trasladaron los agregados saneados. Sus diferencias son recalculables. La procedencia necesita acceso privado. No se presupone la retirada de datos anteriores.
