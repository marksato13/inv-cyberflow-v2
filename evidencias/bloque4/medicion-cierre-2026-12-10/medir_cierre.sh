#!/usr/bin/env bash
# Mide disco y memoria del análisis de cierre (paso 5 de cerrar_v2.sh) sobre una COPIA de una ejecución
# cerrada. Lee las capturas originales solo en lectura y escribe todo en una carpeta nueva. No toca
# pruebas/<ID>, capturas/<ID> ni servicios. Corre en Sensor1 como m4rk, con nice/ionice.
#   bash medir_cierre.sh V2-HORA-INT-20261207T232800Z /home/m4rk/medir-cierre-20261210
set -u
ID=${1:?ID}; W=${2:?carpeta_nueva}
S1=/home/m4rk/cyberflow-v2; C=$S1/codigo; ORIG=$S1/pruebas/$ID; CAP=$S1/capturas/$ID
mkdir "$W" || exit 2                      # carpeta nueva: nunca reutilizar
P=$W/$ID; mkdir -p "$P"
libre() { df -B1 --output=avail / | tail -1 | tr -d ' '; }
L0=$(libre); T0=$(date +%s.%N)
( while :; do printf '{"t":%s,"libre_raiz":%s,"du_trabajo":%s,"du_tmp":%s}\n' "$(date +%s.%N)" "$(libre)" \
      "$(du -sb "$W" 2>/dev/null | cut -f1)" "$(du -sb /tmp 2>/dev/null | cut -f1)"; sleep 1; done ) > "$W/muestras.jsonl" &
MUESTREO=$!
cp -a "$ORIG/generador" "$ORIG/registros" "$P/"
L_COPIA=$(libre)
cd "$P"; mkdir -p cobertura; ulimit -v 4000000
paso() { local n=$1; shift; local t=$(date +%s.%N) rc
  /usr/bin/time -v -o "$W/time-$n.txt" nice -n 19 ionice -c3 "$@" > "$W/salida-$n.txt" 2>&1; rc=$?
  printf '{"paso":"%s","rc":%d,"inicio":%s,"fin":%s,"rss_kb":%s,"libre_tras":%s}\n' "$n" "$rc" "$t" "$(date +%s.%N)" \
    "$(awk -F': ' '/Maximum resident/{print $2}' "$W/time-$n.txt")" "$(libre)" >> "$W/pasos.jsonl"; }
paso conciliar python3 $C/operacion/conciliar_v2.py --transacciones generador/$ID/transacciones-*.jsonl \
  --servidor registros/servidor-http-80.jsonl registros/servidor-https-443.jsonl --dns registros/dns-$ID.jsonl --salida conciliacion
paso cobertura python3 $C/captura/cobertura_v2.py --capturas $CAP --transacciones generador/$ID/transacciones-*.jsonl \
  --salida cobertura/cobertura.json --csv cobertura/cobertura.csv
paso fronteras python3 $C/extraccion/metadatos_v2.py fronteras --generador generador/$ID --salida fronteras.json
paso extraer python3 $C/extraccion/extraer_v2.py $CAP --salida extraccion --fronteras fronteras.json
paso verificar python3 $C/extraccion/verificar_v2.py $CAP --salida extraccion --fronteras fronteras.json --max-filas 40 --historia-s 230
paso calidad_copias python3 $C/captura/copias_espejo.py $CAP/pcap --salida calidad-copias-espejo.json --detalle-umbral 0.4
DNSP=""; [ -s registros/dns-$ID.pcap ] && DNSP="--pcap registros/dns-$ID.pcap"
SONDASP=""; [ -s generador/$ID/preflight.jsonl ] && SONDASP="--sondas generador/$ID/preflight.jsonl"
paso calidad_dns python3 $C/captura/contraste_dns.py --transacciones generador/$ID/transacciones-*.jsonl --dc1 registros/dns-$ID.jsonl \
  --capturas $CAP $DNSP $SONDASP --salida calidad-contraste-dns.json --csv calidad-contraste-dns.csv
[ -s registros/extremo-$ID.pcap ] && paso calidad_extremo python3 $C/captura/comparar_extremo.py --extremo registros/extremo-$ID.pcap \
  --sensor $CAP/pcap --salida calidad-extremo.json
paso metadatos python3 $C/extraccion/metadatos_v2.py metadatos --capturas $CAP --extraccion extraccion --generador generador/$ID \
  --cobertura cobertura/cobertura.csv --conciliacion conciliacion/conciliacion.jsonl
PREF=""; [ -s generador/$ID/preflight.jsonl ] && PREF="--preflight generador/$ID/preflight.jsonl"
paso calidad_sonda python3 $C/operacion/ventanas_sonda.py --ventanas extraccion/ventanas_meta.csv $PREF \
  --dns calidad-contraste-dns.json --salida calidad-sonda.json
sleep 2; kill $MUESTREO
python3 - "$W" "$L0" "$L_COPIA" "$T0" "$ORIG" "$P" <<'PY'
import json, os, sys, hashlib
W, L0, LC, T0, ORIG, P = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), float(sys.argv[4]), sys.argv[5], sys.argv[6]
m = [json.loads(l) for l in open(W + '/muestras.jsonl') if l.strip().endswith('}')]
pasos = [json.loads(l) for l in open(W + '/pasos.jsonl')]
def du(p): return sum(os.path.getsize(os.path.join(d, f)) for d, _, fs in os.walk(p) for f in fs)
salidas = {n: du(os.path.join(P, n)) if os.path.isdir(os.path.join(P, n)) else os.path.getsize(os.path.join(P, n))
           for n in os.listdir(P) if n not in ('generador', 'registros')}
# comparar las salidas con las del cierre original (mismo código => mismo contenido esperado)
def sha(p): return hashlib.sha256(open(p, 'rb').read()).hexdigest()
iguales = {}
for n in ('fronteras.json', 'cobertura/cobertura.csv', 'extraccion/ventanas_meta.csv', 'calidad-copias-espejo.json'):
    a, b = os.path.join(ORIG, n), os.path.join(P, n)
    iguales[n] = (sha(a) == sha(b)) if os.path.exists(a) and os.path.exists(b) else None
r = dict(inicio_epoch=T0, duracion_s=round(m[-1]['t'] - T0, 1), muestras=len(m),
         copia_entradas_bytes=L0 - LC,
         pico_disco_bytes=max(L0 - x['libre_raiz'] for x in m),
         pico_trabajo_bytes=max(x['du_trabajo'] for x in m), final_trabajo_bytes=m[-1]['du_trabajo'],
         pico_tmp_sobre_inicio_bytes=max(x['du_tmp'] for x in m) - m[0]['du_tmp'],
         salidas_bytes=salidas, salidas_total_bytes=sum(salidas.values()),
         rss_max_kb={p['paso']: p['rss_kb'] for p in pasos}, rc={p['paso']: p['rc'] for p in pasos},
         duracion_paso_s={p['paso']: round(p['fin'] - p['inicio'], 1) for p in pasos},
         salidas_iguales_al_cierre_original=iguales)
json.dump(r, open(W + '/resumen.json', 'w'), indent=1); print(json.dumps(r))
PY
