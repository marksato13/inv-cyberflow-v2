"""Supervisor temporal de UNA hora diagnostica integrada (tipo hora_integrada_v1).

Integra las correcciones validadas en ACOTADA-R3 sin tocar el contrato historico de
ejecutar_supervision_c10.ejecutar():
  - adquisicion NTP con origen diagnostico ligado y slots absolutos (sonda_hora.py) y
    asociacion TX por peticion completa (sondar_ntp_kernel, diagnostico_adquisicion_v3);
  - persistencia fila a fila (fsync) y corte de la tanda al primer error/RATE;
  - coordinacion de identidad: desde +116 la auditoria queda 'pendiente' solo si todo lo
    observado es conforme y falta el extremo final de identidad; plazo +124; vencido = fallo;
  - cierre: vigilantes hasta H+157, espera hasta H+160, ultima linea completa.
Calendario: calendario_hora.py (tandas cada 180 s, 8 consultas a 16 s, 3 previas).
"""
import argparse
import hashlib
import json
import os
import shlex
import subprocess
import sys
import time
from pathlib import Path

import calendario_hora as cal
from calendario_hora import TIPO, REGLA, AUDITORIA_DESDE, FIN_TANDA

MODO = 'vip_mismo_reloj'
HOSTS = {'sensor': 'sensor1', 'dc1': 'dcadmin@10.10.10.20'}
REQUISITOS = ('hashes', 'fuentes', 'rutas', 'origen_servidor', 'relojes', 'daemons', 'protecciones_ntp',
              'v2_parado', 'span', 'almacenamiento', 'aislamiento_v1', 'referencias', 'permisos')
PRECONDICIONES_MAX_S = 300
EVENTOS_DIR = 'auditoria-eventos'   # auditoria_eventos_v2 (operacion/auditoria_eventos_pf.py)
EVENTOS_PERIODO_S = 60              # newsyslog conserva 7 ficheros: 60 s deja margen a >= 6 rotaciones por consulta
EVENTOS_ESPERA_S = 90               # plazo de la consulta posterior a cada ventana


def guardar(path, dato):
    with Path(path).open('x', encoding='utf-8', newline='\n') as f:
        json.dump(dato, f, ensure_ascii=False, indent=2); f.write('\n')


def leer(path):
    dato = json.loads(Path(path).read_text(encoding='utf-8-sig'))
    if not isinstance(dato, dict):
        raise ValueError('objeto JSON requerido')
    return dato


def lineas_completas(path):
    """Filas JSON terminadas en salto de linea; un fragmento final es escritura en curso."""
    texto = Path(path).read_text(encoding='utf-8')
    return [json.loads(x) for x in texto.split('\n')[:-1]]


class SerieVips:
    """Lectura incremental de vigilante-vips.jsonl (10-dic, 49 h).

    Equivale a validar_reloj_vips.validar(lineas_completas(ruta), ...) sobre el contenido actual, pero
    solo lee las filas nuevas terminadas en salto de linea y conserva el estado acumulado de identidad
    (validar_reloj_vips._Identidad: sin listas de filas), la ultima fila y el numero de filas. Memoria
    acotada y coste por llamada proporcional a lo nuevo. Si el fichero fue sustituido, truncado o su
    ultima fila consumida ya no coincide, se relee desde el principio (misma semantica que la lectura
    integra). Una fila ilegible lanza ValueError sin avanzar: cada llamada posterior vuelve a fallar.
    """

    def __init__(self, ruta):
        self.ruta = Path(ruta)
        self._reiniciar()

    def _reiniciar(self, ident=None):
        import validar_reloj_vips as vip
        self.estado, self.ultima, self.pos, self.ident, self.cola = vip._Identidad(), None, 0, ident, b''

    def actualizar(self):
        with self.ruta.open('rb') as f:
            st = os.fstat(f.fileno())
            ident = (st.st_dev, st.st_ino)
            coherente = self.ident == ident and st.st_size >= self.pos
            if coherente and self.cola:
                f.seek(self.pos - len(self.cola))
                coherente = f.read(len(self.cola)) == self.cola
            if not coherente:
                self._reiniciar(ident)
            f.seek(self.pos)
            for raw in f:
                if not raw.endswith(b'\n'):
                    break                                   # escritura en curso
                fila = json.loads(raw.decode('utf-8'))   # como lineas_completas: sin BOM
                self.estado.consumir(fila)
                self.ultima, self.cola = fila, raw
                self.pos += len(raw)
        return self

    def resumen(self, desde, hasta):
        return self.estado.resumen(desde, hasta)


_series = {}


def serie_vips(ruta):
    """Lector incremental por proceso y por fichero (supervisor, vigia, control temporal)."""
    clave = str(Path(ruta).resolve())
    if clave not in _series:
        _series[clave] = SerieVips(ruta)
    return _series[clave].actualizar()


def evento(base, tipo, **datos):
    with (Path(base) / 'registro.jsonl').open('a', encoding='utf-8', newline='\n') as f:
        f.write(json.dumps(dict(epoch=time.time(), tipo=tipo, **datos), ensure_ascii=False) + '\n')


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def precondiciones(plan, base, ahora):
    """Preflight efectivo registrado (preflight_hora.py) vigente, del mismo plan y sin fallos."""
    cal.validar(plan)
    r = leer(base / 'precondiciones.json')
    if r.get('plan_sha256') != sha(base / 'plan.json'):
        raise ValueError('precondiciones_de_otro_plan')
    if not 0 <= ahora - r['epoch'] <= PRECONDICIONES_MAX_S:
        raise ValueError('precondiciones_caducadas')
    for nombre in REQUISITOS:
        x = r.get('comprobaciones', {}).get(nombre, {})
        if x.get('ok') is not True:
            raise ValueError('precondicion:' + nombre)
    if not ahora + 30 <= plan['p'] <= ahora + PRECONDICIONES_MAX_S + 120:
        raise ValueError('p_sin_margen_fijado')
    return r


def decidir(base, t0, ahora):
    """Decision de la tanda t0, sin convertir 'pendiente' en conformidad (regla de ACOTADA-R3).

    Pendiente solo si TODO lo observado es conforme salvo que la ultima lectura de identidad
    aun no alcanza t0+116. Cualquier problema, lectura invalida, hueco o fallo NTP decide de
    inmediato. Llegado t0+124 sin decision: fallo.
    """
    from diagnostico_ntp import auditar, APTO
    import validar_reloj_vips as vip
    t0 = int(t0); desde, hasta = t0, t0 + AUDITORIA_DESDE
    vencido = ahora >= t0 + FIN_TANDA
    rutas = [base / f'tanda-{t0}-{r}.json' for r in ('sensor', 'dc1')]
    try:
        sensor, dc1 = leer(rutas[0]), leer(rutas[1])
    except (OSError, ValueError):
        if vencido:
            return dict(estado='fallo', motivo='tanda_fuera_de_plazo:ntp_final_ausente')
        return dict(estado='pendiente', motivo='ntp_final_ausente')
    try:
        # Lectura incremental (49 h): mismo resultado que validar(lineas_completas(...)) sin releer el fichero.
        serie = serie_vips(base / 'vigilante-vips.jsonl')
    except (OSError, ValueError) as e:
        return dict(estado='fallo', motivo='identidad_ilegible:' + type(e).__name__,
                    auditoria=auditar(sensor, dc1, dict(estado='indeterminado', problemas=[],
                                      insuficiencias=['archivo de identidad ilegible']), MODO))
    ident = serie.resumen(desde, hasta)
    previa = auditar(sensor, dc1, dict(estado='valido'), MODO)
    e = serie.estado   # primero/ultimo: primera y ultima lectura 'vips'; filas: todas las filas completas
    solo_extremo_final = (ident['estado'] == 'indeterminado' and not ident['problemas'] and
                          ident['insuficiencias'] == ['cobertura de identidad incompleta'] and
                          e.lecturas > 0 and e.primero <= desde and e.ultimo < hasta)
    if solo_extremo_final and previa['estado'] == APTO and not vencido:
        return dict(estado='pendiente', motivo='identidad_sin_extremo_final', lecturas=e.filas)
    val = auditar(sensor, dc1, ident, MODO)
    if val['estado'] == APTO and not vencido:
        return dict(estado='apta', auditoria=val, lecturas=e.filas)
    if val['estado'] == APTO:
        motivo = 'tanda_fuera_de_plazo:decision_tras_fin_tanda'
    elif solo_extremo_final and previa['estado'] == APTO:
        motivo = 'tanda_fuera_de_plazo:identidad_sin_extremo_final'
    else:
        motivo = 'tanda_no_conforme'
    return dict(estado='fallo', motivo=motivo, auditoria=val, lecturas=e.filas)


def comprobar(base, ahora=None, vivo=None, solo_preflight=False):
    """Puerta consumida por control_temporal_c10 (lanzar_v2.sh) y por Vigia."""
    import control_temporal_c10 as ct
    vivo = vivo or ct._vivo
    ahora = time.time() if ahora is None else ahora
    base = Path(base)

    def no(m, detalle=''):
        return dict(ok=False, motivo=m, evidencia=str(base), detalle=str(detalle)[:300])
    try:
        plan = cal.validar(leer(base / 'plan.json')); x = cal.derivados(plan['p'])
        if (base / 'fallo.json').exists():
            f = leer(base / 'fallo.json'); return no(f.get('motivo', 'fallo_sin_motivo'), f.get('detalle', ''))
        cfg = leer(base / 'control.json')
        if cfg.get('tipo') != TIPO or cfg.get('regla') != REGLA or cfg.get('plan_sha256') != sha(base / 'plan.json'):
            return no('modo_distinto')
        fin = base / 'fin.json'
        if fin.exists():
            return (dict(ok=True, estado='completo', evidencia=str(base)) if leer(fin).get('estado') == 'completo'
                    else no('supervision_incompleta'))
        if ahora > x['espera_vigilantes_hasta'] + 90:
            return no('supervision_ausente')
        if not vivo(cfg.get('pid_supervisor')):
            return no('proceso_muerto', 'supervisor')
        pre = base / 'preflight-aprobado.json'
        if not pre.exists():
            return no('preflight_temporal_ausente')
        p = leer(pre)
        if p.get('estado') != 'aprobado' or p.get('tandas') != cal.PREVIAS or p.get('regla') != REGLA:
            return no('preflight_temporal_no_aprobado')
        if ahora <= x['vigilancia_hasta'] - 2:  # ultimos 2 s: cierre propio de los vigilantes
            from observacion_intervalos import comprobar_archivo
            for nombre in ('sensor', 'dc1'):
                r = comprobar_archivo(base / f'vigilante-{nombre}.jsonl', ahora, solo_preflight)
                if not r['ok']:
                    return no('exceso_observado' if r.get('fallos') else 'observacion_insuficiente', json.dumps(r))
            try:
                ultima = serie_vips(base / 'vigilante-vips.jsonl').ultima
                if ultima is None:
                    raise IndexError('sin filas completas')
                marca = float(ultima['wall_ns']) / 1e9
                if ultima.get('alerta'):
                    return no('alerta_reloj', ultima['alerta'])
                if marca > ahora + 2 or ahora - marca > 3:
                    return no('vigilante_sin_progreso', 'vips ultima=%s' % marca)
            except (OSError, ValueError, IndexError, KeyError, TypeError) as exc:
                return no('evidencia_ilegible', exc)
            for k in ('pid_vigilante_sensor', 'pid_vigilante_dc1', 'pid_vigilante_vips'):
                if not vivo(cfg.get(k)):
                    return no('proceso_muerto', k)
        if solo_preflight and ahora < x['desde']:
            return dict(ok=True, estado='preflight_aprobado', desde_epoch=x['desde'], hasta_epoch=x['hasta'])
        from diagnostico_ntp import auditar, APTO
        ultimo = None
        for t in x['previas'] + x['hora']:
            if t + FIN_TANDA + 8 > ahora:
                break
            e = leer(base / f'tanda-{t}-estado.json')
            if any(e.get(k) != 0 for k in ('rc_sensor', 'rc_dc1', 'rc_auditoria')):
                return no('salida_no_cero', e)
            a = leer(base / f'tanda-{t}-auditoria.json')
            c = a.get('comparacion') or {}
            r = auditar(leer(base / f'tanda-{t}-sensor.json'), leer(base / f'tanda-{t}-dc1.json'),
                        c.get('identidad_vips'), c.get('modo'))
            if r.get('estado') != APTO or r != a:
                return no('tanda_no_reproducible', t)
            ultimo = t
        return dict(ok=True, estado='vigilando', ultima_tanda_comprobada=ultimo, conforme_observacional=True,
                    desde_epoch=x['desde'], hasta_epoch=x['hasta'], atribucion_causal='indeterminada_sin_cotas',
                    intervalo_fisico_ns=None)
    except FileNotFoundError as exc:
        return no('tanda_ausente', exc)
    except (OSError, ValueError, KeyError, TypeError, IndexError) as exc:
        return no('evidencia_ilegible', exc)


class Supervisor:
    def __init__(self, base, plan, popen=subprocess.Popen, run=subprocess.run, reloj=time.time, dormir=time.sleep):
        self.base, self.plan = Path(base), plan
        self.popen, self.run, self.reloj, self.dormir = popen, run, reloj, dormir
        self.x = cal.derivados(plan['p']); self.procesos = {}; self.archivos = []; self.eventos = None

    def ssh(self, host, *args):
        return ['ssh', '-n', '-o', 'BatchMode=yes', '-o', 'ConnectTimeout=8', host, shlex.join(args)]

    def remoto(self, rol):
        return self.plan['remoto'][rol]

    def iniciar_vigilantes(self):
        h = str(self.x['vigilancia_hasta'])
        for rol in ('sensor', 'dc1'):
            r = self.remoto(rol)
            out = (self.base / f'vigilante-{rol}.jsonl').open('x', encoding='utf-8', newline='\n')
            err = (self.base / f'vigilante-{rol}.stderr.txt').open('x', encoding='utf-8', newline='\n')
            self.archivos += [out, err]
            self.procesos[rol] = self.popen(self.ssh(HOSTS[rol], 'python3', r['dir'] + '/vigilar_reloj_c10.py', '-',
                                                     '--hasta-epoch', h, '--adquirente', 'nativo',
                                                     '--regla', 'observacion_intervalos_v2',
                                                     '--desde-epoch', str(self.plan['p'])),
                                            stdin=subprocess.DEVNULL, stdout=out, stderr=err)
        out = (self.base / 'vigilante-vips.jsonl').open('x', encoding='utf-8', newline='\n')
        err = (self.base / 'vigilante-vips.stderr.txt').open('x', encoding='utf-8', newline='\n')
        self.archivos += [out, err]
        self.procesos['vips'] = self.popen([sys.executable, str(Path(__file__).with_name('validar_reloj_vips.py')),
                                            '--hasta-epoch', h], stdin=subprocess.DEVNULL, stdout=out, stderr=err)
        # auditoria_eventos_v2: sigue la cadena completa de newsyslog de A y B (CARP/ntpd) durante toda la
        # ejecucion y conserva cada tramo leido; sustituye a los marcadores de una sola rotacion.
        (self.base / EVENTOS_DIR).mkdir()
        out = (self.base / 'auditoria-eventos.jsonl').open('x', encoding='utf-8', newline='\n')
        err = (self.base / 'auditoria-eventos.stderr.txt').open('x', encoding='utf-8', newline='\n')
        self.archivos += [out, err]
        self.eventos = self.popen([sys.executable, str(Path(__file__).with_name('auditoria_eventos_pf.py')),
                                   '--dir', str(self.base / EVENTOS_DIR), '--hasta-epoch', h,
                                   '--periodo', str(EVENTOS_PERIODO_S)],
                                  stdin=subprocess.DEVNULL, stdout=out, stderr=err)

    def sanos(self, permitir_inicio=False):
        import ejecutar_supervision_c10 as sup
        if self.eventos is not None and self.eventos.poll() is not None:
            raise RuntimeError('auditoria_eventos_detenida:' + str(self.eventos.poll()))
        return sup.vigilantes_sanos(self.procesos, self.base, self.reloj(), permitir_inicio=permitir_inicio)

    def eventos_pf(self, desde, hasta, etiqueta, final=False):
        """Dictamen auditoria_eventos_v2 de [desde, hasta]; ausencia de cobertura = indeterminado = fallo."""
        import auditoria_eventos_pf as aep
        d = self.base / EVENTOS_DIR
        if final:
            try:
                rc = self.eventos.wait(timeout=max(.01, self.x['espera_vigilantes_hasta'] + EVENTOS_ESPERA_S - self.reloj()))
            except subprocess.TimeoutExpired:
                rc = None
            if rc != 0:
                raise RuntimeError(f'auditoria_eventos_no_cero:{rc}')
        elif not aep.esperar_consulta(d, hasta, plazo_s=EVENTOS_ESPERA_S, reloj=self.reloj, dormir=self.dormir):
            raise RuntimeError('auditoria_eventos_sin_consulta_posterior:' + etiqueta)
        r = aep.dictamen_dir(d, desde, hasta)
        guardar(self.base / f'eventos-evaluados-{etiqueta}.json', r)
        if r['estado'] == 'con_eventos':
            raise RuntimeError('evento_carp_ntpd_' + etiqueta)
        if r['estado'] != 'sin_eventos':
            raise RuntimeError('auditoria_eventos_indeterminada_' + etiqueta)
        return r

    def esperar(self, epoch):
        while self.reloj() < epoch:
            self.sanos()
            self.dormir(min(.5, max(.05, epoch - self.reloj())))

    def tanda(self, t0):
        t0 = int(t0)
        self.esperar(t0 - 5)
        sondas = {}
        for rol in ('sensor', 'dc1'):
            r = self.remoto(rol); f = self.plan['fuentes'][rol]
            out = (self.base / f'tanda-{t0}-{rol}.json').open('x', encoding='utf-8', newline='\n')
            err = (self.base / f'tanda-{t0}-{rol}.stderr.txt').open('x', encoding='utf-8', newline='\n')
            sondas[rol] = (self.popen(self.ssh(HOSTS[rol], 'python3', r['dir'] + '/sonda_hora.py', '--host', f['vip'],
                                               '--origen', f['ip'], '--t0', str(t0),
                                               '--registro', f"{r['registros']}/tanda-{t0}-{rol}.jsonl"),
                                      stdin=subprocess.DEVNULL, stdout=out, stderr=err), out, err)
        espera, estado = [], dict(previsto_epoch=t0, rc_auditoria=3)
        try:
            while True:
                ahora = self.reloj()
                self.sanos()
                rcs = {rol: p.poll() for rol, (p, _, _) in sondas.items()}
                malos = {rol: rc for rol, rc in rcs.items() if rc not in (None, 0)}
                if malos:
                    estado.update({f'rc_{k}': v for k, v in rcs.items()}, motivo='medicion_fallida')
                    raise RuntimeError(f'medicion_fallida:{t0}:{malos}')
                if ahora >= t0 + FIN_TANDA and any(rc is None for rc in rcs.values()):
                    estado.update({f'rc_{k}': (124 if v is None else v) for k, v in rcs.items()},
                                  motivo='tanda_fuera_de_plazo:ntp_final_ausente')
                    raise RuntimeError(f'tanda_fuera_de_plazo:ntp_final_ausente:{t0}')
                if ahora >= t0 + AUDITORIA_DESDE and all(rc == 0 for rc in rcs.values()):
                    for _, out, _ in sondas.values():
                        out.flush()
                    d = decidir(self.base, t0, ahora)
                    espera.append(dict(t=round(ahora - t0, 6), estado=d['estado'], motivo=d.get('motivo'),
                                       lecturas=d.get('lecturas')))
                    if d['estado'] != 'pendiente':
                        guardar(self.base / f'tanda-{t0}-espera.json',
                                dict(regla='espera_identidad_v1', desde_s=AUDITORIA_DESDE, limite_s=FIN_TANDA,
                                     evaluaciones=len(espera), primera=espera[0], decision=espera[-1]))
                        if d.get('auditoria') is not None:
                            guardar(self.base / f'tanda-{t0}-auditoria.json', d['auditoria'])
                        estado.update(rc_sensor=0, rc_dc1=0)
                        if d['estado'] != 'apta':
                            estado['motivo'] = d['motivo']
                            raise RuntimeError(d['motivo'] + ':' + str(t0))
                        estado.update(rc_auditoria=0, estado_operativo=d['auditoria']['estado'])
                        break
                self.dormir(.1 if ahora >= t0 + AUDITORIA_DESDE - 1 else .3)
        finally:
            for p, out, err in sondas.values():
                if p.poll() is None:
                    p.terminate()
                    try:
                        p.wait(timeout=5)
                    except subprocess.TimeoutExpired:
                        p.kill()
                out.close(); err.close()
            if not (self.base / f'tanda-{t0}-espera.json').exists() and espera:
                guardar(self.base / f'tanda-{t0}-espera.json', dict(regla='espera_identidad_v1', evaluaciones=len(espera),
                                                                    primera=espera[0], decision=espera[-1]))
            guardar(self.base / f'tanda-{t0}-estado.json', estado)
            evento(self.base, 'tanda', **estado)

    def instantaneas(self, etiqueta):
        import ejecutar_supervision_c10 as sup
        import ejecutar_tres_tandas_ntp as tres
        sup.capturar_instantaneas(self.base, etiqueta)
        tres.fuentes_vigentes(self.base, etiqueta)

    def parar_vigilantes(self):
        for p in list(self.procesos.values()) + ([self.eventos] if self.eventos is not None else []):
            if p.poll() is None:
                p.terminate()
        if self.eventos is not None:
            try:
                self.eventos.wait(timeout=5)
            except subprocess.TimeoutExpired:
                self.eventos.kill()
        h = str(self.x['vigilancia_hasta'])
        for rol in ('sensor', 'dc1'):
            try:
                self.run(self.ssh(HOSTS[rol], 'pkill', '-TERM', '-f', '[v]igilar_reloj_c10.py.*--hasta-epoch ' + h),
                         capture_output=True, text=True, timeout=10)
            except Exception:  # noqa: BLE001 - la comprobacion final de parada lo verifica
                pass
        for p in self.procesos.values():
            try:
                p.wait(timeout=5)
            except subprocess.TimeoutExpired:
                p.kill()


def ejecutar(base, supervisor_factory=Supervisor, preflight=precondiciones, reloj=time.time):
    import ejecutar_tres_tandas_ntp as tres
    base = Path(base); plan = cal.validar(leer(base / 'plan.json'))
    if os.environ.get('CF_ADQUIRENTE_RELOJ') != 'nativo':
        raise ValueError('requiere CF_ADQUIRENTE_RELOJ=nativo')
    preflight(plan, base, reloj())   # sin precondiciones no se abre el intento
    with (base / 'intento.lock').open('x') as f:
        f.write(str(os.getpid()))
    s = supervisor_factory(base, plan); x = s.x
    resultado = dict(reintentos=0, continuar_49h=False)
    try:
        for rol in ('sensor', 'dc1'):
            r = s.run(s.ssh(HOSTS[rol], 'mkdir', s.remoto(rol)['registros']), capture_output=True, text=True, timeout=15)
            if r.returncode:
                raise RuntimeError('registros_remotos:' + rol + ':' + r.stderr[-200:])
        s.iniciar_vigilantes()
        guardar(base / 'control.json', dict(tipo=TIPO, regla=REGLA, modo=MODO, plan_sha256=sha(base / 'plan.json'),
                                            desde_epoch=x['desde'], hasta_epoch=x['hasta'], p=plan['p'],
                                            iniciado_epoch=reloj(), pid_supervisor=os.getpid(),
                                            pid_vigilante_sensor=s.procesos['sensor'].pid,
                                            pid_vigilante_dc1=s.procesos['dc1'].pid,
                                            pid_vigilante_vips=s.procesos['vips'].pid,
                                            periodo_s=cal.PERIODO, duracion_tanda_s=FIN_TANDA))
        evento(base, 'inicio', p=plan['p'], desde=x['desde'], hasta=x['hasta'])
        while True:   # arranque vacio -> lectura integra -> comparacion (3 s, como la hora historica)
            obs = s.sanos(permitir_inicio=True)
            if all(r['ok'] and r.get('estado') != 'pendiente' for r in obs.values()):
                break
            if reloj() - leer(base / 'control.json')['iniciado_epoch'] >= 3:
                raise RuntimeError('plazo_inicio_vencido')
            s.dormir(.2)
        import auditoria_eventos_pf as aep
        while not aep.preparado(base / EVENTOS_DIR):   # limite inicial de las 4 cadenas fijado
            s.sanos()
            if reloj() - leer(base / 'control.json')['iniciado_epoch'] >= EVENTOS_ESPERA_S:
                raise RuntimeError('auditoria_eventos_sin_inicio')
            s.dormir(.5)
        eventos_desde = reloj()
        for t in x['previas']:
            s.tanda(t); s.instantaneas(f'tanda-{t}')
        hora_desde = reloj()
        s.eventos_pf(eventos_desde, hora_desde, 'preflight')
        guardar(base / 'preflight-aprobado.json', dict(estado='aprobado', tandas=cal.PREVIAS, regla=REGLA,
                                                       ultima_epoch=x['previas'][-1], epoch=reloj()))
        evento(base, 'preflight_aprobado')
        for t in x['hora']:
            s.tanda(t); s.instantaneas(f'tanda-{t}')
        limite = x['espera_vigilantes_hasta']
        for rol, p in s.procesos.items():
            if p.wait(timeout=max(.01, limite - reloj())) != 0:
                raise RuntimeError('vigilante_no_cero:' + rol)
        from observacion_intervalos import auditar
        import validar_reloj_vips as vip
        for rol in ('sensor', 'dc1'):
            with (base / f'vigilante-{rol}.jsonl').open(encoding='utf-8') as f:
                obs = auditar((json.loads(l) for l in f), *x['observacion'], exigir_cierre=True)
            guardar(base / f'cierre-vigilante-{rol}.json', obs)
            if not obs['ok']:
                raise RuntimeError('cierre_vigilante_no_conforme:' + rol)
        ident = serie_vips(base / 'vigilante-vips.jsonl').resumen(x['p'], x['hora'][-1] + AUDITORIA_DESDE)
        guardar(base / 'serie-identidad.json', ident)
        if ident['estado'] != 'valido':
            raise RuntimeError('identidad_serie_no_valida')
        # Ventana de la hora: desde el fin del preflight (incluido, solapado) hasta el fin de vigilancia.
        s.eventos_pf(hora_desde, x['vigilancia_hasta'], 'hora', final=True)
        guardar(base / 'fin.json', dict(estado='completo', epoch=reloj()))
        evento(base, 'fin', estado='completo')
        resultado['estado'] = 'completo'
        return resultado
    except Exception as exc:  # noqa: BLE001 - toda causa se conserva y detiene sin repeticion
        if not (base / 'fallo.json').exists():
            guardar(base / 'fallo.json', dict(motivo=str(exc).split(':')[0], detalle=str(exc)[:500], epoch=reloj()))
        evento(base, 'fallo', detalle=str(exc)[:500])
        resultado.update(estado='fallo', error=str(exc)[:500])
        return resultado
    finally:
        s.parar_vigilantes()
        for f in s.archivos:
            f.close()
        guardar(base / 'resultado-supervisor.json', resultado)


if __name__ == '__main__':
    ap = argparse.ArgumentParser(); ap.add_argument('directorio', type=Path); a = ap.parse_args()
    r = ejecutar(a.directorio); print(json.dumps(r)); raise SystemExit(0 if r.get('estado') == 'completo' else 3)
