"""Preflight efectivo de la hora integrada. NO envia consultas NTP ni DNS ni trafico de perfiles.

Solo lectura salvo dos acciones ya propias de lanzar_v2.sh y sin trafico: registrar la exclusion
de V1 para la ventana planificada (exclusion_v1.py) y un eco ICMP por fuente diagnostica para que
pfSense A observe el origen real. Escribe precondiciones.json (consumido por hora_integrada).
"""
import argparse
import hashlib
import json
import shlex
import subprocess
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import calendario_hora as cal
import volumen_datos as vd
from hora_integrada import guardar, REQUISITOS, HOSTS as HOSTS_NTP

HOSTS = dict(HOSTS_NTP, clientes='clientes', srvdmz='srvdmz')
GB = 10                       # mismo valor que la hora del 07-dic (lanzar_v2.sh ... 10)
BASTION_MIN_MB = 600          # evidencia de una hora completa en el bastion (estimacion: <250 MB)
NOMBRES_REMOTOS = ('sonda_hora.py', 'calendario_hora.py', 'calendario_acotado.py', 'sondar_ntp_kernel.py',
                   'vigilar_reloj_c10.py', 'observacion_intervalos.py', 'adquirir_reloj.py', 'diagnostico_ntp.py')


def ssh(host, cmd, timeout=8):
    argv = ['sh', '-c', cmd] if host == 'localhost' else ['ssh', '-n', '-o', 'BatchMode=yes', '-o', 'ConnectTimeout=4', host, cmd]
    try:
        r = subprocess.run(argv, capture_output=True, text=True, timeout=timeout)
        return dict(rc=r.returncode, stdout=r.stdout, stderr=r.stderr, epoch=time.time())
    except subprocess.TimeoutExpired as e:
        return dict(rc=124, stdout=str(e.stdout or ''), stderr='timeout', epoch=time.time())


def ejecutar(base):
    base = Path(base); plan = cal.validar(json.loads((base / 'plan.json').read_text())); x = cal.derivados(plan['p'])
    checks, relojes = {}, {}

    def record(name, data, ok):
        f = 'previa-' + name + '.json'; guardar(base / f, data)
        checks[name] = dict(ok=bool(ok), archivo=f, sha256=hashlib.sha256((base / f).read_bytes()).hexdigest())

    fuentes, rutas, origen = {}, {}, {}
    for who in ('sensor', 'dc1'):
        s = plan['fuentes'][who]; host = HOSTS[who]
        q = ssh(host, shlex.join(['ip', '-j', 'address', 'show', 'dev', s['dev']]) + '; cat ' +
                shlex.quote('/var/lib/cyberflow-reservas/' + s['ip'] + '.json'))
        try:
            dec = json.JSONDecoder(); dirs, fin = dec.raw_decode(q['stdout']); res = json.loads(q['stdout'][fin:])
            locales = [(a['local'], a['prefixlen']) for d in dirs for a in d['addr_info']]
            fuentes[who] = dict(q, ok=(s['ip'], 32) in locales and res.get('ip') == s['ip'] and res.get('fuera_pool_dhcp') is True)
        except (ValueError, KeyError, TypeError):
            fuentes[who] = dict(q, ok=False)
        q = ssh(host, shlex.join(['ip', '-j', 'route', 'get', s['vip'], 'from', s['ip']]))
        try:
            r = json.loads(q['stdout']); rutas[who] = dict(q, ok=q['rc'] == 0 and len(r) == 1 and r[0].get('from') == s['ip'] and r[0].get('dev') == s['dev'])
        except ValueError:
            rutas[who] = dict(q, ok=False)
        interfaz = 'vmx3.60' if who == 'sensor' else 'vmx3.10'
        cmd = shlex.join(['timeout', '6', 'tcpdump', '-n', '-c', '1', '-i', interfaz, f'icmp and src host {s["ip"]} and dst host {s["vip"]}'])
        with ThreadPoolExecutor(max_workers=1) as pool:
            fut = pool.submit(ssh, 'admin@10.10.10.2', cmd, 9); time.sleep(.7)
            eco = ssh(host, shlex.join(['ping', '-n', '-I', s['ip'], '-c', '1', '-W', '2', s['vip']])); visto = fut.result()
        origen[who] = dict(servidor=visto, eco=eco, ok=visto['rc'] == 0 and eco['rc'] == 0 and (s['ip'] + ' > ' + s['vip'] + ':') in visto['stdout'])
    record('fuentes', fuentes, all(v['ok'] for v in fuentes.values()))
    record('rutas', rutas, all(v['ok'] for v in rutas.values()))
    record('origen_servidor', origen, all(v['ok'] for v in origen.values()))

    esperado = {'sensor': 'Server: 10.10.60.1 ', 'dc1': '^* 10.10.10.1 ', 'clientes': 'Server: 10.10.20.1 ', 'srvdmz': ''}
    for rol, host in HOSTS.items():
        q = ssh(host, 'timedatectl show -p NTPSynchronized; ' + ('chronyc -n sources' if rol == 'dc1' else 'timedatectl timesync-status --no-pager'))
        q['ok'] = q['rc'] == 0 and 'NTPSynchronized=yes' in q['stdout'] and esperado[rol] in q['stdout']
        relojes['sensor1' if rol == 'sensor' else rol] = q
    record('relojes', relojes, all(v['ok'] for v in relojes.values()))
    est = {r: ssh(HOSTS[r], 'systemctl is-active ' + ('chrony' if r == 'dc1' else 'systemd-timesyncd')) for r in ('sensor', 'dc1', 'clientes')}
    record('daemons', est, all(v['rc'] == 0 and v['stdout'].strip() == 'active' for v in est.values()))
    q = ssh('admin@10.10.10.2', 'cat /var/etc/ntpd.conf; ntpq -c rv; ntpq -c sysstats')
    record('protecciones_ntp', q, q['rc'] == 0 and 'restrict default kod limited nomodify nopeer notrap' in q['stdout']
           and 'sync_ntp' in q['stdout'] and 'leap_none' in q['stdout'])
    r = subprocess.run(['bash', str(Path(__file__).with_name('comprobar_parado.sh'))], capture_output=True, text=True, timeout=60)
    record('v2_parado', dict(rc=r.returncode, stdout=r.stdout, stderr=r.stderr), r.returncode == 0)

    # Aislamiento V1: la misma orden que lanzar_v2.sh, para la ventana completa planificada.
    tope = x['hasta'] + cal.MARGEN_FIN + 3600
    excl = ssh('sensor1', f"python3 /home/m4rk/cyberflow-v2/codigo/operacion/exclusion_v1.py --desde {x['p'] - 600} --hasta {tope + 600}", 30)
    lab = subprocess.run(['bash', str(Path(__file__).with_name('preflight_lab.sh')), str(x['p']), str(tope), str(GB)],
                         capture_output=True, text=True, timeout=180)
    lineas = [json.loads(l) for l in lab.stdout.splitlines() if l.startswith('{')]
    res = {l.get('comprobacion'): l.get('resultado') for l in lineas if 'comprobacion' in l}
    record('aislamiento_v1', dict(exclusion=excl, preflight_lab=lineas), excl['rc'] == 0 and res.get('exclusion_v1') == 'ok'
           and res.get('agente_v1_sombra') == 'ok')
    record('span', lineas, lab.returncode == 0 and all(v == 'ok' for v in res.values()))
    # Bastión: volumen /srv/cf-datos montado (ext4, LABEL=cf-datos, distinto de la raíz), en rw, con
    # escritura+fsync comprobada y espacio; y el directorio del intento dentro de él. Sin alternativa.
    vol = vd.comprobar(minimo_mb=BASTION_MIN_MB)
    en_vol = vd.dentro(base)
    record('almacenamiento', dict(bastion_volumen=vol, directorio_en_volumen=en_vol, bastion_min_mb=BASTION_MIN_MB,
                                  sensor1=res.get('sensor1_espacio')),
           vol['ok'] and en_vol and res.get('sensor1_espacio') == 'ok')
    ref = dict(eve=ssh('sensor1', 'f=/var/log/suricata/v2/eve.json; echo $(( $(date +%s) - $(stat -c %Y $f) ))'),
               anillo=res.get('sensor1_anillo'), servidor_dmz=res.get('servidor_v2'),
               dc1_registro=ssh(HOSTS['dc1'], 'test -f /home/dcadmin/cyberflow-v2/servidor/registro_dns_v2.py && echo ok'))
    eve_edad = ref['eve']['stdout'].strip()
    record('referencias', ref, eve_edad.isdigit() and int(eve_edad) < 60 and ref['anillo'] == 'ok'
           and ref['servidor_dmz'] == 'ok' and ref['dc1_registro']['stdout'].strip() == 'ok')
    perm = dict(dc1=ssh(HOSTS['dc1'], 'sudo -n tcpdump -D >/dev/null && sudo -n timeout --version >/dev/null && sudo -n /bin/kill -0 $$ && echo ok'),
                srvdmz=ssh('srvdmz', 'sudo -n tcpdump -D >/dev/null && echo ok'),
                pfsense=ssh('admin@10.10.10.2', 'tcpdump --version >/dev/null 2>&1; echo ok'))
    record('permisos', perm, all(v['rc'] == 0 and v['stdout'].strip().endswith('ok') for v in perm.values()))
    hashes = []
    for rol in ('sensor', 'dc1'):
        d = plan['remoto'][rol]['dir']
        q = ssh(HOSTS[rol], shlex.join(['sha256sum'] + [d + '/' + n for n in NOMBRES_REMOTOS]) + '; python3 -c ' +
                shlex.quote(f'import sys;sys.path.insert(0,{d!r});from adquirir_reloj import cargar,leer;print(leer(cargar()[1]))'))
        vistos = {Path(l.split()[-1]).name: l.split()[0] for l in q['stdout'].splitlines() if len(l.split()) == 2 and len(l.split()[0]) == 64}
        q['coinciden'] = q['rc'] == 0 and all(vistos.get(n) == plan['hashes'][n] for n in NOMBRES_REMOTOS); hashes.append(q)
    loc = Path(__file__).parent
    hashes.append(dict(host='bastion', coinciden=all(hashlib.sha256((loc / n).read_bytes()).hexdigest() == h
                                                    for n, h in plan['hashes_bastion'].items())))
    record('hashes', hashes, all(q['coinciden'] for q in hashes))
    resultado = dict(epoch=time.time(), plan_sha256=hashlib.sha256((base / 'plan.json').read_bytes()).hexdigest(),
                     comprobaciones=checks, relojes_inicio=relojes)
    guardar(base / 'precondiciones.json', resultado)
    ok = all(checks.get(n, {}).get('ok') is True for n in REQUISITOS)
    print(json.dumps(dict(preflight=ok, pendientes=[n for n in REQUISITOS if not checks.get(n, {}).get('ok')])))
    return 0 if ok else 3


if __name__ == '__main__':
    p = argparse.ArgumentParser(); p.add_argument('directorio', type=Path); a = p.parse_args()
    raise SystemExit(ejecutar(a.directorio))
