#!/usr/bin/env bash
set -euo pipefail

version=8c1dc95
anterior=b29f777
sha=d86c16000d287c2aff095c0df9dd5bfd532e1c9a38a25e22c3448e86e5729cc2
paquete=/tmp/codigo-8c1dc95.tar.gz
base="$HOME/cyberflow-v2"
respaldo="$base/codigo-b29f777-c9c12-20261129"
preparado="$base/codigo-8c1dc95-preparado-20261129"

printf 'equipo=%s inicio_utc=%s\n' "$(hostname)" "$(date -u +%FT%TZ)"
test "$(cat "$base/codigo/VERSION")" = "$anterior"
test ! -e "$base/CAPTURA_EN_CURSO"
test ! -e "$respaldo"
test ! -e "$preparado"
printf '%s  %s\n' "$sha" "$paquete" | sha256sum -c -
tar -tzf "$paquete" >/dev/null
mkdir "$preparado"
tar -C "$preparado" -xzf "$paquete"
python3 "$preparado/programas/generar_programas.py" --comprobar
mv "$base/codigo" "$respaldo"
if ! mv "$preparado" "$base/codigo"; then
    mv "$respaldo" "$base/codigo"
    exit 1
fi
printf '%s\n' "$version" > "$base/codigo/VERSION"
cd "$base/codigo"
python3 programas/generar_programas.py --comprobar
printf 'respaldo=%s version=%s\n' "$respaldo" "$(cat VERSION)"
sha256sum operacion/criterios_prolongados.py operacion/revisar_criterios.py \
    operacion/estado_global.py operacion/vigia_v2.py captura/archivar_v2.py \
    operacion/reproducir_dictamen.py \
    evidencias/bloque4/referencias-prolongadas-v3-vigentes/MANIFIESTO.json \
    programas/piloto-integrado.json programas/captura-49h.json
printf 'fin_utc=%s despliegue=ok\n' "$(date -u +%FT%TZ)"
