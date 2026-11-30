#!/usr/bin/env bash
# Se ejecuta SOLO en el bastión. Instala componentes diagnósticos, no inicia V2.
set -euo pipefail
BASE=/home/gadmin/cyberflow-v2
NOMBRE=c10-control-e36e63d-20261130
ETAPA=$BASE/despliegues/$NOMBRE
ARCHIVOS=(lanzar_v2.sh cerrar_v2.sh vigia_v2.py control_temporal_c10.py
          ejecutar_supervision_c10.py vigilar_reloj_c10.py sondar_ntp_kernel.py
          auditar_ntp_kernel.py auditar_serie_ntp_c10.py evaluar_ntp_comun.py)
REMOTOS=(sensor1 dcadmin@10.10.10.20)
DIRS=(/home/m4rk/cyberflow-v2 /home/dcadmin/cyberflow-v2)

echo "inicio_utc=$(date -u +%FT%TZ)"
bash "$BASE/codigo/operacion/comprobar_parado.sh"
echo '== hashes del paquete'
(cd "$ETAPA/nuevo" && sha256sum -c "$ETAPA/SHA256SUMS")
echo '== base remota conocida'
printf '%s  %s\n' \
  8ce92eeeb3b37ccec9d29dd9f19ad928ca6fbe2b64d021059768750cff1fee48 "$BASE/codigo/operacion/lanzar_v2.sh" \
  ca5feb29b7b83eafc6fb3b06d121e2e8b48ef03e6df280f68edc2096b1aba50d "$BASE/codigo/operacion/cerrar_v2.sh" \
  3e1f95faf044eed077ea3d3c73ec982740fe94cda3ec0e2d5aa697b080c8b483 "$BASE/codigo/operacion/vigia_v2.py" | sha256sum -c -

for i in 0 1; do
  h=${REMOTOS[$i]}; d=${DIRS[$i]}
  ssh -n "$h" "mkdir -p $d/codigo/operacion $d/despliegues/$NOMBRE/nuevo $d/despliegues/$NOMBRE/respaldo"
  for f in vigilar_reloj_c10.py sondar_ntp_kernel.py; do
    scp -q -p "$ETAPA/nuevo/$f" "$h:$d/despliegues/$NOMBRE/nuevo/$f"
    esperado=$(awk -v n="$f" '$2 == n {print $1}' "$ETAPA/SHA256SUMS")
    observado=$(ssh -n "$h" "sha256sum $d/despliegues/$NOMBRE/nuevo/$f | cut -c1-64")
    [ "$esperado" = "$observado" ]
  done
done

echo '== respaldos previos'
mkdir -p "$ETAPA/respaldo/bastion"
for f in "${ARCHIVOS[@]}"; do
  if [ -e "$BASE/codigo/operacion/$f" ]; then
    cp -p "$BASE/codigo/operacion/$f" "$ETAPA/respaldo/bastion/$f"
  fi
done
for i in 0 1; do
  h=${REMOTOS[$i]}; d=${DIRS[$i]}
  for f in vigilar_reloj_c10.py sondar_ntp_kernel.py; do
    ssh -n "$h" "if [ -e $d/codigo/operacion/$f ]; then cp -p $d/codigo/operacion/$f $d/despliegues/$NOMBRE/respaldo/$f; fi"
  done
done

echo '== instalación'
for f in "${ARCHIVOS[@]}"; do
  cp -p "$ETAPA/nuevo/$f" "$BASE/codigo/operacion/$f"
done
for i in 0 1; do
  h=${REMOTOS[$i]}; d=${DIRS[$i]}
  for f in vigilar_reloj_c10.py sondar_ntp_kernel.py; do
    ssh -n "$h" "cp -p $d/despliegues/$NOMBRE/nuevo/$f $d/codigo/operacion/$f"
  done
done

echo '== verificación instalada'
for f in "${ARCHIVOS[@]}"; do
  esperado=$(awk -v n="$f" '$2 == n {print $1}' "$ETAPA/SHA256SUMS")
  observado=$(sha256sum "$BASE/codigo/operacion/$f" | cut -c1-64)
  [ "$esperado" = "$observado" ]
  echo "bastion $f $observado"
done
for i in 0 1; do
  h=${REMOTOS[$i]}; d=${DIRS[$i]}
  for f in vigilar_reloj_c10.py sondar_ntp_kernel.py; do
    esperado=$(awk -v n="$f" '$2 == n {print $1}' "$ETAPA/SHA256SUMS")
    observado=$(ssh -n "$h" "sha256sum $d/codigo/operacion/$f | cut -c1-64")
    [ "$esperado" = "$observado" ]
    echo "$h $f $observado"
  done
done
bash -n "$BASE/codigo/operacion/lanzar_v2.sh" "$BASE/codigo/operacion/cerrar_v2.sh"
python3 -m py_compile "$BASE/codigo/operacion/"{vigia_v2,control_temporal_c10,ejecutar_supervision_c10,vigilar_reloj_c10}.py
bash "$BASE/codigo/operacion/comprobar_parado.sh"
echo "fin_utc=$(date -u +%FT%TZ)"
