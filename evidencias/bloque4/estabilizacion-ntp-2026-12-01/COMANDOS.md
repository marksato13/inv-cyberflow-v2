# B4: comandos y procedencia temporal

## Observación A/B sin tráfico V2

El [protocolo preregistrado](../../../docs/BLOQUE4-PROTOCOLO-ESTABILIZACION-NTP-2026-12-01.md) fijó 36 rondas, una por minuto entre 19:20:00 y 19:55:00 UTC. El intento 19:15–19:16 ejecutó los comandos en el bastión por una comilla incorrecta: cuatro registros rc=127 quedan privados y **fuera de la serie válida**. La corrección y la ventana nueva se publicaron antes de comenzar.

    python scripts/observar_ntp_ab.py --start 2026-12-01T19:20:00Z --rounds 36 --period 60 --output <privado>/observacion-ab-raw-valida.jsonl
    python scripts/evaluar_observacion_ntp_ab.py <privado>/observacion-ab-raw-valida.jsonl serie-saneada.jsonl evaluacion.json

Cada ronda consulta en ambos pfSense: date -u, ntpq -c rv, ntpq -pn, pgrep -x ntpd, ifconfig y democión CARP. Registra UTC previsto/real, retorno, salida y error. Los system.log y ntpd.log completos se conservan privados antes y después; se publica el extracto de eventos pertinente. La serie pública conserva rv, tabla de peers y campos calculados de **todas** las rondas para recalcular el resumen.

    python scripts/evaluar_observacion_ntp_ab.py serie-saneada.jsonl <temporal>/serie-recalculada.jsonl <temporal>/evaluacion-recalculada.json
    python scripts/extraer_eventos_ntp_ab.py --desde 2026-12-01T19:20:00Z --hasta 2026-12-01T19:55:59Z --salida eventos-saneados.json <privado>/A-ntpd-fin.log <privado>/A-system-rotado.log <privado>/A-system-fin.log <privado>/B-ntpd-fin.log <privado>/B-system-fin.log
    python scripts/dictaminar_observacion_ntp_ab.py evaluacion-rondas.json eventos-saneados.json dictamen-observacion.json --log-dir <privado>

Los logs iniciales se copiaron durante la ventana y los finales tras la ronda 35. A rotó system.log a las 19:33 UTC; se conserva system.log.0 además del archivo vigente. B no rotó durante la ventana. El dictaminador comprueba que el prefijo inicial existe en el archivo final o el rotado. La ausencia de eventos publicados puede recalcularse **solo** con los logs privados; se publican sus hashes y la limitación.

## Origen Ansible preparado, DC1 intacto

En el bastión se ejecutó solamente:

    python3 /home/gadmin/preparar_ansible_ntp_dc1_b4.py --diff /home/gadmin/ntp-dc1-b4.patch
    python3 /home/gadmin/preparar_ansible_ntp_dc1_b4.py --apply --diff /home/gadmin/ntp-dc1-b4.patch
    cd /home/gadmin/ansible
    ansible-playbook -i inventory/hosts.ini site_ad_dc.yml --syntax-check
    ansible-playbook -i inventory/hosts.ini site_ad_dc2.yml --syntax-check
    ansible-playbook -i inventory/hosts.ini site_ad_dc.yml --list-tasks --tags tiempo --limit ad-dc
    ansible-inventory --host ad-dc
    python3 /home/gadmin/validar_ansible_ntp_dc1_b4.py --chrony-original /home/gadmin/chrony.conf.dc1.antes-b4-20261201T191914Z
    python3 /home/gadmin/probar_ansible_ntp_dc1_aislado.py --task-file /home/gadmin/ansible/roles/samba_ad_dc/tasks/06_tiempo.yml --chrony-original /home/gadmin/chrony.conf.dc1.antes-b4-20261201T191914Z --result /home/gadmin/ntp-observacion-20261201/ansible-fixture-prueba-corregida.json
    bash -n /home/gadmin/instalar_ansible.sh

La diferencia exacta está en [cambio-ansible.patch](cambio-ansible.patch); [hashes y respaldos](ansible-preparacion.json). El original /etc/chrony/chrony.conf de DC1 tiene SHA-256 113fe862fa38aa7f3c7ed3eb9e3ed6302e590eb0b4702562788e9ebd0d90c520, confirmado de nuevo a 19:29:55 UTC. **No se ejecutó** el playbook sobre DC1.

El primer origen preparado a 19:19 tenía un marcador blockinfile escapado. La prueba Ansible **real sobre una copia aislada** reveló dos fuentes activas en el fixture: pool 10.10.10.1 y server 10.10.10.1. Se conservan el [patch del intento](cambio-ansible-intento-marcador.patch), los tres archivos .intento-marcador-b4-20261201 y el fixture privado. Tras verificar hashes exactos se restauraron los originales en bastión y se reejecutó la preparación corregida a 19:42:20. La misma prueba aislada dio primera pasada changed=2, segunda changed=0 y una única fuente server 10.10.10.1. El validador estático ahora comprueba también el marcador literal.

## Después de autorizar el cambio de DC1

Guardar primero chrony.conf, chronyc tracking/sources y estado del socket de firma. Revisar el tag tiempo en modo check y diff; solo con autorización, aplicar el mismo tag limitado a ad-dc. Estos comandos quedan preparados, **sin ejecutarse en esta entrega**:

    cd /home/gadmin/ansible
    ansible-playbook -i inventory/hosts.ini site_ad_dc.yml --tags tiempo --limit ad-dc --check --diff
    # Aplicación futura autorizada:
    # ansible-playbook -i inventory/hosts.ini site_ad_dc.yml --tags tiempo --limit ad-dc --diff
    ssh dcadmin@10.10.10.20 'date -u +%FT%TZ; sha256sum /etc/chrony/chrony.conf; /usr/sbin/chronyd -p -f /etc/chrony/chrony.conf; chronyc -n sources; chronyc -n tracking; ls -ld /var/lib/samba/ntp_signd'
    ssh sensor1 'date -u +%FT%TZ; timedatectl show -p NTPSynchronized; timedatectl timesync-status'

La configuración efectiva debe contener solo server 10.10.10.1 iburst y ninguna otra directiva de fuente; chronyc debe seleccionar únicamente esa dirección, con alcance y referencia frescos. ntpsigndsocket, permisos _chrony, cliente AD con NTP firmado y Kerberos deben seguir operativos. Sensor1 conserva 10.10.60.1. Un check satisfactorio no sustituye la comprobación después de aplicar.

Para revertir **solo el origen Ansible**, guardar primero el estado nuevo y restaurar los tres respaldos .antes-b4-20261201T194220Z indicados en ansible-preparacion.json, comprobando hashes. Si el cambio futuro llegara a aplicarse en DC1, usar el respaldo de chrony.conf creado por Ansible, reiniciar solo chrony y verificar fuente anterior, firma y AD. No se efectuó reversión aquí.

## Tres tandas vigiladas posteriores: procedimiento preparado

Comprobar primero hashes idénticos de sondar_ntp_kernel.py (145dd493b75bdd36455e5a003796ac5d89e2f533ed776556545eb2baf13671c2) y vigilar_reloj_c10.py (ced0c5ddfa09e080c9435b19210c801a496b166f8329e03a9704de918295cac1) en bastión, Sensor1 y DC1. Desde bastión, crear ID y directorio nuevos; fijar T0 UTC redondeado al minuto, al menos tres minutos futuro; HASTA=T0+152 s. Lanzar los dos vigilantes de MONOTONIC_RAW antes de T0 con intervalo de 1 s y guardar stdout/stderr separados:

    ID="PRE-DC1-$(date -u +%Y%m%dT%H%M%SZ)"
    set -euo pipefail
    D="/home/gadmin/cyberflow-v2/diagnostico-c10/$ID"
    mkdir "$D"
    trap 'rc=$?; if [ "$rc" -ne 0 ]; then printf "fallo_preflight_rc=%s utc=%s\n" "$rc" "$(date -u +%FT%TZ)" >"$D/fallo-preflight.txt"; fi' EXIT
    T0=$(( (($(date -u +%s) + 239) / 60) * 60 ))
    HASTA=$((T0 + 152))
    ssh -n sensor1 python3 /home/m4rk/cyberflow-v2/codigo/operacion/vigilar_reloj_c10.py - --hasta-epoch "$HASTA" >"$D/vigilante-sensor.jsonl" 2>"$D/vigilante-sensor.stderr" & VS=$!
    ssh -n dcadmin@10.10.10.20 python3 /home/dcadmin/cyberflow-v2/codigo/operacion/vigilar_reloj_c10.py - --hasta-epoch "$HASTA" >"$D/vigilante-dc1.jsonl" 2>"$D/vigilante-dc1.stderr" & VD=$!

En T0, T0+60 y T0+120 lanzar simultáneamente, con --inicio-epoch igual al instante programado, las dos sondas de ocho muestras y cuatro segundos hacia 10.10.10.1. Guardar códigos de salida, stdout y stderr de cada proceso; abortar al primer no-cero, alerta, proceso muerto o evidencia ilegible, conservando motivo. Auditar cada par:

    T=$((T0 + 60 * i))  # i=0,1,2
    ssh -n sensor1 python3 /home/m4rk/cyberflow-v2/codigo/operacion/sondar_ntp_kernel.py 10.10.10.1 --muestras 8 --intervalo 4 --inicio-epoch "$T" >"$D/tanda-$T-sensor.json" 2>"$D/tanda-$T-sensor.stderr" & PS=$!
    ssh -n dcadmin@10.10.10.20 python3 /home/dcadmin/cyberflow-v2/codigo/operacion/sondar_ntp_kernel.py 10.10.10.1 --muestras 8 --intervalo 4 --inicio-epoch "$T" >"$D/tanda-$T-dc1.json" 2>"$D/tanda-$T-dc1.stderr" & PD=$!
    RC_S=0; RC_D=0
    wait "$PS" || RC_S=$?
    wait "$PD" || RC_D=$?
    printf 'rc_sensor=%s rc_dc1=%s\n' "$RC_S" "$RC_D" >"$D/tanda-$T-rc.txt"
    test "$RC_S" -eq 0 && test "$RC_D" -eq 0 && kill -0 "$VS" && kill -0 "$VD"
    ! grep -q '"alerta"' "$D/vigilante-sensor.jsonl"
    ! grep -q '"alerta"' "$D/vigilante-dc1.jsonl"
    python3 /home/gadmin/cyberflow-v2/codigo/operacion/auditar_ntp_kernel.py --exigir-tanda "$D/tanda-$T-sensor.json" "$D/tanda-$T-dc1.json" "$D/tanda-$T-auditoria.json"

En cada tanda guardar de nuevo chronyc sources/tracking de DC1 y ntpq -c rv/-pn de A. Tras esperar los dos vigilantes hasta HASTA, construir manifiesto con los tres previsto_epoch y rutas de ambos JSON y auditar la serie:

    RC_VS=0; RC_VD=0
    wait "$VS" || RC_VS=$?
    wait "$VD" || RC_VD=$?
    printf 'rc_vigilante_sensor=%s rc_vigilante_dc1=%s\n' "$RC_VS" "$RC_VD" >"$D/vigilantes-rc.txt"
    test "$RC_VS" -eq 0 && test "$RC_VD" -eq 0
    python3 - "$D" "$T0" <<'PY'
    import json, sys
    from pathlib import Path
    d, start = Path(sys.argv[1]), int(sys.argv[2])
    rows = [{"previsto_epoch": t, "sensor1": f"tanda-{t}-sensor.json", "dc1": f"tanda-{t}-dc1.json"}
            for t in (start, start + 60, start + 120)]
    (d / "manifiesto.json").write_text(json.dumps({"tandas": rows}, indent=2) + "\n")
    PY
    python3 /home/gadmin/cyberflow-v2/codigo/operacion/auditar_serie_ntp_c10.py "$D/manifiesto.json" "$D/vigilante-sensor.jsonl" "$D/vigilante-dc1.jsonl" "$D/serie-preflight.json" --desde-epoch "$T0" --hasta-epoch "$((T0+120))" --periodo-s 60 --muestras-por-tanda 8 --duracion-tanda-s 32 --exigir-cobertura

Aceptar la puerta diagnóstica solo con tres tandas precision_condicionada, incertidumbre total ≤0,25 ms en cada una, vigilantes sin alerta/hueco, referencia, stratum y refid constantes. Una falla o ausencia **no autoriza** la hora diagnóstica. Las tandas anteriores al NAT no demuestran mejora. Incluso tres favorables no corrigen el piloto ni certifican C10 ≤5 ms por bloque.
