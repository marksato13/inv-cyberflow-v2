#!/usr/bin/env bash
# ¿Está el laboratorio parado para V2? Corre en el BASTIÓN (gadmin), solo lectura. Una línea JSON por
# comprobación; sale con 0 si V2 está parado y la infraestructura permanente de V1 sigue en pie.
#
# Sustituye la comprobación improvisada de la 7.ª revisión, que preguntaba por `tcpdump-ring`: esa unidad
# NO existe en Sensor1 (LoadState not-found) y `systemctl is-active` responde «inactive» para una unidad
# inexistente, así que «tcpdump-ring inactivo» no decía nada (BLOQUE1-REVISION-8, §4). El anillo que copia
# el archivador V2 es /var/lib/ppi-motor-capture, de la unidad ppi-motor-capture.service (V1, permanente).
set -u
SSH="ssh -n -o BatchMode=yes -o ConnectTimeout=8"
fallos=0
no_verificados=0
ok() {
    local detalle=${3:0:500}
    detalle=${detalle//$'\r'/ }
    detalle=${detalle//$'\n'/ }
    detalle=${detalle//$'\t'/ }
    detalle=${detalle//\\/\\\\}
    detalle=${detalle//\"/\\\"}
    printf '{"comprobacion":"%s","resultado":"%s","detalle":"%s"}\n' "$1" "$2" "$detalle"
    case "$2" in
        fallo) fallos=$((fallos+1)) ;;
        no_verificado) no_verificados=$((no_verificados+1)) ;;
    esac
}

# pgrep: 0 = proceso encontrado; 1 = ninguno; cualquier otro retorno = inspección fallida.
# SSH devuelve el código remoto o 255 si no pudo conectar, así que también queda no verificado.
remote_pgrep() {
    local etiqueta=$1 host=$2 patron=$3 salida rc
    salida=$($SSH "$host" "pgrep -af '$patron'" 2>&1)
    rc=$?
    case "$rc" in
        0) if [ -n "$salida" ]; then ok "$etiqueta" fallo "$salida"
           else ok "$etiqueta" no_verificado "pgrep rc=0 sin salida en $host"; fi ;;
        1) ok "$etiqueta" ok "ninguno" ;;
        *) ok "$etiqueta" no_verificado "pgrep/SSH rc=$rc en $host: $salida" ;;
    esac
}

# Bastión: candado y procesos de una ejecución
if [ -e "$HOME/cyberflow-v2/CAPTURA_EN_CURSO" ] || [ -L "$HOME/cyberflow-v2/CAPTURA_EN_CURSO" ]; then
    ok bastion_candado fallo "existe CAPTURA_EN_CURSO"
elif [ -d "$HOME/cyberflow-v2" ] && [ -r "$HOME/cyberflow-v2" ] && [ -x "$HOME/cyberflow-v2" ]; then
    ok bastion_candado ok "sin candado"
else
    ok bastion_candado no_verificado "directorio de ejecución ausente o inaccesible"
fi
p=$(pgrep -af '[l]anzar_v2|[c]errar_v2|[s]ondeo_span|[v]igia_v2|[v]igilar_referencias|[v]erificacion_dirigida' 2>&1)
rc=$?
case "$rc" in
    0) if [ -n "$p" ]; then ok bastion_procesos fallo "$p"
       else ok bastion_procesos no_verificado "pgrep rc=0 sin salida"; fi ;;
    1) ok bastion_procesos ok "ninguno" ;;
    *) ok bastion_procesos no_verificado "pgrep rc=$rc: $p" ;;
esac

# Sensor1: nada de V2; V1 permanente en pie (anillo escribiéndose, Suricata, limpieza)
remote_pgrep sensor1_procesos_v2 sensor1 '[a]rchivar_v2|[v]2ctl|[s]uricata_stats'
s=$($SSH sensor1 'systemctl is-active ppi-motor-capture suricata cyberflow-limpieza.timer' 2>&1)
rc=$?
if [ "$rc" -eq 0 ] && [ "$s" = $'active\nactive\nactive' ]; then
    ok sensor1_v1_servicios ok "ppi-motor-capture, suricata, limpieza activos"
elif [ "$rc" -eq 3 ] && [[ "$s" == *inactive* || "$s" == *failed* ]]; then
    ok sensor1_v1_servicios fallo "systemctl rc=$rc: $s"
else
    ok sensor1_v1_servicios no_verificado "systemctl/SSH rc=$rc: $s"
fi
ring_cmd="python3 -c 'import os,time; p=\"/var/lib/ppi-motor-capture\"; x=[e.stat().st_mtime for e in os.scandir(p) if e.name.startswith(\"live-\") and \".pcap\" in e.name]; print(\"sin_ficheros\" if not x else max(0,int(time.time()-max(x))))'"
a=$($SSH sensor1 "$ring_cmd" 2>&1)
rc=$?
if [ "$rc" -ne 0 ]; then
    ok sensor1_anillo no_verificado "anillo/SSH rc=$rc: $a"
elif [ "$a" = sin_ficheros ]; then
    ok sensor1_anillo fallo "sin ficheros live-*.pcap*"
elif [[ "$a" =~ ^[0-9]+$ ]]; then
    if [ "$a" -lt 15 ]; then ok sensor1_anillo ok "ultimo PCAP hace ${a} s"
    else ok sensor1_anillo fallo "ultimo PCAP hace ${a} s"; fi
else
    ok sensor1_anillo no_verificado "edad del anillo ilegible: $a"
fi
s=$($SSH sensor1 'systemctl show tcpdump-ring -p LoadState --value' 2>&1)
rc=$?
if [ "$rc" -eq 0 ]; then
    ok sensor1_unidad_tcpdump_ring ok "LoadState $s (no es el anillo; solo informativo)"
else
    ok sensor1_unidad_tcpdump_ring no_verificado "systemctl/SSH rc=$rc: $s"
fi
s=$($SSH sensor1 'cat ~/cyberflow-v2/codigo/VERSION' 2>&1)
rc=$?
if [ "$rc" -eq 0 ] && [ -n "$s" ]; then
    ok sensor1_codigo ok "$s"
else
    ok sensor1_codigo no_verificado "VERSION/SSH rc=$rc: $s"
fi

# Clientes: resolver identidad vigente por nombre y VMX; nunca confiar en un VMID histórico.
inventario=$($SSH esxi-hv-datos 'vim-cmd vmsvc/getallvms' 2>&1)
rc=$?
if [ "$rc" -ne 0 ]; then
    ok clientes_esxi no_verificado "inventario/SSH rc=$rc: $inventario"
else
    vmid=$(python3 -c '
import re, sys
coincidencias = []
for linea in sys.stdin:
    m = re.match(r"^\s*(\d+)\s+(.*?)\s+\[[^]]+\]\s+(\S+)(?:\s|$)", linea)
    if not m:
        continue
    vmid, nombre, vmx = m.groups()
    nombre = nombre.lstrip("-").strip()
    if nombre == "LAB-CLIENTES" or vmx == "LAB-CLIENTES/LAB-CLIENTES.vmx":
        coincidencias.append((vmid, nombre, vmx))
if len(coincidencias) != 1 or coincidencias[0][1:] != ("LAB-CLIENTES", "LAB-CLIENTES/LAB-CLIENTES.vmx"):
    print("identidad ausente, ambigua o nombre/VMX discordantes", file=sys.stderr)
    sys.exit(2)
print(coincidencias[0][0])
' <<< "$inventario" 2>&1)
    rc=$?
    if [ "$rc" -ne 0 ]; then
        ok clientes_esxi no_verificado "inventario ilegible rc=$rc: $vmid"
    else
        energia=$($SSH esxi-hv-datos "vim-cmd vmsvc/power.getstate $vmid" 2>&1)
        rc=$?
        case "$rc:$energia" in
            "0:"$'Retrieved runtime info\nPowered off')
                ok clientes_esxi ok "LAB-CLIENTES VMID=$vmid VMX=LAB-CLIENTES/LAB-CLIENTES.vmx; Powered off"
                ok clientes_procesos ok "VM apagada; sin ejecución del invitado"
                ;;
            "0:"$'Retrieved runtime info\nPowered on')
                ok clientes_esxi ok "LAB-CLIENTES VMID=$vmid VMX=LAB-CLIENTES/LAB-CLIENTES.vmx; Powered on"
                remote_pgrep clientes_procesos clientes '[c]lientes_lab_v2|[v]2ctl'
                ;;
            *) ok clientes_esxi no_verificado "energia/SSH rc=$rc VMID=$vmid: $energia" ;;
        esac
    fi
fi

# srv-dmz: sin tcpdump de referencia de V2
remote_pgrep srvdmz_tcpdump_v2 srvdmz '[t]cpdump .*V2-'

# DC1: sin registrador DNS de V2 en marcha (unidades transitorias cf-v2-dns-*)
u=$($SSH dcadmin@10.10.10.20 'systemctl list-units --no-legend --state=active "cf-v2-dns-*"' 2>&1)
rc=$?
if [ "$rc" -ne 0 ]; then
    ok dc1_registro_dns no_verificado "systemctl/SSH rc=$rc: $u"
elif [ -z "$u" ]; then
    ok dc1_registro_dns ok "ninguna unidad cf-v2-dns-* activa"
else
    ok dc1_registro_dns fallo "unidades activas: $u"
fi

if [ "$fallos" -gt 0 ]; then estado=no
elif [ "$no_verificados" -gt 0 ]; then estado=indeterminado
else estado=si; fi
printf '{"parado":"%s","fallos":%d,"no_verificados":%d}\n' "$estado" "$fallos" "$no_verificados"
[ "$estado" = si ]
