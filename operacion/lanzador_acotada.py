"""Lanzador de UNA comprobacion acotada. Sin reintentos y sin desplazar T0.

Corrige el lanzamiento 1 de ACOTADA-R2-20261207, que invoco al supervisor ~103 s antes de T0:
`comprobacion_acotada.precondiciones` exige t0 in [ahora+5, ahora+60] y lo rechazo
(`t0_sin_margen_fijado`) antes de abrir el intento. Las condiciones del supervisor no se
cambian. El lanzador espera hasta T0-40, vuelve a comprobar con la MISMA funcion del
supervisor que el preflight sigue vigente y solo entonces lo invoca. Si la ventana se
pierde, o el preflight caduco, registra no-iniciada y termina: no mueve T0 ni relanza.
"""
import hashlib
import json
import subprocess
import sys
import time
from pathlib import Path

ESPERA_HASTA = 40   # segundos antes de T0 en que se invoca al supervisor
MARGEN_MIN = 6      # el supervisor exige >= 5 s; 1 s de holgura para su propia lectura


def decidir(plan, base, ahora, precondiciones):
    """('esperar', s) | ('invocar', None) | ('no_iniciar', motivo). No tiene efectos."""
    t0 = plan['t0']
    if ahora < t0 - ESPERA_HASTA:
        return 'esperar', t0 - ESPERA_HASTA - ahora
    if t0 - ahora < MARGEN_MIN:
        return 'no_iniciar', 'ventana_perdida'
    try:
        precondiciones(plan, base, ahora)
    except Exception as exc:  # noqa: BLE001 - cualquier rechazo del supervisor impide invocar
        return 'no_iniciar', 'precondiciones:' + str(exc)
    return 'invocar', None


def esperar_e_invocar(plan, base, precondiciones, ejecutar, guardar, reloj=time.time, dormir=time.sleep, registrar=None):
    registrar = registrar or (lambda **x: None)
    while True:
        accion, dato = decidir(plan, base, reloj(), precondiciones)
        if accion == 'esperar':
            dormir(min(dato, 0.2))
            continue
        if accion == 'no_iniciar':
            guardar(base / 'no-iniciada.json', dict(motivo=dato, epoch=reloj(), t0=plan['t0'],
                                                     intento_consumido=False, t0_desplazado=False, relanzado=False))
            registrar(evento='no_iniciada', motivo=dato)
            return dict(aprobada=False, iniciada=False, motivo=dato)
        registrar(evento='precondiciones_vigentes_invocando_supervisor', t0_menos_ahora=plan['t0'] - reloj())
        return ejecutar(base)


def main(argv):
    """Uso: python3 lanzador_acotada.py <base> <commit> <fuentes_diagnosticas.json>"""
    base = Path(argv[1]); commit = argv[2]; diag = json.loads(Path(argv[3]).read_text())
    op = base / 'operacion'
    sys.path.insert(0, str(op))
    from crear_plan_acotada import crear
    from comprobacion_acotada import guardar, precondiciones, ejecutar
    import datetime

    def registrar(**x):
        x['epoch'] = time.time()
        with (base / 'lanzador.jsonl').open('a') as f:
            f.write(json.dumps(x) + '\n')
    for n in ('plan.json', 'intento.lock', 'no-iniciada.json', 'resultado.json'):
        assert not (base / n).exists(), 'ya existe ' + n
    t0 = int(time.time()) + 120
    plan = crear(base, t0)
    utc = lambda e: datetime.datetime.fromtimestamp(e, datetime.timezone.utc).isoformat()
    cal = {k: utc(t0 + v) for k, v in dict(t0=0, captura_desde=8, captura_hasta=200, ntp_1=48, ntp_8=160, dns_1=48,
                                           dns_32=172, fin_tanda=168, cierre=210, maximo=240).items()}
    guardar(base / 'aceptacion-previa.json', dict(
        commit=commit, id=base.name, registrado_epoch=time.time(), t0=t0, calendario_utc=cal, maximo_s=240,
        plan_sha256=hashlib.sha256((base / 'plan.json').read_bytes()).hexdigest(),
        fuentes=plan['fuentes'], interfaces_captura=plan['interfaces_captura'],
        filtro_captura='udp port 53 and host 10.10.20.20 and host 10.10.10.20',
        auxiliar_sensor=plan['auxiliar_sensor'], fuentes_diagnosticas=diag,
        invocacion_supervisor=f'en T0-{ESPERA_HASTA} s tras revalidar precondiciones; ventana perdida = no iniciada, sin mover T0',
        criterios=['todas las precondiciones verificadas', '8 consultas NTP integras por equipo, origen explicito, slots absolutos',
                   '32 anclas DNS completas, sin descartes ni ambiguos',
                   'C10 original sobre captura completa, ambas medianas <=5ms y cobertura primer/ultimo cuarto',
                   'vigilantes, supervisor, controlador y vigia conformes', 'cierre <=210s y parada efectiva <=240s',
                   'pfSense observa las consultas NTP con origen 10.10.60.46 y 10.10.10.46 (diagnostico, no criterio C10)'],
        reintentos=0, perfiles=False, continuar_hora=False))
    registrar(evento='plan_fijado', t0=t0, calendario=cal)
    import base64
    blob = base64.b64encode((base / 'plan.json').read_bytes()).decode()
    for host, spec in {s['host']: s for s in plan['trabajadores'].values()}.items():
        if host == 'localhost':
            continue
        script = ('from pathlib import Path;import base64;p=Path(' + repr(spec['plan']) + ');f=p.open("xb");'
                  'f.write(base64.b64decode(' + repr(blob) + '));f.close()')
        r = subprocess.run(['ssh', '-o', 'BatchMode=yes', host, 'python3 -'], input=script, text=True, capture_output=True, timeout=8)
        if r.returncode:
            guardar(base / 'no-iniciada.json', dict(motivo='distribucion_plan_fallida', host=host, stderr=r.stderr,
                                                     epoch=time.time(), intento_consumido=False))
            return 3
    with (base / 'preflight.stdout').open('x') as f, (base / 'preflight.stderr').open('x') as e:
        try:
            rc = subprocess.run(['python3', str(op / 'preflight_acotada.py'), str(base)], stdout=f, stderr=e,
                                timeout=max(.01, t0 - ESPERA_HASTA - 5 - time.time())).returncode
        except subprocess.TimeoutExpired:
            rc = 124
    registrar(evento='preflight_terminado', rc=rc, resultado=(base / 'preflight.stdout').read_text())
    if rc != 0:
        guardar(base / 'no-iniciada.json', dict(motivo='preflight_no_conforme', rc=rc, epoch=time.time(), intento_consumido=False))
        return 3
    pf = []
    for nombre, ifz, ip in [('sensor', 'vmx3.60', '10.10.60.46'), ('dc1', 'vmx3.10', '10.10.10.46')]:
        cmd = f"sleep {max(0, t0 + 20 - int(time.time()))}; timeout 170 tcpdump -n -l -tt -i {ifz} -c 64 'udp port 123 and host {ip}'"
        out = (base / f'pfsense-ntp-{nombre}.txt').open('x')
        pf.append((subprocess.Popen(['ssh', '-n', '-o', 'BatchMode=yes', diag['pfsense'], cmd], stdout=out, stderr=subprocess.STDOUT), out))
    try:
        r = esperar_e_invocar(plan, base, precondiciones, ejecutar, guardar, registrar=registrar)
    except Exception as exc:
        guardar(base / 'error-orquestador.json', dict(error=repr(exc), epoch=time.time()))
        raise
    finally:
        for p, out in pf:
            try:
                p.wait(timeout=max(1, t0 + 200 - time.time()))
            except subprocess.TimeoutExpired:
                p.kill()
            out.close()
    registrar(evento='resultado', aprobada=r.get('aprobada'), error=r.get('error'), iniciada=r.get('iniciada', True))
    return 0 if r.get('aprobada') else 3


if __name__ == '__main__':
    sys.exit(main(sys.argv))
