#!/usr/bin/env bash
set -euo pipefail

version=9232741
anterior=8c1dc95
sha=437759e06bc657383e9eaf6c79b1e640d7a836d9f1cbaeed8f10c516bc333839
paquete=/tmp/codigo-9232741.tar.gz
base="$HOME/cyberflow-v2"
respaldo="$base/codigo-8c1dc95-piloto-preflight-20261129"
preparado="$base/codigo-9232741-preparado-20261129"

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
sha256sum operacion/lanzar_v2.sh operacion/criterios_prolongados.py \
    operacion/revisar_criterios.py operacion/estado_global.py operacion/vigia_v2.py \
    captura/archivar_v2.py operacion/reproducir_dictamen.py \
    evidencias/bloque4/referencias-prolongadas-v3-vigentes/MANIFIESTO.json \
    programas/piloto-integrado.json programas/captura-49h.json
printf 'fin_utc=%s despliegue=ok\n' "$(date -u +%FT%TZ)"
