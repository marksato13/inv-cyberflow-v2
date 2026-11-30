#!/usr/bin/env bash
set -euo pipefail

ID=V2-PILOTO-20261129T204311Z
BASE="$HOME/cyberflow-v2"
E="$BASE/ejecuciones/$ID"
CL=/home/adminclientes/cyberflow-v2
S1=/home/m4rk/cyberflow-v2
exec 9>"$E/cierre-v4a.lock"
flock -n 9 || { echo 'cierre ya iniciado'; exit 4; }

FIN=$(python3 - "$E/lanzamiento.json" <<'PY'
import json, sys
print(json.load(open(sys.argv[1]))['planificado']['captura_hasta_epoch'])
PY
)
while [ "$(date +%s)" -lt "$((FIN + 20))" ]; do sleep 10; done

g=no; a=no
for _ in $(seq 1 180); do
    g=$(ssh -n -o BatchMode=yes clientes "test -f $CL/ejecuciones/$ID/manifiesto-fin.json && echo si" || true)
    a=$(ssh -n -o BatchMode=yes sensor1 "test -f $S1/capturas/$ID/manifiesto.json && echo si" || true)
    [ "$g$a" = sisi ] && break
    sleep 10
done
if [ "$g$a" != sisi ]; then
    printf 'manifiestos_ausentes generador=%s archivador=%s utc=%s\n' "$g" "$a" "$(date -u +%FT%TZ)"
    exit 3
fi

marcador="$E/cierre-v4a-muestreo.activo"
: > "$marcador"
(
    while [ -e "$marcador" ]; do
        libre=$(ssh -n -o BatchMode=yes sensor1 "df -B1 --output=avail $S1 | tail -1" 2>/dev/null || echo error)
        printf '%s %s\n' "$(date +%s.%N)" "$libre" >> "$E/espacio-cierre-v4a.txt"
        sleep 3
    done
) &
MUESTREO=$!
printf 'cierre_inicio_utc=%s\n' "$(date -u +%FT%TZ)"
set +e
/usr/bin/time -v bash "$BASE/codigo/operacion/cerrar_v2.sh" "$ID" > "$E/cierre-v4a-stdout.txt" 2>&1
rc=$?
set -e
rm -f "$marcador"
wait "$MUESTREO" || true
printf 'cierre_fin_utc=%s rc=%s muestras_espacio=%s\n' "$(date -u +%FT%TZ)" "$rc" "$(wc -l < "$E/espacio-cierre-v4a.txt")"
exit "$rc"
