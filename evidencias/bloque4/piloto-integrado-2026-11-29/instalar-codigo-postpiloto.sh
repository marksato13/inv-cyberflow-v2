#!/usr/bin/env bash
set -euo pipefail

# Instalación posterior al piloto; no ejecuta generación ni cierre.
version=078d3bf
anterior=9232741
sha=efefc2f52fa9458ed0cd2130ff4ab18635a56398beecbdfef261d1ad121e99d4
paquete=/tmp/codigo-078d3bf.tar.gz
base="$HOME/cyberflow-v2"
respaldo="$base/codigo-9232741-postpiloto-20261130"
preparado="$base/codigo-078d3bf-preparado-20261130"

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
sha256sum extraccion/verificar_v2.py operacion/recalcular_desde_capturas.py \
    programas/piloto-integrado.json programas/captura-49h.json
printf 'fin_utc=%s despliegue=ok\n' "$(date -u +%FT%TZ)"
