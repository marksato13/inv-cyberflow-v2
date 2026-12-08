"""Regresiones de la hora integrada (calendario, sonda, decision de tanda, puerta, anclas).

Sin red ni procesos reales: relojes, sockets y procesos dobles. Cadencia VIP real (~2,16 s).
"""
import json
import socket
import struct
import sys
import tempfile
import unittest
from contextlib import ExitStack
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'operacion'))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import calendario_hora as cal  # noqa: E402
import calendario_acotado as cala  # noqa: E402
import hora_integrada as hi  # noqa: E402
import sondar_ntp_kernel as kernel  # noqa: E402
from diagnostico_ntp import APTO, auditar  # noqa: E402
from test_diagnostico_integrado import consulta  # noqa: E402
from test_ntp_dos_vip import corte  # noqa: E402

P = 1_800_000_000 - 1_800_000_000 % 60
PERIODO_VIP = (162.157 - .468) / 75


def tmp(test):
    d = tempfile.TemporaryDirectory(); test.addCleanup(d.cleanup); return Path(d.name)


def tanda(b, t0, defecto=None):
    for rol, ip in (('sensor', '10.10.60.1'), ('dc1', '10.10.10.1')):
        rs = [consulta(t0 + o, i, ip, defecto if (rol == 'dc1' and i == 7) else None) for i, o in enumerate(cal.NTP)]
        (b / f'tanda-{t0}-{rol}.json').write_text(json.dumps(dict(referencia=ip, muestras=rs)))


def vips(desde, hasta, cambio=None):
    out, k = [], 0
    while desde + k * PERIODO_VIP <= hasta:
        t = desde + k * PERIODO_VIP; x = corte(t)
        if cambio and t >= cambio[0]:
            cambio[1](x)
        out.append(x); k += 1
    return out


def escribir(b, filas, cola=''):
    (b / 'vigilante-vips.jsonl').write_text(''.join(json.dumps(x) + '\n' for x in filas) + cola, encoding='utf-8')


def master_a_b(x):
    for n, e in (('a', 'BACKUP'), ('b', 'MASTER')):
        for v in x[n]['estado']['interfaces'].values():
            v['carp'] = e


class Calendario(unittest.TestCase):
    def test_verificacion_offline_y_tasa(self):
        for p in (P, P + 60, P + 3600 * 7):
            v = cal.verificar_offline(p)
            self.assertTrue(v['ok'], v['comprobaciones'])
            self.assertEqual(v['comprobaciones']['tandas_hora'], 21)
            self.assertEqual(v['comprobaciones']['consultas_por_equipo'], 24 * 8)
            self.assertEqual(v['comprobaciones']['tasa']['separacion_min_s'], 16)

    def test_cadencia_historica_incompatible(self):
        historico = [t + o for t in range(P, P + 600, 60) for o in range(0, 29, 4)]
        self.assertFalse(cal.comprobar_tasa(historico)['ok'])

    def test_plan_registrado_no_admite_cambios(self):
        base = cal.plan_base(P); cal.validar(dict(base))
        for k, v in (('periodo_s', 60), ('ntp_s', list(range(0, 29, 4))), ('fin_tanda_s', 168), ('dns_s', [30]),
                     ('desde_epoch', base['desde_epoch'] + 60), ('reintentos', 1), ('continuar_49h', True),
                     ('fuentes', {}), ('p', P + 1)):
            with self.subTest(k), self.assertRaises(ValueError):
                cal.validar(dict(base, **{k: v}))

    def test_cobertura_dns_peor_caso_y_anclas_insuficientes(self):
        x = cal.derivados(P)
        self.assertTrue(cal.comprobar_cobertura_dns(x['anclas'], x['p'], x['captura_hasta_prevista'])['ok'])
        self.assertFalse(cal.comprobar_cobertura_dns(x['anclas'][:30], x['p'], x['captura_hasta_prevista'])['ok'])
        self.assertFalse(cal.comprobar_cobertura_dns(x['anclas'][30:], x['p'], x['captura_hasta_prevista'])['ok'])

    def test_plazos_tanda(self):
        self.assertGreater(cal.AUDITORIA_DESDE, cal.NTP[-1])
        self.assertLess(cal.FIN_TANDA, cal.PERIODO)
        x = cal.derivados(P)
        self.assertGreaterEqual(x['vigilancia_hasta'], x['hora'][-1] + cal.FIN_TANDA + 30)
        self.assertGreater(x['espera_vigilantes_hasta'], x['vigilancia_hasta'])


class SondaHora(unittest.TestCase):
    def socket_doble(self):
        from test_sonda_cola_tx import Socket

        class S(Socket):
            def bind(self, a): self.bound = (a[0], 34567)
            def getsockname(self): return self.bound
        return S

    def test_ocho_slots_absolutos_con_origen(self):
        import sonda_hora as sh
        from test_sonda_cola_tx import IP
        so = self.socket_doble()(); t = [float(P)]
        reloj = cala.Reloj(lambda: t[0], lambda: t[0], lambda dt: t.__setitem__(0, t[0] + dt))
        original = kernel.una

        def acquire(s, ip, i, regla):
            s.ns = ns = int(t[0] * 1e9); vals = iter([[ns, ns, ns + 100], [ns + 400000, ns + 400000, ns + 400100]])
            r = original(s, ip, i, lambda: next(vals), regla); t[0] += .4; return r
        with ExitStack() as st:
            for p in (patch.object(kernel, 'una', side_effect=acquire), patch.object(kernel, 'kernel_sello', side_effect=lambda x: x),
                      patch.object(kernel.socket, 'MSG_ERRQUEUE', 8192, create=True), patch.object(kernel.socket, 'MSG_DONTWAIT', 64, create=True)):
                st.enter_context(p)
            r = sh.medir(IP, '10.10.60.46', P, tmp(self) / 'r.jsonl', reloj, lambda *a: so)
        self.assertEqual(r['validas'], 8)
        self.assertEqual([x['despacho_epoch'] for x in r['muestras']], [P + o for o in cal.NTP])
        self.assertTrue(all(x['origen_socket'][0] == '10.10.60.46' for x in r['muestras']))

    def test_rate_corta_la_tanda_sin_reintento(self):
        import sonda_hora as sh
        from test_sonda_cola_tx import IP
        t = [float(P)]; reloj = cala.Reloj(lambda: t[0], lambda: t[0], lambda dt: t.__setitem__(0, t[0] + dt))
        llamadas = []

        def rate(*a, **k):
            llamadas.append(1); raise kernel.Rechazo('RATE', {'respuesta_hex': '00'})
        with patch.object(kernel, 'una', side_effect=rate):
            r = sh.medir(IP, '10.10.60.46', P, tmp(self) / 'r.jsonl', reloj, lambda *a: self.socket_doble()())
        self.assertEqual(len(llamadas), 1); self.assertEqual(len(r['muestras']), 8); self.assertEqual(r['validas'], 0)
        self.assertTrue(all(x.get('adquirida') is False for x in r['muestras'][1:]))


class Decision(unittest.TestCase):
    T = P + 1080

    def setUp(self):
        self.b = tmp(self)

    def d(self, ahora):
        return hi.decidir(self.b, self.T, ahora)

    def test_pendiente_y_lectura_posterior_valida(self):
        tanda(self.b, self.T); escribir(self.b, [x for x in vips(self.T - 300, self.T + 116.05)])
        ultima = max(x['wall_ns'] for x in vips(self.T - 300, self.T + 116.05)) / 1e9
        if ultima < self.T + 116:
            self.assertEqual(self.d(self.T + 116.1)['estado'], 'pendiente')
        escribir(self.b, vips(self.T - 300, self.T + 119))
        r = self.d(self.T + 119); self.assertEqual(r['estado'], 'apta')
        a = r['auditoria']
        rec = auditar(hi.leer(self.b / f'tanda-{self.T}-sensor.json'), hi.leer(self.b / f'tanda-{self.T}-dc1.json'),
                      a['comparacion']['identidad_vips'], 'vip_mismo_reloj')
        self.assertEqual(json.loads(json.dumps(rec)), json.loads(json.dumps(a)))

    def test_vencido_sin_extremo_final_es_fallo(self):
        tanda(self.b, self.T); escribir(self.b, [x for x in vips(self.T - 300, self.T + 130) if x['wall_ns'] / 1e9 < self.T + 116])
        self.assertEqual(self.d(self.T + 123.9)['estado'], 'pendiente')
        r = self.d(self.T + 124)
        self.assertEqual((r['estado'], r['motivo']), ('fallo', 'tanda_fuera_de_plazo:identidad_sin_extremo_final'))
        escribir(self.b, vips(self.T - 300, self.T + 130))
        self.assertEqual(self.d(self.T + 125)['motivo'], 'tanda_fuera_de_plazo:decision_tras_fin_tanda')

    def test_cambio_de_master_falla_sin_esperar(self):
        tanda(self.b, self.T); escribir(self.b, vips(self.T - 300, self.T + 116.05, cambio=(self.T + 60, master_a_b)))
        r = self.d(self.T + 116.1); self.assertEqual((r['estado'], r['motivo']), ('fallo', 'tanda_no_conforme'))

    def test_rate_falla_aunque_falte_identidad(self):
        tanda(self.b, self.T, 'rate'); escribir(self.b, [x for x in vips(self.T - 300, self.T + 116) if x['wall_ns'] / 1e9 < self.T + 115])
        r = self.d(self.T + 116.1); self.assertEqual(r['estado'], 'fallo')
        self.assertIn('dc1:consulta_invalida', r['auditoria']['insuficiencias'])

    def test_linea_parcial_se_espera_y_corrupta_falla(self):
        tanda(self.b, self.T); xs = vips(self.T - 300, self.T + 119)
        corte_idx = next(i for i, x in enumerate(xs) if x['wall_ns'] / 1e9 >= self.T + 116)
        escribir(self.b, xs[:corte_idx], json.dumps(xs[corte_idx])[:300])
        self.assertEqual(self.d(self.T + 117)['estado'], 'pendiente')
        escribir(self.b, xs[:corte_idx], '{"wall_ns": \n')
        self.assertTrue(self.d(self.T + 117)['motivo'].startswith('identidad_ilegible'))

    def test_ntp_ausente(self):
        escribir(self.b, vips(self.T - 300, self.T + 119))
        self.assertEqual(self.d(self.T + 117)['estado'], 'pendiente')
        self.assertEqual(self.d(self.T + 124)['motivo'], 'tanda_fuera_de_plazo:ntp_final_ausente')


class Puerta(unittest.TestCase):
    def preparar(self, n_tandas):
        b = tmp(self); plan = dict(cal.plan_base(P), remoto={}); (b / 'plan.json').write_text(json.dumps(plan))
        hi.guardar(b / 'control.json', dict(tipo=cal.TIPO, regla=cal.REGLA, plan_sha256=hi.sha(b / 'plan.json'), pid_supervisor=1,
                                            pid_vigilante_sensor=2, pid_vigilante_dc1=3, pid_vigilante_vips=4))
        hi.guardar(b / 'preflight-aprobado.json', dict(estado='aprobado', tandas=3, regla=cal.REGLA))
        x = cal.derivados(P); ts = (x['previas'] + x['hora'])[:n_tandas]
        escribir(b, vips(P - 60, ts[-1] + 119))
        for t in ts:
            tanda(b, t); r = hi.decidir(b, t, t + 119); self.assertEqual(r['estado'], 'apta')
            hi.guardar(b / f'tanda-{t}-auditoria.json', r['auditoria'])
            hi.guardar(b / f'tanda-{t}-estado.json', dict(rc_sensor=0, rc_dc1=0, rc_auditoria=0))
        return b, ts, x

    def comprobar(self, b, ahora, **k):
        with patch('observacion_intervalos.comprobar_archivo', return_value={'ok': True}):
            return hi.comprobar(b, ahora, vivo=lambda pid: True, **k)

    def test_tandas_reproducibles_y_alteradas(self):
        b, ts, x = self.preparar(4)
        r = self.comprobar(b, ts[-1] + 119.5)
        self.assertTrue(r['ok'], r); self.assertEqual(r['ultima_tanda_comprobada'], ts[-2])
        r = self.comprobar(b, ts[-1] + 119.5, solo_preflight=True)
        self.assertTrue(r['ok'], r); self.assertEqual(r['estado'], 'vigilando')  # pasado D: puerta completa
        a = hi.leer(b / f'tanda-{ts[0]}-auditoria.json'); a['pares_observados'] = []
        (b / f'tanda-{ts[0]}-auditoria.json').write_text(json.dumps(a))
        self.assertEqual(self.comprobar(b, ts[-1] + 119.5)['motivo'], 'tanda_no_reproducible')

    def test_tanda_ausente_y_fallo(self):
        b, ts, x = self.preparar(3)
        escribir(b, vips(P - 60, x['hora'][0] + cal.FIN_TANDA + 9))
        self.assertEqual(self.comprobar(b, x['hora'][0] + cal.FIN_TANDA + 9)['motivo'], 'tanda_ausente')
        hi.guardar(b / 'fallo.json', dict(motivo='tanda_no_conforme', detalle='x'))
        self.assertEqual(self.comprobar(b, ts[-1] + 1)['motivo'], 'tanda_no_conforme')

    def test_despachado_por_control_temporal(self):
        import control_temporal_c10 as ct
        b, ts, x = self.preparar(3)
        with patch('observacion_intervalos.comprobar_archivo', return_value={'ok': True}):
            r = ct.comprobar(b, ahora=ts[-1] + 119.5, vivo=lambda pid: True, solo_preflight=True)
        self.assertEqual(r['estado'], 'preflight_aprobado')

    def test_vigilante_vips_sin_progreso(self):
        b, ts, x = self.preparar(3)
        self.assertEqual(self.comprobar(b, ts[-1] + 125)['motivo'], 'vigilante_sin_progreso')


class Anclas(unittest.TestCase):
    def socket(self, fallar=()):
        import anclas_dns_hora as an
        enviados = []

        class S:
            def __enter__(self): return self
            def __exit__(self, *a): pass
            def bind(self, a): self.addr = a
            def settimeout(self, t): pass
            def getsockname(self): return self.addr[0], 40000

            def sendto(self, p, addr):
                self.p = p; enviados.append(p); return len(p)

            def recvfrom(self, n):
                tid = struct.unpack('!H', self.p[:2])[0]
                if tid - 45000 in fallar:
                    raise socket.timeout('timed out')
                q = struct.pack('!HHHHHH', tid, 0x8180, 1, 1, 0, 0) + self.p[12:]
                q += b'\xc0\x0c' + struct.pack('!HHIH', 1, 1, 60, 4) + bytes([10, 10, 30, 10])
                return q, an.SERVIDOR
        return S, enviados

    def test_sesenta_anclas_y_error_aislado(self):
        import anclas_dns_hora as an
        S, enviados = self.socket(fallar=(5,)); t = [float(P)]
        r = an.ejecutar(P + 1080, 'V2-HORA-INT-X', tmp(self) / 'a.jsonl', wall=lambda: t[0],
                        dormir=lambda d: t.__setitem__(0, t[0] + d), fabrica=lambda *a: S())
        self.assertEqual(r['filas'], 60); self.assertEqual(len(enviados), 60)
        self.assertEqual(r['errores'], ['V2-HORA-INT-X-ANCLA-005']); self.assertFalse(r['ok'])

    def test_slot_perdido_no_se_recupera(self):
        import anclas_dns_hora as an
        S, enviados = self.socket(); t = [float(P + 1080 + 32)]
        r = an.ejecutar(P + 1080, 'X', tmp(self) / 'a.jsonl', wall=lambda: t[0], dormir=lambda d: t.__setitem__(0, t[0] + d),
                        fabrica=lambda *a: S())
        self.assertEqual(r['errores'], ['X-ANCLA-000']); self.assertEqual(len(enviados), 59)


class TandaSupervisor(unittest.TestCase):
    """Tanda completa con procesos y reloj dobles: decision dentro de [+116, +124]."""

    class Proc:
        def __init__(self, t, fin, rc, salida, contenido):
            self.t, self.fin, self.rc, self.salida, self.contenido = t, fin, rc, salida, contenido; self.pid = 1

        def poll(self):
            if self.t[0] >= self.fin:
                if self.salida is not None:
                    self.salida.write(self.contenido); self.salida.flush(); self.salida = None
                return self.rc
            return None

        def terminate(self): self.rc = -15
        def wait(self, timeout=None): return self.rc
        def kill(self): pass

    def correr(self, rc_dc1=0, identidad_hasta=None):
        b = tmp(self); t0 = P + 1080; t = [float(t0 - 10)]
        plan = dict(cal.plan_base(P), remoto={r: dict(dir='/x', registros='/y') for r in ('sensor', 'dc1')})
        sondas = {}
        tanda(b, t0)
        for rol in ('sensor', 'dc1'):
            sondas[rol] = (b / f'tanda-{t0}-{rol}.json').read_text(); (b / f'tanda-{t0}-{rol}.json').unlink()
        filas = vips(t0 - 300, identidad_hasta or t0 + 140)

        def popen(cmd, stdout=None, **k):
            rol = 'sensor' if 'sensor1' in cmd else 'dc1'
            return self.Proc(t, t0 + 113, rc_dc1 if rol == 'dc1' else 0, stdout, sondas[rol])

        def dormir(d):
            t[0] += d; escribir(b, [x for x in filas if x['wall_ns'] / 1e9 <= t[0]])
        s = hi.Supervisor(b, plan, popen=popen, reloj=lambda: t[0], dormir=dormir)
        escribir(b, [x for x in filas if x['wall_ns'] / 1e9 <= t[0]])
        with patch.object(hi.Supervisor, 'sanos', return_value={}):
            try:
                s.tanda(t0); error = None
            except RuntimeError as e:
                error = str(e)
        return b, t0, error

    def test_tanda_apta_decidida_en_plazo(self):
        b, t0, error = self.correr()
        self.assertIsNone(error)
        e = hi.leer(b / f'tanda-{t0}-espera.json')
        self.assertTrue(cal.AUDITORIA_DESDE <= e['decision']['t'] < cal.FIN_TANDA, e)
        self.assertEqual(hi.leer(b / f'tanda-{t0}-estado.json')['rc_auditoria'], 0)
        self.assertEqual(hi.leer(b / f'tanda-{t0}-auditoria.json')['estado'], APTO)

    def test_sonda_no_cero_detiene_inmediatamente(self):
        b, t0, error = self.correr(rc_dc1=3)
        self.assertTrue(error.startswith('medicion_fallida'), error)
        self.assertNotEqual(hi.leer(b / f'tanda-{t0}-estado.json').get('rc_auditoria'), 0)

    def test_identidad_que_se_detiene_vence_el_plazo(self):
        b, t0, error = self.correr(identidad_hasta=P + 1080 + 110)
        self.assertTrue(error.startswith('tanda_fuera_de_plazo'), error)


class EventosPf(unittest.TestCase):
    """auditoria_eventos_v2 en el supervisor: solo 'sin_eventos' con cobertura deja seguir."""

    def sup(self):
        b = tmp(self)
        (b / hi.EVENTOS_DIR).mkdir()
        plan = dict(cal.plan_base(P), remoto={r: dict(dir='/x', registros='/y') for r in ('sensor', 'dc1')})
        return b, hi.Supervisor(b, plan, reloj=lambda: P, dormir=lambda d: None)

    def caso(self, estado, consulta=True):
        import auditoria_eventos_pf as aep
        b, s = self.sup()
        with patch.object(aep, 'esperar_consulta', return_value=consulta), \
                patch.object(aep, 'dictamen_dir', return_value=dict(estado=estado, registros={})):
            try:
                s.eventos_pf(P, P + 600, 'preflight'); return b, None
            except RuntimeError as e:
                return b, str(e)

    def test_sin_eventos_sigue(self):
        b, err = self.caso('sin_eventos')
        self.assertIsNone(err)
        self.assertTrue((b / 'eventos-evaluados-preflight.json').exists())

    def test_indeterminado_detiene(self):
        self.assertEqual(self.caso('indeterminado')[1], 'auditoria_eventos_indeterminada_preflight')

    def test_con_eventos_detiene(self):
        self.assertEqual(self.caso('con_eventos')[1], 'evento_carp_ntpd_preflight')

    def test_sin_consulta_posterior_detiene(self):
        self.assertTrue(self.caso('sin_eventos', consulta=False)[1].startswith('auditoria_eventos_sin_consulta_posterior'))

    def test_vigilante_muerto_detiene(self):
        b, s = self.sup()

        class Muerto:
            def poll(self): return 1
        s.eventos = Muerto()
        with self.assertRaises(RuntimeError) as c:
            s.sanos()
        self.assertTrue(str(c.exception).startswith('auditoria_eventos_detenida'))


if __name__ == '__main__':
    unittest.main()
