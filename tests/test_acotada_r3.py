"""Regresiones ACOTADA-R3: espera de identidad desde +164 y extremos del cierre.

Sin red. Relojes, procesos y vigilantes dobles con la cadencia real observada en
ACOTADA-R2 (lecturas VIP cada ~2,16 s, ultima antes de +164 en +162,157).
"""
import json,subprocess,sys,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'operacion'))
import calendario_acotado as cal
import comprobacion_acotada as ar
import control_temporal_c10 as ct
import observacion_intervalos as obs
import ejecutar_supervision_c10 as sup
import validar_reloj_vips as vip
import vigilar_reloj_c10 as vrc
import trabajador_acotada as trab
from test_diagnostico_integrado import consulta
from test_observacion_intervalos import fila
from test_ntp_dos_vip import corte
from test_acotada_absoluta import plan,fixture_cierre
from diagnostico_ntp import APTO

T0=1000
FASE,PERIODO=.468,(162.157-.468)/75  # ACOTADA-R2: 76 lecturas de +0,468 a +162,157; la siguiente en ~+164,31


def finales(b,defecto=None):
    for role,ip in [('sensor','10.10.60.1'),('dc1','10.10.10.1')]:
        rs=[consulta(T0+o,i,ip,defecto if (role=='dc1' and i==7) else None) for i,o in enumerate(cal.NTP)]
        ar.guardar(b/f'ntp_{role}-final.json',dict(referencia=ip,muestras=rs))


def vips(hasta,fase=FASE,periodo=PERIODO,cambio=None):
    out=[];k=0
    while T0+fase+k*periodo<=hasta:
        x=corte(T0+fase+k*periodo)
        if cambio and fase+k*periodo>=cambio[0]:cambio[1](x)
        out.append(x);k+=1
    return out


def escribir(b,filas,cola=''):
    (b/'vigilante-vips.jsonl').write_text(''.join(json.dumps(x)+'\n' for x in filas)+cola,encoding='utf-8')


def master_a_b(x):
    for n,e in (('a','BACKUP'),('b','MASTER')):
        for v in x[n]['estado']['interfaces'].values():v['carp']=e


def reinicio_ntpd(x):x['a']['estado']['pid']=99;x['a']['estado']['sockets']={k:99 for k in x['a']['estado']['sockets']}


class Decision(unittest.TestCase):
    def setUp(self):
        d=tempfile.TemporaryDirectory();self.addCleanup(d.cleanup);self.b=Path(d.name);self.p=plan()
    def dec(self,ahora):return ar.decidir_tanda(self.b,self.p,ahora)

    def test_lectura_posterior_valida_cierra_la_espera(self):
        finales(self.b);escribir(self.b,vips(T0+164.2))
        r=self.dec(T0+164.2);self.assertEqual(r['estado'],'pendiente');self.assertNotIn('auditoria',r)
        escribir(self.b,vips(T0+164.4));r=self.dec(T0+164.4)
        self.assertEqual(r['estado'],'apta');self.assertEqual(r['auditoria']['estado'],APTO)
        # La auditoria guardada es reproducible por la puerta comun con su propia identidad.
        a=r['auditoria'];from diagnostico_ntp import auditar
        self.assertEqual(json.loads(json.dumps(auditar(ar.leer(self.b/'ntp_sensor-final.json'),ar.leer(self.b/'ntp_dc1-final.json'),a['comparacion']['identidad_vips'],'vip_mismo_reloj'))),json.loads(json.dumps(a)))

    def test_llegada_fuera_de_plazo_no_se_acepta(self):
        finales(self.b);escribir(self.b,vips(T0+167.9))
        escribir(self.b,[x for x in vips(T0+167.9) if x['wall_ns']/1e9<T0+164])
        self.assertEqual(self.dec(T0+167.99)['estado'],'pendiente')
        r=self.dec(T0+168.0);self.assertEqual(r['estado'],'fallo')
        self.assertEqual(r['motivo'],'tanda_fuera_de_plazo:identidad_sin_extremo_final')
        self.assertEqual(r['auditoria']['estado'],'indeterminado')
        # Una lectura que llega despues de +168 no rehabilita la tanda.
        escribir(self.b,vips(T0+168.5));r=self.dec(T0+168.5)
        self.assertEqual((r['estado'],r['motivo']),('fallo','tanda_fuera_de_plazo:decision_tras_fin_tanda'))

    def test_ausencia_de_identidad_falla_sin_esperar(self):
        finales(self.b)
        r=self.dec(T0+164.1);self.assertEqual(r['estado'],'fallo');self.assertTrue(r['motivo'].startswith('identidad_ilegible'))
        escribir(self.b,[]);r=self.dec(T0+164.1)
        self.assertEqual((r['estado'],r['motivo']),('fallo','tanda_no_conforme'))
        # Sin extremo inicial (+48) no hay nada que esperar.
        escribir(self.b,[x for x in vips(T0+164.2) if x['wall_ns']/1e9>T0+60])
        self.assertEqual(self.dec(T0+164.2)['estado'],'fallo')

    def test_cambio_de_master_o_daemon_decide_aunque_falte_el_extremo(self):
        for nombre,cambio in (('master',master_a_b),('daemon',reinicio_ntpd)):
            with self.subTest(nombre):
                finales(self.b);escribir(self.b,vips(T0+164.2,cambio=(100,cambio)))
                r=self.dec(T0+164.2);self.assertEqual((r['estado'],r['motivo']),('fallo','tanda_no_conforme'))
                self.assertTrue(r['auditoria']['comparacion']['identidad_vips']['problemas'])
                for f in self.b.iterdir():f.unlink()

    def test_lectura_invalida_o_hueco_deciden_fallo(self):
        finales(self.b);xs=vips(T0+164.2);xs[-1]['b']={'error':'ssh_rc=255','envio_epoch':0,'recepcion_epoch':0}
        escribir(self.b,xs);self.assertEqual(self.dec(T0+164.2)['estado'],'fallo')
        xs=[x for x in vips(T0+164.2) if not T0+150<x['wall_ns']/1e9<T0+158];escribir(self.b,xs)
        r=self.dec(T0+164.2);self.assertEqual(r['estado'],'fallo')
        self.assertIn('hueco o tiempo no creciente en identidad',r['auditoria']['comparacion']['identidad_vips']['insuficiencias'])

    def test_archivo_incompleto(self):
        finales(self.b);xs=vips(T0+164.4)
        # Ultima fila (la que cubre +164) a medio escribir: se espera, no se interpreta.
        escribir(self.b,xs[:-1],json.dumps(xs[-1])[:500])
        self.assertEqual(self.dec(T0+164.35)['estado'],'pendiente')
        escribir(self.b,xs);self.assertEqual(self.dec(T0+164.4)['estado'],'apta')
        # Una fila completa corrupta no es escritura en curso.
        escribir(self.b,xs[:-1],'{"wall_ns": \n');r=self.dec(T0+164.4)
        self.assertEqual(r['estado'],'fallo');self.assertTrue(r['motivo'].startswith('identidad_ilegible'))

    def test_fallo_simultaneo_ntp_e_identidad(self):
        # NTP invalida mientras la identidad aun no cubre +164: no se espera.
        finales(self.b,'rate');escribir(self.b,vips(T0+164.2))
        r=self.dec(T0+164.2);self.assertEqual((r['estado'],r['motivo']),('fallo','tanda_no_conforme'))
        self.assertIn('dc1:consulta_invalida',r['auditoria']['insuficiencias'])
        # Y ademas cambio de MASTER: sigue siendo fallo, con ambas causas registradas.
        escribir(self.b,vips(T0+164.2,cambio=(100,master_a_b)));r=self.dec(T0+164.2)
        self.assertEqual(r['estado'],'fallo');self.assertIn('identidad_no_acreditada',r['auditoria']['insuficiencias'])
        self.assertIn('dc1:consulta_invalida',r['auditoria']['insuficiencias'])

    def test_final_ntp_ausente_espera_solo_hasta_168(self):
        escribir(self.b,vips(T0+164.4))
        self.assertEqual(self.dec(T0+165)['estado'],'pendiente')
        r=self.dec(T0+168);self.assertEqual(r['motivo'],'tanda_fuera_de_plazo:ntp_final_ausente')


class Simulacion(unittest.TestCase):
    """Supervisor operativo completo con reloj de 0,1 s y procesos con hora de salida."""
    def correr(self,cambio=None,colgar_vips=None,salida_obs=1201.15,salida_vips=None,cierre_s=1.0,vips_hasta=1201,parada_s=1.0):
        d=tempfile.TemporaryDirectory();self.addCleanup(d.cleanup);b=Path(d.name);p=plan();ar.guardar(b/'plan.json',p)
        t=[994.0];maq={r:obs.Maquina() for r in ('sensor','dc1')};hecho={'sec':999,'vips':0,'final':False,'cierre':set()};paradas=[]
        salida_vips=salida_vips if salida_vips is not None else vips_hasta+.16
        xs_vips=vips(vips_hasta,cambio=cambio)+[corte(vips_hasta+.16)]
        xs_vips=[x for x in xs_vips if x['wall_ns']/1e9<=salida_vips]
        salidas={'vigilante-sensor':salida_obs,'vigilante-dc1':salida_obs,'vigilante-vips':salida_vips,
                 'ntp_sensor':1161.0,'ntp_dc1':1161.0,'dns':1173.0,'captura_sensor':1200.3,'captura_dc1':1200.3}
        def materializar():
            if not (b/'control.json').exists():return
            for sec in range(hecho['sec']+1,int(t[0])+1):
                for role in maq:
                    if sec<=salidas['vigilante-'+role]:
                        row=fila(sec-1000,equipo=role);row['observacion']=maq[role].observar(row)
                        with (b/f'vigilante-{role}.jsonl').open('a') as f:f.write(json.dumps(row)+'\n')
            hecho['sec']=max(hecho['sec'],int(t[0]))
            while hecho['vips']<len(xs_vips) and xs_vips[hecho['vips']]['wall_ns']/1e9<=t[0]:
                x=xs_vips[hecho['vips']];hecho['vips']+=1
                if colgar_vips is None or x['wall_ns']/1e9<colgar_vips:
                    with (b/'vigilante-vips.jsonl').open('a') as f:f.write(json.dumps(x)+'\n')
            if t[0]>=1161 and not hecho['final']:
                for role,ip in [('sensor','10.10.60.1'),('dc1','10.10.10.1')]:
                    rs=[consulta(T0+o,i,ip) for i,o in enumerate(cal.NTP)]
                    (b/f'ntp_{role}.jsonl').write_text(json.dumps(dict(tipo='final',resultado=dict(referencia=ip,muestras=rs)))+'\n')
                hecho['final']=True
            for role in maq:
                if t[0]>=salidas['vigilante-'+role] and role not in hecho['cierre']:
                    hecho['cierre'].add(role);x=dict(tipo='cierre_observacion',protocolo=obs.MODO,desde_epoch=1008,hasta_epoch=T0+vips_hasta-1000,resumen=maq[role].resumen(1008,T0+vips_hasta-1000,True))
                    with (b/f'vigilante-{role}.jsonl').open('a') as f:f.write(json.dumps(x)+'\n')
        class Proc:
            pid=123;returncode=None
            def __init__(s,role):s.role=role
            def poll(s):return 0 if t[0]>=salidas[s.role] else None
            def wait(s,timeout):
                if salidas[s.role]>t[0]+timeout:
                    t[0]+=timeout;materializar();raise subprocess.TimeoutExpired(s.role,timeout)
                t[0]=max(t[0],salidas[s.role]);materializar();return 0
        class PS(ar.Procesos):
            def iniciar(s,role):
                s.ps[role]=Proc(role)
                if role.startswith('vigilante-') or role in ('ntp_sensor','ntp_dc1','dns'):(b/(role+'.jsonl')).touch()
            def parar(s,limite):paradas.append(limite);t[0]+=parada_s;return dict(ok=True)
        def dormir(dt):t[0]+=dt;materializar()
        def close(base,pl,limite):
            fixture_cierre(base,pl);r=__import__('cierre_acotada').evaluar(base,pl);t[0]+=cierre_s;return r
        class Tiempo:
            time=staticmethod(lambda:t[0]);monotonic=staticmethod(lambda:t[0])
        original=ct.comprobar
        with patch.object(ct,'comprobar',side_effect=lambda base,ahora=None:original(base,ahora,lambda pid:True)), \
             patch.object(ar,'time',Tiempo):
            r=ar.ejecutar(b,PS,cal.Reloj(lambda:t[0],lambda:t[0],dormir),lambda *a:None,close)
        self.assertEqual(len(paradas),1);self.assertFalse(r['continuar_hora']);self.assertEqual(r['reintentos'],0)
        return b,r

    def test_cadencia_r2_aprueba_esperando_la_lectura_de_164(self):
        b,r=self.correr();self.assertTrue(r['aprobada'],r);self.assertFalse((b/'fallo.json').exists())
        e=ar.leer(b/'auditoria-espera.json')
        self.assertEqual(e['primera']['estado'],'pendiente');self.assertEqual(e['decision']['estado'],'apta')
        self.assertGreaterEqual(e["decision"]["t"],164.3);self.assertLess(e['decision']['t'],168)
        self.assertTrue(ct.comprobar(b,1204)['ok'])
        self.assertLessEqual(r['duracion_wall_s'],240)

    def test_sin_espera_la_cadencia_r2_habria_fallado(self):
        # Documenta la carrera: a +164,0 la identidad aun no cubre el extremo.
        d=tempfile.TemporaryDirectory();self.addCleanup(d.cleanup);b=Path(d.name)
        ident=vip.validar(vips(T0+164.0),T0+48,T0+164)
        self.assertEqual(ident['insuficiencias'],['cobertura de identidad incompleta'])

    def test_cambio_de_master_tras_164_detiene(self):
        b,r=self.correr(cambio=(164,master_a_b));self.assertFalse(r['aprobada'])
        self.assertEqual(ar.leer(b/'fallo.json')['motivo'],'tanda_no_conforme')
        self.assertLess(ar.leer(b/'fallo.json')['epoch'],T0+168)

    def test_vigilante_vips_sin_progreso_detiene_antes_de_168(self):
        b,r=self.correr(colgar_vips=T0+163);self.assertFalse(r['aprobada'])
        f=ar.leer(b/'fallo.json');self.assertLess(f['epoch'],T0+168);self.assertIn('vigilante_vips',f['motivo'])
        self.assertFalse((b/'auditoria.json').exists())

    def test_extremos_del_cierre(self):
        for nombre,kw,ok in [('vigilantes_a_203_99',dict(salida_obs=1203.99,salida_vips=1203.99),True),
                             ('vigilante_a_204_01',dict(salida_obs=1204.01),False),
                             ('vips_a_204_01',dict(salida_vips=1204.01),False),
                             ('cierre_hasta_209_9',dict(salida_obs=1202.2,cierre_s=7.6),True),
                             ('cierre_pasa_de_210',dict(salida_obs=1202.2,cierre_s=7.9),False),
                             ('parada_pasa_de_240',dict(parada_s=40),False)]:
            with self.subTest(nombre):
                b,r=self.correr(**kw);self.assertEqual(r['aprobada'],ok,(nombre,r.get('error')))
                if not ok:self.assertTrue((b/'fallo.json').exists() or r['duracion_wall_s']>240)

    def test_plazo_antiguo_203_rompia_el_cierre(self):
        # Con fin +203 la ultima lectura VIP sin recorte salia en ~+205,2 > +204.
        b,r=self.correr(vips_hasta=1203,salida_vips=1203+PERIODO);self.assertFalse(r['aprobada'])
        self.assertIn('vigilante-vips',ar.leer(b/'fallo.json')['motivo'])


class Vigilantes(unittest.TestCase):
    def test_trabajador_usa_fin_201(self):
        self.assertEqual(trab.VIGILANCIA_HASTA,201)
        d=tempfile.TemporaryDirectory();self.addCleanup(d.cleanup);b=Path(d.name)
        p=plan();p['t0']=1000;(b/'plan.json').write_text(json.dumps(p))
        for role,script in (('vigilante-vips','validar_reloj_vips.py'),('vigilante-sensor','vigilar_reloj_c10.py')):
            with self.subTest(role),patch.object(trab.time,'time',return_value=999.0),patch.object(trab.signal,'alarm',create=True),patch.object(trab,'ticks',return_value=1), \
                 patch.object(trab.os,'execv',side_effect=SystemExit) as ex,patch.object(sys,'argv',['x','--rol',role,'--plan',str(b/'plan.json')]):
                with self.assertRaises(SystemExit):trab.main()
                cmd=ex.call_args[0][1];self.assertTrue(cmd[1].endswith(script))
                self.assertEqual(cmd[cmd.index('--hasta-epoch')+1],'1201')
                (b/f'pid-{role}.json').unlink()

    def test_vips_no_duerme_mas_alla_del_plazo(self):
        t=[1000.0];lineas=[]
        def c():t[0]+=.16;return dict(corte(t[0]))
        with patch.object(vip,'corte',c),patch.object(vip.time,'time',lambda:t[0]),patch.object(vip.time,'time_ns',lambda:int(t[0]*1e9)), \
             patch.object(vip.time,'sleep',lambda s:t.__setitem__(0,t[0]+s)),patch('builtins.print',lambda s,flush=False:lineas.append(s)):
            self.assertEqual(vip.vigilar(1201.0),0)
        self.assertLessEqual(t[0],1201.0+.16+1e-9)
        self.assertGreaterEqual(json.loads(lineas[-1])['wall_ns']/1e9,1200)

    def test_observacion_sale_antes_de_204_aun_con_lectura_lenta_final(self):
        for lenta in (False,True):
            with self.subTest(lenta=lenta):
                d=tempfile.TemporaryDirectory();self.addCleanup(d.cleanup);out=Path(d.name)/'o.jsonl'
                t=[1000.3]
                def m():
                    x=fila(t[0]-1000,b=200000 if (lenta and t[0]>=1201) else 200)
                    return {k:(int(v) if isinstance(v,float) else v) for k,v in x.items()}
                class Tm:
                    time=staticmethod(lambda:t[0]);monotonic=staticmethod(lambda:t[0])
                    sleep=staticmethod(lambda s:t.__setitem__(0,t[0]+s))
                with patch.object(vrc,'muestra',m),patch.object(vrc,'time',Tm),patch.object(vrc,'_lector_nativo',lambda:None):
                    vrc.vigilar_observacion(1201.0,out,1008.0)
                self.assertLess(t[0],1204.0)
                filas=[json.loads(l) for l in out.read_text().splitlines()]
                self.assertEqual(filas[-1]['tipo'],'cierre_observacion')
                self.assertGreaterEqual(filas[-2]['wall_ns']/1e9,1200)

    def test_ultima_linea_ignora_fragmento_en_curso(self):
        d=tempfile.TemporaryDirectory();self.addCleanup(d.cleanup);f=Path(d.name)/'v.jsonl'
        f.write_text(json.dumps({'wall_ns':1})+'\n'+'{"wall_ns": 2, "a"');self.assertEqual(sup.ultima_linea(f)['wall_ns'],1)
        f.write_text('{"wall_ns": 2, "a"')
        with self.assertRaises(ValueError):sup.ultima_linea(f)
        f.write_text(json.dumps({'wall_ns':3})+'\n');self.assertEqual(sup.ultima_linea(f)['wall_ns'],3)


class IdentidadR3(unittest.TestCase):
    OP=Path(__file__).resolve().parents[1]/'operacion'
    def test_auxiliar_r3_estado_propio_y_mismo_comando(self):
        import cf_captura_acotada_r3 as r3, cf_captura_acotada_r2 as r2, cf_captura_acotada as viejo
        self.assertEqual(r3.STATE.as_posix(),'/var/lib/cyberflow-acotada-captura-r3')
        self.assertEqual(len({x.STATE.as_posix() for x in (r3,r2,viejo)}),3)
        self.assertEqual(r3.comando(192),r2.comando(192));self.assertEqual(r3.FILTER,r2.FILTER)
        raw=(self.OP/'cf_captura_acotada_r3.py').read_bytes()
        self.assertTrue(raw.startswith(b'#!/usr/bin/python3 -I\n'));self.assertNotIn(b'\r',raw)
        self.assertEqual(trab.AUXILIAR_SENSOR,'/usr/local/sbin/cf-captura-acotada-r3')
    def test_r3_consumido_bloquea(self):
        import cf_captura_acotada_r3 as r3
        with tempfile.TemporaryDirectory() as td:
            p=Path(td);(p/'intento.json').write_text('{}')
            with patch.object(r3,'STATE',p),patch.object(r3.os,'geteuid',return_value=0,create=True), \
                 patch.object(r3.Path,'exists',return_value=True),patch.object(r3.subprocess,'run') as run:
                with self.assertRaises(RuntimeError):r3.main(['comprobar'])
                run.assert_not_called()
    def test_plan_fija_sha_r3(self):
        import crear_plan_acotada as cp,hashlib
        real=Path.read_bytes
        def leer(self):return b'' if self.name=='libcf_reloj.so' else real(self)
        with tempfile.TemporaryDirectory() as td,patch.object(Path,'read_bytes',leer):
            p=cp.crear(Path(td)/'ACOTADA-R3-PRUEBA',2000000000)
        self.assertEqual(p['auxiliar_sensor'],dict(ruta='/usr/local/sbin/cf-captura-acotada-r3',
            sha256=hashlib.sha256((self.OP/'cf_captura_acotada_r3.py').read_bytes()).hexdigest()))
    def test_instalador_r3_hashes_y_r2_intacto(self):
        import ast,hashlib
        arbol=ast.parse((self.OP/'instalar_acotada_r3_sensor.py').read_text(encoding='utf-8'))
        c={t.id:ast.literal_eval(n.value) for n in arbol.body if isinstance(n,ast.Assign) for t in n.targets
           if isinstance(t,ast.Name) and isinstance(n.value,ast.Constant)}
        self.assertEqual(c['ID'],'ACOTADA-R3-20261207')
        self.assertEqual(c['AUX_SHA'],hashlib.sha256((self.OP/'cf_captura_acotada_r3.py').read_bytes()).hexdigest())
        self.assertEqual(c['R2_SHA'],'de8da6b8870121cc57d952db32d843b01df198d968ab624d2f27ee93775af04e')
        self.assertEqual(c['FUENTES_SHA'],hashlib.sha256((self.OP/'preparar_fuentes_acotada.py').read_bytes().replace(b'\r\n',b'\n')).hexdigest())
        self.assertEqual(c['REGLA'],'m4rk ALL=(root) NOPASSWD: /usr/local/sbin/cf-captura-acotada-r3\n')
        texto=(self.OP/'instalar_acotada_r3_sensor.py').read_text(encoding='utf-8')
        self.assertNotIn('unlink',texto.split('R2_LOCK')[1].split('\n')[0])
        self.assertIn("'identidad r2 alterada'",texto)


if __name__=='__main__':unittest.main()
