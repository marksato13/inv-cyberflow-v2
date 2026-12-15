#!/usr/bin/env bash
# Despliega un tgz de `git archive` en bastión, Sensor1, Clientes (~/cyberflow-v2/codigo) y el
# registrador DNS en DC1 (~/cyberflow-v2/servidor). Corre en el BASTIÓN como gadmin.
#   bash desplegar_codigo.sh codigo-<commit>.tgz <commit>
# Conserva el código anterior como codigo-<VERSION anterior> (no borra nada) y escribe VERSION.
# No se debe usar con una ejecución en curso (comprueba que no haya archivador ni generador).
set -euo pipefail
TGZ=${1:?tgz}; VER=${2:?commit}
SSH="ssh -n -o BatchMode=yes -o ConnectTimeout=8"
if $SSH sensor1 "pgrep -f '[a]rchivar_v2.py' >/dev/null" || $SSH clientes "pgrep -f '[c]lientes_lab_v2.py' >/dev/null"; then
  echo "hay una ejecución en curso: no se despliega"; exit 1; fi
sha256sum "$TGZ"
DNS=servidor/registro_dns_v2.py
# git archive usa rutas sin prefijo; los paquetes compuestos de tar usan ./.
lista=$(tar -tzf "$TGZ")
if ! grep -Fxq "$DNS" <<<"$lista"; then
  DNS=./$DNS
  grep -Fxq "$DNS" <<<"$lista"
fi
registrador=$(mktemp)
trap 'rm -f -- "$registrador"' EXIT
tar -xOzf "$TGZ" "$DNS" > "$registrador"
test -s "$registrador"
instalar='set -e; tar -tzf /tmp/'$(basename "$TGZ")' >/dev/null;
  cd ~/cyberflow-v2; ant=$(cat codigo/VERSION 2>/dev/null || echo desconocida);
  if [ "$ant" != "'$VER'" ]; then [ -e codigo-$ant ] && mv codigo codigo-$ant-$(date +%s) || mv codigo codigo-$ant; fi
  mkdir -p codigo && tar -C codigo -xzf /tmp/'$(basename "$TGZ")' && echo '$VER' > codigo/VERSION && echo "$(hostname): $ant -> $(cat codigo/VERSION)"'
bash -c "$instalar"
for h in sensor1 clientes; do
  scp -q -o BatchMode=yes "$TGZ" "$h:/tmp/"
  $SSH "$h" "$instalar"
done
dns_sha=$(sha256sum "$registrador")
ssh -o BatchMode=yes dcadmin@10.10.10.20 "bash -ec '
  cd ~/cyberflow-v2/servidor
  test ! -e registro_dns_v2.py.antes-$VER
  tmp=\$(mktemp .registro_dns_v2.XXXXXX)
  cat > \"\$tmp\"
  echo \"\${1\}  \$tmp\" | sha256sum --check
  cp -p -- registro_dns_v2.py registro_dns_v2.py.antes-$VER
  chmod --reference=registro_dns_v2.py \"\$tmp\"
  mv -- \"\$tmp\" registro_dns_v2.py
  sha256sum registro_dns_v2.py
' despliegue '${dns_sha%% *}'" < "$registrador"
