#!/usr/bin/env bash
# Comparación técnica aislada después de terminar la captura; no modifica V4-a.
set -u
ID=V2-PILOTO-20261129T204311Z
BASE=/tmp/cf-verificador-tecnico-piloto
CAP=/home/m4rk/cyberflow-v2/capturas/$ID
cd "$BASE" || exit 3
printf 'inicio_utc=%s\n' "$(date -u +%FT%TZ)"
sha256sum codigo/extraccion/verificar_v2.py
/usr/bin/time -v python3 codigo/extraccion/verificar_v2.py "$CAP" \
  --salida salida --fronteras fronteras.json --max-filas 40 --historia-s 230 \
  > verificador-salida.txt 2>&1
rc=$?
printf 'rc=%s fin_utc=%s\n' "$rc" "$(date -u +%FT%TZ)"
exit "$rc"
