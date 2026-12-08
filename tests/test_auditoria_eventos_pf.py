"""Pruebas offline de auditoria_eventos_pf (rotaciones multiples, 49 h, fallos y limites)."""
import gzip
import json
import random
import sys
import tempfile
import tracemalloc
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'operacion'))
import auditoria_eventos_pf as A  # noqa: E402
import simulador_newsyslog as S  # noqa: E402

T0 = 1796685600            # 2026-12-07T23:20:00Z (P de HORA-INT-20261207)
DZ = S.DESFASE
EVENTOS = ('pfsense-a kernel: carp: 120@vmx3.10: MASTER -> BACKUP (more frequent advertisement received)',
           'pfsense-a ntpd[79147]: ntpd exiting on signal 15 (Terminated)',
           'pfsense-a ntpd[1]: 0.0.0.0 061c 0c clock_step +0.512042 s',
           'pfsense-a kernel: vmx3.60: link state changed to DOWN (CARP backup)')


def montar(td, fs, t, nombre='a'):
    r = A.Registro(fs.base, A.Almacen(Path(td) / nombre / 'system.log'))
    r.iniciar(fs.listado(), fs.leer, t, DZ)
    return r


def correr(fs, r, desde, hasta, cada_min=1, eventos=(), memoria=None, rnd=None):
    cont = {'n': 0}

    def poll(m):
        cont['n'] += 1
        if cont['n'] % cada_min:
            return
        if memoria is not None:
            tracemalloc.start()
        r.avanzar(fs.listado(), fs.leer, m + 30 if cada_min == 1 else m, DZ)
        if memoria is not None:
            memoria.append(tracemalloc.get_traced_memory()[1])
            tracemalloc.stop()
    S.trafico(fs, desde, hasta, eventos=eventos, al_minuto=poll, rnd=rnd)
    r.avanzar(fs.listado(), fs.leer, hasta + 30, DZ)     # consulta posterior a hasta


class Cuarenta_Y_Nueve_Horas(unittest.TestCase):
    def test_49h_sin_compresion_eventos_entre_rotaciones(self):
        horas = 49
        rnd = random.Random(49)
        fs = S.Fs()
        with tempfile.TemporaryDirectory() as td:
            S.trafico(fs, T0 - 600, T0 - 120, rnd=rnd)           # historia previa
            r = montar(td, fs, T0 - 120)
            ev = []
            for k in range(60):                                    # 60 eventos repartidos, varios en el minuto exacto
                t = T0 + rnd.uniform(0, horas * 3600)
                if k % 3 == 0:
                    t = int(t // 60) * 60                           # mismo segundo que newsyslog
                elif k % 3 == 1:
                    t = int(t // 60) * 60 - 1
                ev.append((t, EVENTOS[k % len(EVENTOS)]))
            mem = []
            correr(fs, r, T0 - 120, T0 + horas * 3600, eventos=ev, memoria=mem, rnd=rnd)
            d = A.dictamen(r.e, T0, T0 + horas * 3600)
            self.assertEqual(d['estado'], 'con_eventos', d['motivos'])
            self.assertEqual(sorted(x['texto'][-40:] for x in d['eventos']), sorted(x[1][-40:] for x in ev))
            self.assertEqual(sorted(x['ts'] for x in d['eventos']), sorted(float(int(x[0])) for x in ev))
            self.assertTrue(r.e['continuidad'])
            self.assertGreater(fs.rotaciones, 150)
            self.assertEqual(r.e['rotaciones'], fs.rotaciones)
            alm = A.verificar_almacen(Path(td) / 'a' / 'system.log')
            self.assertEqual(alm['problemas'], [])
            self.assertEqual(alm['eventos_en_tramos'], 60)
            estado_b = (Path(td) / 'a' / 'system.log' / 'estado.json').stat().st_size
            # Memoria por consulta y estado acotados; almacen comprimido medido.
            self.assertLess(max(mem), 8 * 2 ** 20)
            self.assertLess(estado_b, 64 * 1024)
            Cuarenta_Y_Nueve_Horas.medidas = dict(
                horas=horas, rotaciones=fs.rotaciones, lineas=r.e['lineas'], bytes_leidos=r.e['bytes'],
                almacen_bytes=alm['bytes_almacen'], indice_bytes=(Path(td) / 'a' / 'system.log' / 'tramos.jsonl').stat().st_size,
                estado_bytes=estado_b, memoria_pico_consulta_bytes=max(mem), consultas=r.e['polls'],
                eventos_inyectados=len(ev), eventos_detectados=len(d['eventos']))
            print(json.dumps(Cuarenta_Y_Nueve_Horas.medidas))

    def test_compresion_gz_y_bz2(self):
        for suf in ('.gz', '.bz2'):
            with self.subTest(suf=suf), tempfile.TemporaryDirectory() as td:
                fs = S.Fs(compresion=suf)
                S.trafico(fs, T0 - 300, T0 - 60)
                r = montar(td, fs, T0 - 60)
                ev = [(T0 + 3600 * k + 1800, EVENTOS[k % 4]) for k in range(6)]
                correr(fs, r, T0 - 60, T0 + 6 * 3600, cada_min=5, eventos=ev)
                d = A.dictamen(r.e, T0, T0 + 6 * 3600)
                self.assertEqual(d['estado'], 'con_eventos', d['motivos'])
                self.assertEqual(len(d['eventos']), 6)
                self.assertEqual(A.verificar_almacen(Path(td) / 'a' / 'system.log')['problemas'], [])


class Rotaciones(unittest.TestCase):
    def _ritmo(self, rotaciones_entre_consultas):
        fs = S.Fs(limite=20 * 1024)          # rotacion rapida: unos 2,7 min con el ritmo observado
        with tempfile.TemporaryDirectory() as td:
            S.trafico(fs, T0 - 120, T0 - 60)
            r = montar(td, fs, T0 - 60)
            ev = [(T0 + 30, EVENTOS[0])]
            # Sin consultas hasta que hayan ocurrido N rotaciones.
            antes = fs.rotaciones
            t = T0 - 60
            while fs.rotaciones - antes < rotaciones_entre_consultas:
                S.trafico(fs, t, t + 60, eventos=[e for e in ev if t < e[0] <= t + 60])
                t += 60
            r.avanzar(fs.listado(), fs.leer, t + 1, DZ)
            return A.dictamen(r.e, T0, t - 5), r.e

    def test_seis_rotaciones_entre_consultas_se_siguen(self):
        d, e = self._ritmo(6)
        self.assertEqual(d['estado'], 'con_eventos', d['motivos'])
        self.assertEqual(e['rotaciones'], 6)

    def test_siete_rotaciones_limite_de_retencion(self):
        d, e = self._ritmo(7)       # el seguido queda en .6, aun disponible
        self.assertEqual(d['estado'], 'con_eventos', d['motivos'])

    def test_ocho_rotaciones_es_perdida_e_indeterminado(self):
        d, e = self._ritmo(8)
        self.assertEqual(d['estado'], 'indeterminado')
        self.assertIn('perdida', d['motivos'])
        self.assertIsNone(d['eventos'])          # la ausencia no se convierte en cero


class Fallos(unittest.TestCase):
    def _base(self, td):
        fs = S.Fs()
        S.trafico(fs, T0 - 600, T0 - 60)
        r = montar(td, fs, T0 - 60)
        S.trafico(fs, T0 - 60, T0 + 600)
        r.avanzar(fs.listado(), fs.leer, T0 + 601, DZ)
        return fs, r

    def test_truncamiento(self):
        with tempfile.TemporaryDirectory() as td:
            fs, r = self._base(td)
            del fs.f[fs.base][1][1000:]
            r.avanzar(fs.listado(), fs.leer, T0 + 700, DZ)
            d = A.dictamen(r.e, T0, T0 + 650)
            self.assertEqual((d['estado'], d['eventos']), ('indeterminado', None))
            self.assertIn('truncado', d['motivos'])

    def test_sustitucion_mismo_inode(self):
        with tempfile.TemporaryDirectory() as td:
            fs, r = self._base(td)
            v = fs.f[fs.base][1]
            v[len(v) - 200:len(v) - 190] = b'XXXXXXXXXX'      # contenido ya leido modificado
            S.trafico(fs, T0 + 600, T0 + 660)
            r.avanzar(fs.listado(), fs.leer, T0 + 661, DZ)
            d = A.dictamen(r.e, T0, T0 + 650)
            self.assertIn('sustituido', d['motivos'])
            self.assertIsNone(d['eventos'])

    def test_rotado_borrado_es_perdida(self):
        with tempfile.TemporaryDirectory() as td:
            fs, r = self._base(td)
            fs.rotar(T0 + 610)
            fs.f.pop(fs.base + '.0')
            r.avanzar(fs.listado(), fs.leer, T0 + 700, DZ)
            d = A.dictamen(r.e, T0, T0 + 650)
            self.assertIn('perdida', d['motivos'])
            self.assertIsNone(d['eventos'])

    def test_sustitucion_de_fichero_rotado(self):
        with tempfile.TemporaryDirectory() as td:
            fs, r = self._base(td)
            fs.rotar(T0 + 610)
            ino, datos = fs.f[fs.base + '.0']
            datos[100:110] = b'YYYYYYYYYY'
            datos[len(datos) - 300:len(datos) - 290] = b'ZZZZZZZZZZ'
            r.avanzar(fs.listado(), fs.leer, T0 + 700, DZ)
            self.assertFalse(r.e['continuidad'])

    def test_carrera_entre_listado_y_lectura_se_reintenta(self):
        with tempfile.TemporaryDirectory() as td:
            fs, r = self._base(td)
            listado = fs.listado()
            fs.rotar(T0 + 610)                      # rota tras el listado
            S.trafico(fs, T0 + 610, T0 + 640, eventos=[(T0 + 620, EVENTOS[1])])
            r.avanzar(listado, fs.leer, T0 + 650, DZ)
            self.assertTrue(r.e['continuidad'])
            self.assertEqual(r.e['reintentos'], 1)
            r.avanzar(fs.listado(), fs.leer, T0 + 700, DZ)
            d = A.dictamen(r.e, T0, T0 + 650)
            self.assertEqual(d['estado'], 'con_eventos', d['motivos'])

    def test_evento_partido_entre_consultas(self):
        with tempfile.TemporaryDirectory() as td:
            fs, r = self._base(td)
            linea = f'{S.marca(T0 + 620)} {EVENTOS[0]}\n'.encode()
            fs.f[fs.base][1] += linea[:20]
            r.avanzar(fs.listado(), fs.leer, T0 + 621, DZ)
            fs.f[fs.base][1] += linea[20:]
            r.avanzar(fs.listado(), fs.leer, T0 + 700, DZ)
            d = A.dictamen(r.e, T0, T0 + 650)
            self.assertEqual(len(d['eventos']), 1)

    def test_almacen_manipulado(self):
        with tempfile.TemporaryDirectory() as td:
            fs, r = self._base(td)
            p = Path(td) / 'a' / 'system.log' / 'tramos.gz'
            b = bytearray(p.read_bytes())
            # Sustituye un miembro por otro contenido valido pero distinto.
            idx = [json.loads(x) for x in (p.parent / 'tramos.jsonl').read_text().splitlines()]
            m = idx[-1]
            nuevo = gzip.compress(b'manipulado\n', mtime=0)
            b[m['gz_desde']:m['gz_desde'] + m['gz_bytes']] = nuevo
            p.write_bytes(bytes(b))
            idx[-1]['gz_bytes'] = len(nuevo)
            (p.parent / 'tramos.jsonl').write_text(''.join(json.dumps(x) + '\n' for x in idx))
            self.assertTrue(A.verificar_almacen(p.parent)['problemas'])


class Limites(unittest.TestCase):
    def test_sin_eventos_solo_con_cobertura_demostrada(self):
        with tempfile.TemporaryDirectory() as td:
            fs = S.Fs()
            S.trafico(fs, T0 - 600, T0 - 60)
            r = montar(td, fs, T0 - 60)
            correr(fs, r, T0 - 60, T0 + 3600)
            d = A.dictamen(r.e, T0, T0 + 3600)
            self.assertEqual((d['estado'], d['eventos']), ('sin_eventos', []))

    def test_vigilancia_iniciada_tarde(self):
        with tempfile.TemporaryDirectory() as td:
            fs = S.Fs()
            S.trafico(fs, T0 - 600, T0 + 60, eventos=[(T0 + 10, EVENTOS[0])])
            r = montar(td, fs, T0 + 60)            # el evento de T0+10 queda antes del limite
            correr(fs, r, T0 + 60, T0 + 600)
            d = A.dictamen(r.e, T0, T0 + 600)
            self.assertEqual(d['estado'], 'indeterminado')
            self.assertIn('vigilancia_iniciada_despues_de_desde', d['motivos'])

    def test_sin_consulta_posterior_al_final(self):
        with tempfile.TemporaryDirectory() as td:
            fs = S.Fs()
            S.trafico(fs, T0 - 600, T0 - 60)
            r = montar(td, fs, T0 - 60)
            S.trafico(fs, T0 - 60, T0 + 500)
            r.avanzar(fs.listado(), fs.leer, T0 + 500, DZ)
            d = A.dictamen(r.e, T0, T0 + 600)
            self.assertIn('sin_consulta_posterior_a_hasta', d['motivos'])
            self.assertIsNone(d['eventos'])

    def test_evento_fuera_de_ventana_no_cuenta(self):
        with tempfile.TemporaryDirectory() as td:
            fs = S.Fs()
            S.trafico(fs, T0 - 600, T0 - 60)
            r = montar(td, fs, T0 - 60)
            correr(fs, r, T0 - 60, T0 + 1200, eventos=[(T0 + 900, EVENTOS[2])])
            self.assertEqual(A.dictamen(r.e, T0, T0 + 600)['estado'], 'sin_eventos')
            self.assertEqual(A.dictamen(r.e, T0, T0 + 1200)['estado'], 'con_eventos')


class Remoto(unittest.TestCase):
    def test_lector_comprueba_inode_antes_y_despues(self):
        def run(host, orden, timeout=20):
            if 'tail -c +11' in orden:
                return 0, b'hola mundo\n#55 55', b''
            return 0, b'x\n#55 56', b''
        leer = A.lector('h', run)
        self.assertEqual(leer('/var/log/system.log', 55, 10, 21), b'hola mundo')
        self.assertIsNone(leer('/var/log/system.log', 55, 0, 1))

    def test_listado_y_desfase(self):
        def run(host, orden, timeout=20):
            return 0, (b'1796690000 -0500\n/var/log/system.log 2047 459097 1796690000\n'
                       b'/var/log/system.log.0 2045 523626 1796688000\n/var/log/ntpd.log 7 89388 1796000000\n'), b''
        listado, ep, dz = A.listar('h', run)
        self.assertEqual((ep, dz, listado['/var/log/system.log.0']['inode']), (1796690000, -18000, 2045))
        self.assertEqual([x[0] for x in A.cadena(listado, '/var/log/system.log')], [-1, 0])


class Vigilante(unittest.TestCase):
    """Bucle vigilar() completo contra dos pfSense simulados a traves de las ordenes ssh reales."""

    def montar(self, td, eventos=()):
        import re as _re
        t = [float(T0 - 120)]
        fss = {'a': S.Fs(semilla=1), 'b': S.Fs(semilla=2)}
        for fs in fss.values():
            S.trafico(fs, T0 - 900, t[0])
        pend = list(eventos)

        def run(host, orden, timeout=20):
            fs = fss[host]
            if orden.startswith('date'):
                filas = [f'{int(t[0])} -0500'] + [f'{n} {i["inode"]} {i["size"]} {i["mtime"]}'
                                                  for n, i in fs.listado().items()]
                return 0, ('\n'.join(filas) + '\n').encode(), b''
            m = _re.search(r"tail -c \+(\d+) (\S+)(?: \| head -c (\d+))?", orden)
            nombre, desde = m.group(2), int(m.group(1)) - 1
            info = fs.listado().get(nombre)
            if info is None:
                return 1, b'', b'no existe'
            hasta = desde + int(m.group(3)) if m.group(3) else info['size']
            datos = fs.leer(nombre, info['inode'], desde, hasta) or b''
            return 0, datos + f'\n#{info["inode"]} {info["inode"]}'.encode(), b''

        def dormir(d):
            a, b = t[0], t[0] + d
            for n, fs in fss.items():
                ev = [(x, y) for (x, y) in pend if a <= x < b] if n == 'a' else ()
                S.trafico(fs, a, b, eventos=ev, rnd=fs.rnd)
            t[0] = b
        return t, run, dormir

    def test_vigilar_consulta_final_y_dictamen(self):
        viejo = A.REGISTROS
        A.REGISTROS = ('/var/log/system.log',)
        try:
            with tempfile.TemporaryDirectory() as td:
                t, run, dormir = self.montar(td, eventos=[(T0 + 1500, EVENTOS[0])])
                d = Path(td) / 'ev'
                A.vigilar(d, T0 + 3600, 60, run=run, reloj=lambda: t[0], dormir=dormir,
                          equipos={'a': 'a', 'b': 'b'})
                self.assertGreater(t[0], T0 + 3600)
                self.assertLess(t[0], T0 + 3600 + 5)        # la consulta final no espera el periodo
                r = A.dictamen_dir(d, T0, T0 + 3600, esperados=2)
                self.assertEqual(r['estado'], 'con_eventos')
                self.assertEqual(len(r['registros']['a:/var/log/system.log']['eventos']), 1)
                self.assertEqual(r['registros']['b:/var/log/system.log']['estado'], 'sin_eventos')
                self.assertGreater(r['registros']['a:/var/log/system.log']['rotaciones'], 1)
                self.assertEqual(A.dictamen_dir(d, T0, T0 + 1400, esperados=2)['estado'], 'sin_eventos')
                # ausencia de un registro esperado no es "cero eventos"
                self.assertEqual(A.dictamen_dir(d, T0, T0 + 1400, esperados=4)['estado'], 'indeterminado')
        finally:
            A.REGISTROS = viejo

    def test_solicitud_adelanta_la_consulta(self):
        viejo = A.REGISTROS
        A.REGISTROS = ('/var/log/system.log',)
        try:
            with tempfile.TemporaryDirectory() as td:
                t, run, dormir = self.montar(td)
                d = Path(td) / 'ev'
                polls = []

                def dormir2(x):
                    dormir(x)
                    if abs(t[0] - (T0 + 10)) < 0.6 and not polls:
                        (d / A.SOLICITUD).write_text('1')
                        polls.append(t[0])
                A.vigilar(d, T0 + 30, 600, run=run, reloj=lambda: t[0], dormir=dormir2, equipos={'a': 'a', 'b': 'b'})
                e = json.loads((d / 'a' / 'system.log' / 'estado.json').read_text())
                self.assertGreaterEqual(e['polls'], 3)      # inicial periodo 600 s: solo la solicitud y la final
                self.assertFalse((d / A.SOLICITUD).exists())
        finally:
            A.REGISTROS = viejo


if __name__ == '__main__':
    unittest.main()
