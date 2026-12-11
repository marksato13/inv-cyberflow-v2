"""Controlador de UNA hora diagnostica integrada. Sin reintentos, sin mover P, sin 49 h.

Orden: plan prospectivo (sha) -> verificacion offline del calendario -> preflight efectivo ->
supervisor temporal (3 tandas previas) -> lanzar_v2.sh UNA vez (solo tras aprobar) -> anclas DNS
y su referencia DC1 -> vigilancia hasta fin de captura -> cerrar_v2.sh UNA vez -> C10 de anclas ->
comprobar_parado.sh. Si falta una condicion antes de lanzar: no se genera trafico de perfiles.

Uso (bastion): python3 hora_controlador.py <directorio_nuevo> <commit> <manifiesto_hashes.json>
"""
import hashlib
import json
import math
import os
import shlex
import subprocess
import sys
import time
from pathlib import Path

import calendario_hora as cal
import volumen_datos as vd
from hora_integrada import guardar, leer, sha

ROOT = Path('/home/gadmin/cyberflow-v2')   # solo código; los datos van a /srv/cf-datos (volumen_datos)
OP = ROOT / 'codigo/operacion'
EJECUCIONES = vd.RAIZ / 'ejecuciones'      # lanzar_v2.sh crea aquí <ID> desde el 10-dic
REV = 'cyberflow-v2/revisiones/HORA-INT-20261207'
REMOTO = {'sensor': dict(dir='/home/m4rk/' + REV + '/operacion', registros='/home/m4rk/' + REV + '/registros-{id}'),
          'dc1': dict(dir='/home/dcadmin/' + REV + '/operacion', registros='/home/dcadmin/' + REV + '/registros-{id}'),
          'clientes': dict(dir='/home/adminclientes/' + REV + '/operacion', registros='/home/adminclientes/' + REV + '/registros-{id}')}
S1 = '/home/m4rk/cyberflow-v2'
CL = '/home/adminclientes/cyberflow-v2'
DC1 = 'dcadmin@10.10.10.20'
ANTELACION_P = 420           # P = siguiente minuto tras ahora+420 (preflight ~2 min + margen)


def ssh(host, cmd):
    return ['ssh', '-n', '-o', 'BatchMode=yes', '-o', 'ConnectTimeout=8', host, cmd]


class Controlador:
    def __init__(self, base, commit, hashes):
        self.base = Path(base); self.commit = commit; self.hashes = hashes
        self.resultado = dict(generacion_iniciada=False, reintentos=0, continuar_49h=False)
        self.ej = None; self.procs = {}; self.archivos = []

    def registrar(self, **x):
        x['epoch'] = time.time()
        with (self.base / 'controlador.jsonl').open('a') as f:
            f.write(json.dumps(x) + '\n')
        print(json.dumps(x), flush=True)

    def run(self, nombre, cmd, timeout=None, env=None, stdout_file=None):
        t0 = time.time()
        if stdout_file:
            with (self.base / stdout_file).open('x') as f:
                r = subprocess.run(cmd, stdout=f, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL, timeout=timeout, env=env)
            dato = dict(cmd=cmd, rc=r.returncode, salida=stdout_file)
        else:
            r = subprocess.run(cmd, capture_output=True, text=True, stdin=subprocess.DEVNULL, timeout=timeout, env=env)
            dato = dict(cmd=cmd, rc=r.returncode, stdout=r.stdout[-20000:], stderr=r.stderr[-4000:])
        dato.update(inicio_epoch=t0, fin_epoch=time.time()); guardar(self.base / nombre, dato)
        return r

    def plan(self):
        p = math.ceil((time.time() + ANTELACION_P) / 60) * 60
        v = cal.verificar_offline(p)
        guardar(self.base / 'calendario-verificacion.json', v)
        if not v['ok']:
            raise RuntimeError('calendario_no_verificado')
        ident = 'HORA-INT-%d' % p
        remoto = {k: dict(dir=r['dir'], registros=r['registros'].format(id=ident)) for k, r in REMOTO.items()}
        plan = dict(cal.plan_base(p), id=ident, commit=self.commit, remoto=remoto,
                    hashes=self.hashes['remotos'], hashes_bastion=self.hashes['bastion'],
                    programa='diagnostico-c10-60m.json', programa_sha256=self.hashes['programa'],
                    lanzador='bash lanzar_v2.sh diagnostico-c10-60m.json HORA-INT 10',
                    tipo_ejecucion='verificacion_dirigida')
        guardar(self.base / 'plan.json', plan)
        x = v['derivados']
        utc = lambda e: time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime(e))
        guardar(self.base / 'aceptacion-previa.json', dict(
            commit=self.commit, id=ident, registrado_epoch=time.time(), plan_sha256=sha(self.base / 'plan.json'),
            calendario_utc=dict(p=utc(x['p']), previas=[utc(t) for t in x['previas']], desde=utc(x['desde']),
                                hasta=utc(x['hasta']), primera_tanda_hora=utc(x['hora'][0]), ultima_tanda_hora=utc(x['hora'][-1]),
                                anclas=[utc(x['anclas'][0]), utc(x['anclas'][-1])], captura_hasta_prevista=utc(x['captura_hasta_prevista']),
                                vigilancia_hasta=utc(x['vigilancia_hasta'])),
            criterios=['preflight efectivo completo (13 condiciones) o no se genera trafico',
                       '3 tandas previas APTO, 8 consultas por equipo con origen diagnostico, decision <= +124 s',
                       '21 tandas de la hora APTO; RATE, timeout o identidad cambiada = fallo y parada',
                       'vigilantes con observacion completa [P, H+156] e identidad valida en toda la serie',
                       'generacion 3600 s completa, captura completa, cierre unico (C1-C13 vigentes, sin cambiar criterios)',
                       'C10 formal de la ejecucion; C10 de las 60 anclas como medida auxiliar preregistrada',
                       'extraccion 28 caracteristicas y paridad con el motor segun cerrar_v2.sh',
                       'atribucion fisica indeterminada sin cotas; sin repeticion; sin 49 h'],
            reintentos=0, continuar_49h=False))
        self.registrar(evento='plan_fijado', p=p, desde=x['desde'], hasta=x['hasta'])
        return plan, x

    def detectar_ejecucion(self, antes):
        nuevos = set(EJECUCIONES.glob('V2-HORA-INT-*')) - antes
        return nuevos.pop() if len(nuevos) == 1 else None

    def lanzar_anclas(self, plan, x):
        ident = self.ej.name
        dc = plan['remoto']['dc1']; cl = plan['remoto']['clientes']
        for nombre, host, cmd in (
                ('captura-anclas-dc1', DC1, shlex.join(['python3', dc['dir'] + '/captura_anclas_dc1.py', '--dir',
                                                         dc['registros'] + '/anclas-dc1', '--hasta', str(x['hasta'] + 150)])),
                ('anclas', 'clientes', 'mkdir -p ' + shlex.quote(cl['registros']) + ' && ' + shlex.join(
                    ['python3', cl['dir'] + '/anclas_dns_hora.py', '--desde', str(x['desde']), '--ejecucion', ident,
                     '--registro', cl['registros'] + '/anclas.jsonl']))):
            out = (self.base / (nombre + '.salida.jsonl')).open('x'); self.archivos.append(out)
            self.procs[nombre] = subprocess.Popen(ssh(host, cmd), stdin=subprocess.DEVNULL, stdout=out, stderr=subprocess.STDOUT)
            self.registrar(evento='iniciado', proceso=nombre, pid=self.procs[nombre].pid)

    def parar(self, plan, x):
        self.run('cancelacion-final.json', ['python3', str(OP / 'control_temporal_c10.py'), 'cancelar', str(self.base),
                                            '--motivo', 'secuencia_detenida_sin_reintento'], timeout=30)
        if self.ej is not None:
            self.run('generador-parada.json', ssh('clientes', f'python3 {CL}/codigo/operacion/v2ctl.py parar --ejecucion {self.ej.name} --motivo secuencia_detenida'), timeout=60)
            self.run('archivador-parada.json', ssh('sensor1', f"pkill -INT -f '[a]rchivar_v2.py --ejecucion {self.ej.name}'; rc=$?; test $rc -eq 0 -o $rc -eq 1"), timeout=30)
        h = str(x['vigilancia_hasta'])
        for n, host in (('sensor', 'sensor1'), ('dc1', DC1)):
            self.run(f'temporal-parada-{n}.json', ssh(host, f"pkill -TERM -f '[v]igilar_reloj_c10.py.*--hasta-epoch {h}'; pkill -TERM -f '[s]onda_hora.py'; rc=$?; test $rc -eq 0 -o $rc -eq 1"), timeout=30)
        self.run('anclas-parada.json', ssh('clientes', "pkill -TERM -f '[a]nclas_dns_hora.py'; rc=$?; test $rc -eq 0 -o $rc -eq 1"), timeout=30)
        self.run('captura-anclas-dc1-parada.json', ssh(DC1, "pkill -TERM -f '[c]aptura_anclas_dc1.py'; rc=$?; test $rc -eq 0 -o $rc -eq 1"), timeout=30)

    def recoger_anclas(self, plan, x):
        """Copia anclas y PCAP DC1 de anclas al bastion y a Sensor1; evalua C10 auxiliar en Sensor1."""
        for nombre, p in self.procs.items():
            if nombre in ('anclas', 'captura-anclas-dc1') and p.poll() is None:
                try:
                    p.wait(timeout=max(1, x['hasta'] + 170 - time.time()))
                except subprocess.TimeoutExpired:
                    p.kill()
        cl, dc = plan['remoto']['clientes'], plan['remoto']['dc1']
        dest = self.base / 'anclas'; dest.mkdir()
        copias = [('clientes', cl['registros'] + '/anclas.jsonl', 'anclas.jsonl')] + [
            (DC1, dc['registros'] + '/anclas-dc1/' + n, n) for n in ('anclas-dc1.pcap', 'anclas-dc1-manifiesto.json', 'anclas-dc1.tcpdump.log')]
        estado = []
        for host, remoto, local in copias:
            r = subprocess.run(['scp', '-q', '-o', 'BatchMode=yes', host + ':' + remoto, str(dest / local)], capture_output=True, text=True, timeout=60)
            estado.append(dict(origen=host + ':' + remoto, rc=r.returncode, stderr=r.stderr[-300:],
                               sha256=hashlib.sha256((dest / local).read_bytes()).hexdigest() if r.returncode == 0 else None))
        guardar(self.base / 'anclas-copias.json', estado)
        if any(e['rc'] for e in estado):
            return dict(ok=False, motivo='copias_anclas_incompletas')
        P = f'{S1}/pruebas/{self.ej.name}/anclas-entrada'
        r = subprocess.run(['scp', '-q', '-o', 'BatchMode=yes', '-r', str(dest), 'sensor1:' + P], capture_output=True, text=True, timeout=120)
        if r.returncode:
            return dict(ok=False, motivo='copia_a_sensor1:' + r.stderr[-200:])
        r = self.run('anclas-c10-salida.json', ssh('sensor1', shlex.join(
            ['python3', plan['remoto']['sensor']['dir'] + '/cierre_anclas_hora.py', '--ejecucion', self.ej.name,
             '--anclas', P + '/anclas.jsonl', '--dc1-pcap', P + '/anclas-dc1.pcap', '--dc1-manifiesto', P + '/anclas-dc1-manifiesto.json'])), timeout=1800)
        return dict(ok=r.returncode == 0, rc=r.returncode)

    def ejecutar(self):
        # Volumen de datos antes de escribir nada: el directorio debe estar en /srv/cf-datos montado y
        # escribible; si no, se sale con rc 4 sin crear el directorio (sin vuelta a la raíz).
        vol = vd.comprobar(minimo_mb=vd.MINIMO_HORA_MB)
        if not (vol['ok'] and vd.dentro(self.base.parent)):
            print(json.dumps(dict(estado='no_iniciada', motivo='volumen_datos_no_conforme', base=str(self.base),
                                  base_en_volumen=vd.dentro(self.base.parent), volumen=vol)), flush=True)
            return 4
        os.environ['TMPDIR'] = str(vd.ruta('tmp', minimo_mb=vd.MINIMO_HORA_MB))   # temporales de todos los hijos
        self.base.mkdir(parents=False, exist_ok=False)
        guardar(self.base / 'volumen-datos.json', vol)
        plan, x = self.plan()
        try:
            r = self.run('preflight.json', ['python3', str(OP / 'preflight_hora.py'), str(self.base)], timeout=300)
            if r.returncode:
                guardar(self.base / 'no-iniciada.json', dict(motivo='preflight_no_conforme', salida=r.stdout[-2000:],
                                                             epoch=time.time(), trafico_generado=False))
                self.resultado.update(estado='no_iniciada', motivo='preflight_no_conforme')
                return 3
            env = dict(os.environ, CF_ADQUIRENTE_RELOJ='nativo')
            out = (self.base / 'supervisor.salida.txt').open('x'); self.archivos.append(out)
            self.procs['supervisor'] = subprocess.Popen([sys.executable, str(OP / 'hora_integrada.py'), str(self.base)],
                                                        stdin=subprocess.DEVNULL, stdout=out, stderr=subprocess.STDOUT, env=env)
            self.registrar(evento='supervisor_iniciado', pid=self.procs['supervisor'].pid)
            while not (self.base / 'preflight-aprobado.json').exists():
                if (self.base / 'fallo.json').exists() or self.procs['supervisor'].poll() is not None:
                    raise RuntimeError('preflight_temporal_abortado')
                if time.time() > x['preflight_decidido_antes'] + 30:
                    raise RuntimeError('preflight_temporal_fuera_de_plazo')
                time.sleep(1)
            r = self.run('puerta-previa-lanzador.json', ['python3', str(OP / 'control_temporal_c10.py'), 'comprobar', str(self.base), '--solo-preflight'], timeout=60)
            if r.returncode:
                raise RuntimeError('puerta_temporal_no_conforme')
            self.registrar(evento='tres_tandas_aprobadas_lanzador_unico')
            antes = set(EJECUCIONES.glob('V2-HORA-INT-*'))
            env = dict(os.environ, CF_TIPO_EJECUCION='verificacion_dirigida', CF_CONTROL_TIEMPO_C10_DIR=str(self.base))
            r = self.run('lanzador-resultado.json', ['bash', str(OP / 'lanzar_v2.sh'), 'diagnostico-c10-60m.json', 'HORA-INT', '10'],
                         env=env, stdout_file='lanzador.log', timeout=x['desde'] - time.time() + 300)
            self.ej = self.detectar_ejecucion(antes)
            guardar(self.base / 'ejecucion.json', dict(rc=r.returncode, ejecucion=str(self.ej) if self.ej else None))
            if r.returncode:
                raise RuntimeError('lanzador_fallo_sin_repeticion')
            if self.ej is None:
                raise RuntimeError('ejecucion_no_identificada')
            self.resultado.update(generacion_iniciada=True, ejecucion=self.ej.name)
            self.registrar(evento='generacion_iniciada', ejecucion=self.ej.name)
            self.lanzar_anclas(plan, x)
            while time.time() < x['hasta'] + cal.MARGEN_FIN + 5:
                if (self.base / 'fallo.json').exists():
                    raise RuntimeError('supervisor_fallo_durante_hora')
                if self.procs['supervisor'].poll() is not None and not (self.base / 'fin.json').exists():
                    raise RuntimeError('supervisor_terminado_sin_fin')
                vig = self.ej / 'vigia.jsonl'
                if vig.exists() and 'control_temporal_fallido' in vig.read_text():
                    raise RuntimeError('vigia_fallo_temporal')
                time.sleep(2)
            try:
                rc = self.procs['supervisor'].wait(timeout=max(1, x['espera_vigilantes_hasta'] + 90 - time.time()))
            except subprocess.TimeoutExpired:
                raise RuntimeError('supervisor_sin_cierre')
            if rc != 0 or leer(self.base / 'fin.json').get('estado') != 'completo':
                raise RuntimeError('supervisor_no_completo')
            self.resultado['estado'] = 'hora_terminada_pendiente_cierre'
        except Exception as exc:  # noqa: BLE001
            self.resultado.update(estado='detenida', error=str(exc)); self.registrar(evento='detenida', error=str(exc))
        finally:
            if self.resultado.get('estado') == 'detenida':
                self.parar(plan, x)
            if self.resultado['generacion_iniciada']:
                self.registrar(evento='cierre_unico', ejecucion=self.ej.name)
                r = self.run('cierre-resultado.json', ['bash', str(OP / 'cerrar_v2.sh'), self.ej.name], stdout_file='cierre.log', timeout=7200)
                self.resultado['cierre_rc'] = r.returncode
                try:
                    self.resultado['anclas'] = self.recoger_anclas(plan, x)
                except Exception as exc:  # noqa: BLE001
                    self.resultado['anclas'] = dict(ok=False, motivo=str(exc)[:300])
            r = self.run('parada-final-integrada.json', ['bash', str(OP / 'comprobar_parado.sh')], timeout=120)
            self.resultado['parada_rc'] = r.returncode
            # Compresión al cierre (decisión 11-dic): solo con el supervisor terminado; la escritura en vivo
            # no cambia. Un fichero que no verifica conserva su original (comprimir_cierre.py).
            sup = self.procs.get('supervisor')
            if sup is not None and sup.poll() is None:
                self.resultado['compresion'] = dict(ok=False, motivo='supervisor_en_curso_no_se_comprime')
            elif sup is not None:
                try:
                    import comprimir_cierre
                    c = comprimir_cierre.comprimir(self.base)
                    self.resultado['compresion'] = dict(ok=c['ok'], resultados=c['resultados'])
                except Exception as exc:  # noqa: BLE001 - nunca afecta al dictamen ni retira originales
                    self.resultado['compresion'] = dict(ok=False, motivo=str(exc)[:300])
            for f in self.archivos:
                f.close()
            guardar(self.base / 'resultado-integrado.json', self.resultado)
            self.registrar(evento='resultado', **{k: v for k, v in self.resultado.items() if k != 'anclas'})
        return 0 if self.resultado.get('estado') == 'hora_terminada_pendiente_cierre' and self.resultado.get('cierre_rc') == 0 else 3


if __name__ == '__main__':
    base, commit, manifiesto = sys.argv[1:4]
    raise SystemExit(Controlador(base, commit, json.loads(Path(manifiesto).read_text())).ejecutar())
