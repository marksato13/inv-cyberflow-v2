#!/usr/bin/env bash
# Medición offline del cierre, segunda versión (11-dic). Corre en Sensor1 como m4rk, sin sudo.
#   bash medir_cierre_v2.sh <ID> <W>        W = carpeta NUEVA (nunca se reutiliza)
# Fase A: repite los 10 pasos de análisis de cerrar_v2.sh sobre una COPIA de pruebas/<ID>
#         (capturas originales solo en lectura). DATOS DE INVESTIGACIÓN ya cerrados.
# Fase B: ensayo escalado con ENTRADA SINTÉTICA: la misma hora repetida K = 1, 2, 4, 8 veces con el
#         tiempo desplazado (replicar_pcap.py). Solo mide crecimiento; sus salidas no son resultados.
# Cada paso pasa por medir_paso.py: muestras, tiempos, orden exacta, RSS y memoria virtual por separado.
# Este guion NO transfiere ni borra nada: transferir y borrar son pasos aparte.
set -euo pipefail
ID=${1:?ID}; W=${2:?carpeta_nueva}
S1=/home/m4rk/cyberflow-v2; C=$S1/codigo; ORIG=$S1/pruebas/$ID; CAP=$S1/capturas/$ID
H=$(cd "$(dirname "$0")" && pwd)
mkdir "$W" || exit 2
exec > >(tee -a "$W/registro.txt") 2>&1
trap 'rc=$?; printf "{\"rc\":%s,\"epoch\":%s}\n" "$rc" "$(date +%s)" > "$W/estado-final.json"' EXIT
echo "inicio $(date -u +%FT%TZ) id=$ID codigo=$(cat $C/VERSION) host=$(hostname) nproc=$(nproc)"
free -b > "$W/free-inicio.txt"; df -B1 / > "$W/df-inicio.txt"; uptime > "$W/uptime-inicio.txt"
sha256sum "$H"/medir_paso.py "$H"/replicar_pcap.py "$H"/planificar_escala.py "$0" > "$W/herramientas.sha256"
M() { local n=$1 d=$2; shift 2; python3 "$H/medir_paso.py" --nombre "$n" --dir "$d" -- "$@"; }

# Aislar codigo y capturas: no cambiar ni analizar los originales en escritura.
cp -a "$C" "$W/codigo"
C=$W/codigo
cp -a "$CAP" "$W/entrada-capturas"
CAP=$W/entrada-capturas
mkdir "$W/tmp"
export TMPDIR="$W/tmp"
( cd "$CAP" && find . -type f -print0 | sort -z | xargs -0 sha256sum ) > "$W/capturas-copia.sha256"
( cd "$S1/capturas/$ID" && sha256sum -c "$W/capturas-copia.sha256" ) > "$W/capturas-verificadas.txt"
( cd "$C" && find . -type f -not -path '*/__pycache__/*' -print0 | sort -z | xargs -0 sha256sum ) > "$W/codigo.sha256"
# Fijar el mismo desfase para ambas referencias y EVE ANTES de cualquier replica.
python3 "$H/planificar_escala.py" "$CAP" "$ORIG/registros/extremo-$ID.pcap" > "$W/plan-escala.json"
DESFASE=$(python3 -c 'import json,sys; print(json.load(open(sys.argv[1]))["desfase_s"])' "$W/plan-escala.json")
# ---------- Fase A: datos reales, copia ----------
A=$W/A; P=$A/$ID; mkdir -p "$P"
cp -a "$ORIG/generador" "$ORIG/registros" "$P/"
( cd "$P" && find generador registros -type f -print0 | sort -z | xargs -0 sha256sum ) > "$A/entradas.sha256"
cd "$P"; mkdir -p cobertura
M conciliar $A python3 $C/operacion/conciliar_v2.py --transacciones generador/$ID/transacciones-*.jsonl \
  --servidor registros/servidor-http-80.jsonl registros/servidor-https-443.jsonl --dns registros/dns-$ID.jsonl --salida conciliacion
M cobertura $A python3 $C/captura/cobertura_v2.py --capturas $CAP --transacciones generador/$ID/transacciones-*.jsonl \
  --salida cobertura/cobertura.json --csv cobertura/cobertura.csv
M fronteras $A python3 $C/extraccion/metadatos_v2.py fronteras --generador generador/$ID --salida fronteras.json
M extraer $A python3 $C/extraccion/extraer_v2.py $CAP --salida extraccion --fronteras fronteras.json
M verificar $A python3 $C/extraccion/verificar_v2.py $CAP --salida extraccion --fronteras fronteras.json --max-filas 40 --historia-s 230
M calidad_copias $A python3 $C/captura/copias_espejo.py $CAP/pcap --salida calidad-copias-espejo.json --detalle-umbral 0.4
DNSP=""; [ -s registros/dns-$ID.pcap ] && DNSP="--pcap registros/dns-$ID.pcap"
SONDASP=""; [ -s generador/$ID/preflight.jsonl ] && SONDASP="--sondas generador/$ID/preflight.jsonl"
M calidad_dns $A python3 $C/captura/contraste_dns.py --transacciones generador/$ID/transacciones-*.jsonl --dc1 registros/dns-$ID.jsonl \
  --capturas $CAP $DNSP $SONDASP --salida calidad-contraste-dns.json --csv calidad-contraste-dns.csv
[ -s registros/extremo-$ID.pcap ] && M calidad_extremo $A python3 $C/captura/comparar_extremo.py --extremo registros/extremo-$ID.pcap \
  --sensor $CAP/pcap --salida calidad-extremo.json
M metadatos $A python3 $C/extraccion/metadatos_v2.py metadatos --capturas $CAP --extraccion extraccion --generador generador/$ID \
  --cobertura cobertura/cobertura.csv --conciliacion conciliacion/conciliacion.jsonl
PREF=""; [ -s generador/$ID/preflight.jsonl ] && PREF="--preflight generador/$ID/preflight.jsonl"
M calidad_sonda $A python3 $C/operacion/ventanas_sonda.py --ventanas extraccion/ventanas_meta.csv $PREF \
  --dns calidad-contraste-dns.json --salida calidad-sonda.json
# hashes de todas las salidas de la fase A y comparación con el cierre original
( cd "$P" && find . -path ./generador -prune -o -path ./registros -prune -o -type f -print0 | sort -z | xargs -0 sha256sum ) > "$A/salidas.sha256"
( cd "$ORIG" && for f in $(cd "$P" && find . -path ./generador -prune -o -path ./registros -prune -o -type f -print | sort); do
    [ -f "$f" ] && echo "$(sha256sum < "$f" | cut -c1-64)  $f" || echo "ausente_en_original  $f"; done ) > "$A/original.sha256"
echo "fase A fin $(date -u +%FT%TZ)"

# ---------- Fase B: entrada sintética repetida ----------
for K in 1 2 4 8; do
  B=$W/B-x$K; mkdir -p "$B/cap"
  python3 "$H/replicar_pcap.py" dir "$CAP/pcap" "$B/cap/pcap" --veces $K --desfase "$DESFASE" > "$B/replica-pcap.json"
  python3 "$H/replicar_pcap.py" eve "$CAP/eve" "$B/cap/eve" --veces $K --desfase "$DESFASE" > "$B/replica-eve.json"
  python3 "$H/replicar_pcap.py" fichero "$P/registros/extremo-$ID.pcap" "$B/extremo.pcap" --veces $K --desfase "$DESFASE" > "$B/replica-extremo.json"
  du -sb "$B/cap/pcap" "$B/cap/eve" "$B/extremo.pcap" > "$B/entradas.du"
  cd "$B"
  M extraer $B python3 $C/extraccion/extraer_v2.py "$B/cap" --salida extraccion
  [ $K -le 4 ] && M verificar $B python3 $C/extraccion/verificar_v2.py "$B/cap" --salida extraccion --max-filas 40 --historia-s 230
  M calidad_copias $B python3 $C/captura/copias_espejo.py "$B/cap/pcap" --salida calidad-copias-espejo.json --detalle-umbral 0.4
  M calidad_extremo $B python3 $C/captura/comparar_extremo.py --extremo "$B/extremo.pcap" --sensor "$B/cap/pcap" --salida calidad-extremo.json
  du -sb "$B/extraccion" > "$B/salidas.du"
  echo "fase B x$K fin $(date -u +%FT%TZ)"
done
free -b > "$W/free-fin.txt"; df -B1 / > "$W/df-fin.txt"; uptime > "$W/uptime-fin.txt"
echo "fin $(date -u +%FT%TZ)"; touch "$W/TERMINADO"
