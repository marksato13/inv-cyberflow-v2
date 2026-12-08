"""Reproduccion offline de HORA-INT-20261207 (V2-HORA-INT-20261207T232800Z): hora diagnostica unica.

Desde la raiz de un clon, sin laboratorio ni originales:
  python evidencias/bloque4/hora-integrada-2026-12-07/reproducir.py
Verifica SHA256SUMS y recalcula con el codigo real del repositorio (operacion/), comparando con
resumen.json:
  - calendario: derivados de P, verificacion offline y SHA-256 del plan;
  - las 24 tandas NTP (3 previas + 21 de la hora): hora_integrada.decidir con las lecturas de
    identidad que habia en el instante registrado de cada decision, y la auditoria guardada;
  - cierre de los dos vigilantes (observacion_intervalos.auditar sobre [P, H+156]) y serie de identidad;
  - el fallo del supervisor: marcadores de inicio/fin de system.log y numero de rotaciones;
  - generacion y cierre: dictamen global, pasos, criterios C1-C13, perfiles x tramos, 28 caracteristicas,
    paridad con el motor, C10 formal y C10 auxiliar de las 60 anclas, recursos.
--escribir regenera resumen.json (solo lo usa quien publica).
"""
import datetime as dt
import gzip
import hashlib
import json
import shutil
import sys
import tempfile
from collections import Counter
from pathlib import Path

AQUI = Path(__file__).resolve().parent
REPO = AQUI.parents[2]
sys.path.insert(0, str(REPO / 'operacion'))
L = AQUI / 'lanzamiento'
P = AQUI / 'prueba'
ID = 'V2-HORA-INT-20261207T232800Z'


def j(p):
    p = Path(p)
    if not p.exists() and p.with_name(p.name + '.gz').exists():
        return json.loads(gzip.decompress(p.with_name(p.name + '.gz').read_bytes()).decode())
    return json.loads(p.read_text(encoding='utf-8'))


def jl(p):
    p = Path(p)
    texto = gzip.decompress(p.read_bytes()).decode() if p.suffix == '.gz' else p.read_text(encoding='utf-8')
    return [json.loads(x) for x in texto.splitlines() if x.strip()]


def rt(x):
    return json.loads(json.dumps(x))


def epoch(iso):
    return dt.datetime.fromisoformat(iso.replace('Z', '+00:00')).timestamp()


def sumas():
    malos = []
    for linea in (AQUI / 'SHA256SUMS').read_text(encoding='utf-8').splitlines():
        h, n = linea.split('  ', 1)
        if hashlib.sha256((AQUI / n).read_bytes()).hexdigest() != h:
            malos.append(n)
    return malos


def recalcular():
    import calendario_hora as cal
    import hora_integrada as hi
    import observacion_intervalos as obs
    import validar_reloj_vips as vip
    ctl = j(L / 'control.json'); p = ctl['p']; x = cal.derivados(p)
    vips = jl(L / 'vigilante-vips-proyeccion.jsonl.gz')
    # 1. Calendario.
    calendario = dict(
        p=p, desde=x['desde'], hasta=x['hasta'],
        coincide_control=(x['desde'], x['hasta']) == (ctl['desde_epoch'], ctl['hasta_epoch']),
        plan_sha256_coincide=hashlib.sha256((L / 'plan.json').read_bytes()).hexdigest() == ctl['plan_sha256'],
        verificacion_offline_identica=rt(cal.verificar_offline(p)) == j(L / 'calendario-verificacion.json'),
        tandas_previas=len(x['previas']), tandas_hora=len(x['hora']), anclas_previstas=len(x['anclas']))
    # 2. Tandas.
    tandas = []
    with tempfile.TemporaryDirectory() as td:
        b = Path(td)
        for t in x['previas'] + x['hora']:
            esp = j(L / f'tanda-{t}-espera.json')['decision']
            for r in ('sensor', 'dc1'):
                shutil.copyfile(L / f'tanda-{t}-{r}.json', b / f'tanda-{t}-{r}.json')
            (b / 'vigilante-vips.jsonl').write_text(''.join(json.dumps(y) + '\n' for y in vips[:esp['lecturas']]), encoding='utf-8')
            d = hi.decidir(b, t, t + esp['t'])
            est = j(L / f'tanda-{t}-estado.json')
            tandas.append(dict(t0=t, previa=t in x['previas'], decision_t=round(esp['t'], 3), lecturas=esp['lecturas'],
                               estado=d['estado'], coincide_registro=d['estado'] == esp['estado'],
                               auditoria_identica=rt(d.get('auditoria')) == j(L / f'tanda-{t}-auditoria.json'),
                               rc=[est.get('rc_sensor'), est.get('rc_dc1'), est.get('rc_auditoria')]))
    # 3. Vigilantes y serie de identidad.
    vig = {}
    for r in ('sensor', 'dc1'):
        o = obs.auditar(iter(jl(L / f'vigilante-{r}.jsonl.gz')), *x['observacion'], exigir_cierre=True)
        vig[r] = dict(estado=o['estado'], lecturas=o['lecturas'], identico_publicado=rt(o) == j(L / f'cierre-vigilante-{r}.json'))
    ident = vip.validar(vips, p, x['hora'][-1] + cal.AUDITORIA_DESDE)
    # 4. Fallo del supervisor: rotaciones de system.log.
    ini, fin = j(L / 'eventos-hora-inicio-marcadores.json'), j(L / 'eventos-hora-fin-marcadores.json')
    inc = j(AQUI / 'incidencia-rotacion-pfsense.json')
    fin_local = dt.datetime.fromtimestamp(x['hasta'] + cal.OBSERVACION_TRAS_H, dt.timezone(dt.timedelta(hours=-5))).strftime('%H:%M:%S')
    rot = {}
    for e in inc['equipos']:
        n = e['host'].split('.')[0][-1]
        orden = [f['inode'] for f in e['ficheros']][::-1]  # actual, .0, .1, ...
        despues_fin = sum(1 for f in e['ficheros'] if f['primera'][-8:] > fin_local)
        pos = orden.index(ini[n]['system']['inode'])
        rot[n] = dict(inode_inicio=ini[n]['system']['inode'], inode_fin=fin[n]['system']['inode'],
                      rotaciones_en_la_hora=pos - despues_fin, admitidas_por_la_regla=1,
                      ntpd_sin_rotar=ini[n]['ntpd']['inode'] == fin[n]['ntpd']['inode'],
                      lineas_ventana=e['lineas_ventana'], sendto_host_down=e['sendto_host_down'],
                      coincidencias_carp_ntpd_clock_step=e['coincidencias_carp_ntpd_clock_step'])
    # 5. Generacion y cierre.
    g = j(P / 'resultado-global.json')
    pasos = {y['paso']: y['rc'] for y in jl(P / 'registros' / 'pasos-analisis.jsonl')}
    crit = j(P / 'criterios.json'); crit = crit.get('criterios', crit)
    cr = j(P / 'criterios-revisados.json')['criterios']
    conc = jl(P / 'conciliacion' / 'conciliacion.jsonl.gz')
    prog = j(P / 'generador' / ID / 'programa.json')
    tramos = prog['analisis_c10']
    def tramo(t):
        s = epoch(t) - x['desde']
        for tr in tramos:
            if tr['inicio_s'] <= s < tr['fin_s']:
                return tr['id']
        return 'fuera'
    pt = Counter((c['perfil'], tramo(c['inicio_utc'])) for c in conc)
    ver = j(P / 'extraccion' / 'verificacion.json'); tz = j(P / 'extraccion' / 'trazabilidad.json')
    c10 = cr['C10']; anc = j(P / 'anclas-c10' / 'resultado.json')
    med = lambda c: {y['que']: y['valor'] for y in c['comprobaciones'] if 'mediano' in y['que']}
    salida = (P / 'registros' / 'analisis-salida.txt').read_text(encoding='utf-8', errors='replace')
    import re
    rss = [int(v) for v in re.findall(r'Maximum resident set size \(kbytes\): (\d+)', salida)]
    gen = dict(
        global_=g['global'], dictamen=g['dictamen'], tipo=g['tipo_ejecucion'], vigia=g['vigia'],
        generador=g['generador'], archivador=g['archivador'], analisis=g['analisis'],
        pasos_rc=pasos, todos_pasos_cero=all(str(v) == '0' for v in pasos.values()),
        criterios_c1_c8={k: v.get('ok') if isinstance(v, dict) else v for k, v in crit.items() if k in ('C1', 'C2', 'C3', 'C4', 'C5', 'C6', 'C8', 'C11b')},
        criterios_revisados={k: v['ok'] for k, v in cr.items()},
        programa=dict(perfiles=sorted(prog['perfiles']), tramos=[t['id'] for t in tramos], duracion_s=prog['duracion_s'],
                      semillas_por_perfil={k: sorted(v) for k, v in prog['bloques'][0]['semillas'].items()}),
        transacciones=len(conc), clases=dict(Counter(c['clase'] for c in conc)),
        por_perfil=dict(sorted(Counter(c['perfil'] for c in conc).items())),
        perfil_tramo={f'{a}/{b}': n for (a, b), n in sorted(pt.items())},
        celdas_perfil_tramo_vacias=[f'{a}/{b}' for a in sorted(prog['perfiles']) for b in [t['id'] for t in tramos] if not pt.get((a, b))],
        caracteristicas=dict(columnas=len(ver['columnas']), esquema_ok=ver['esquema_ok'], sin_futuro_ok=ver['sin_futuro_ok'],
                             paridad_motor_ok=ver['paridad_motor_ok'], filas_verificadas=ver['filas_verificadas'],
                             diferencias=len(ver['diferencias']), constantes=[c['columna'] for c in ver['constantes']],
                             ventanas=tz['ventanas'], uno_a_uno=tz['uno_a_uno'], n_entradas=tz['n_entradas']),
        c10_formal=dict(ok=c10['ok'], falta_evidencia=c10['falta_evidencia'], medianas=med(c10)),
        c10_anclas=dict(ok=anc['ok'], previstas=anc['previstas'], comprobadas=anc['comprobadas'], errores=anc['errores'],
                        dc1_pcap_integro=anc['dc1_pcap_integro'], ambiguos=anc['ambiguos'], medianas=med(anc['c10']),
                        nota=anc['nota']),
        recursos=dict(rss_max_kb=max(rss), c12={y['que']: y['valor'] for y in cr['C12']['comprobaciones']}))
    fallo = j(L / 'fallo.json'); ri = j(L / 'resultado-integrado.json')
    return dict(
        ejecucion=ID, calendario=calendario,
        tandas=dict(total=len(tandas), aptas=sum(t['estado'] == 'apta' for t in tandas),
                    todas_coinciden=all(t['coincide_registro'] and t['auditoria_identica'] for t in tandas),
                    decision_t_min=min(t['decision_t'] for t in tandas), decision_t_max=max(t['decision_t'] for t in tandas),
                    detalle=tandas),
        vigilantes=vig, serie_identidad=dict(estado=ident['estado'], lecturas=ident['lecturas'],
                                             identica_publicada=rt(ident) == j(L / 'serie-identidad.json')),
        supervisor=dict(fallo=fallo['motivo'], estado_integrado=ri['estado'], error=ri['error'], reintentos=ri['reintentos'],
                        continuar_49h=ri['continuar_49h'], cierre_rc=ri['cierre_rc'], parada_rc=ri['parada_rc'],
                        rotaciones_system_log=rot),
        generacion_y_cierre=gen,
        dictamen=dict(
            hora='no_aprobada', motivo='auditoria_de_eventos_pfsense_no_completada (logs_a_system_giro_no_trazable)',
            atribucion_fisica='indeterminada', repeticion_automatica=False, iniciar_49h=False))


if __name__ == '__main__':
    out = recalcular()
    if '--escribir' in sys.argv:
        (AQUI / 'resumen.json').write_text(json.dumps(out, indent=1, ensure_ascii=False) + '\n', encoding='utf-8')
        print('resumen.json escrito')
        sys.exit(0)
    malos = sumas()
    igual = rt(out) == j(AQUI / 'resumen.json')
    print(json.dumps(dict(sha256sums_ok=not malos, malos=malos[:5], resumen_identico=igual,
                          tandas_aptas=out['tandas']['aptas'], dictamen=out['dictamen']), ensure_ascii=False))
    sys.exit(0 if igual and not malos else 1)
