"""Solo datos sintéticos, relojes simulados y ejecutores falsos; no red."""
import copy
import json
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"operacion"))
import observacion_intervalos as o
import vigilar_reloj_c10 as v
import control_temporal_c10 as ct
import ejecutar_supervision_c10 as sup
import regla_temporal_prospectiva as regla
import vigia_v2 as vg


def fila(t, b=200, salto=0, equipo="sensor"):
    raw = 1_000_000 + t*1_000_000_000
    return dict(equipo=equipo, raw_antes_ns=raw-b//2, raw_despues_ns=raw-b//2+b,
                raw_ns=raw-b//2+b//2, wall_ns=1_000_000_000_000+t*1_000_000_000+salto,
                lectura_bracket_ns=b)


def registros(xs):
    m=o.Maquina(); out=[]
    for x in xs:
        d=copy.deepcopy(x);d['observacion']=m.observar(d);out.append(d)
    return m,out


class Intervalos(unittest.TestCase):
    def test_umbrales_inclusivos(self):
        for b in (50000,50001):
            m,rs=registros([fila(0),fila(1,b),fila(2)])
            self.assertEqual(rs[1]['observacion']['calidad'], 'lectura_valida' if b==50000 else 'lectura_insuficiente_50us')
            self.assertTrue(o.auditar(rs,1000,1002)['ok'])
        for signo in (-1,1):
            self.assertEqual(o.comparar((0,0,0),(10**9,10**9+signo*100000,10**9))['estado'],'compatible_observacional')
            self.assertEqual(o.comparar((0,0,0),(10**9,10**9+signo*100001,10**9))['estado'],'fallo')
        self.assertEqual(o.comparar((0,0,0),(o.GAP_NS,o.GAP_NS,o.GAP_NS))['estado'],'compatible_observacional')
        self.assertEqual(o.comparar((0,0,0),(o.GAP_NS+1,o.GAP_NS+1,o.GAP_NS+1))['estado'],'insuficiente')

    def test_lentas_consecutivas_conservan_ambos_lados(self):
        m,rs=registros([fila(0),fila(1,60000),fila(2,60000),fila(3)])
        self.assertEqual(rs[1]['observacion']['dependencias'][0],dict(lectura=1,anterior=[0,1],siguiente=[1,2]))
        self.assertEqual(rs[2]['observacion']['resuelve_siguiente_de'],1)
        self.assertEqual(rs[3]['observacion']['resuelve_siguiente_de'],2)
        self.assertEqual(rs[2]['observacion']['comparacion_entrante']['lecturas_insuficientes'],[1,2])
        self.assertEqual(o.auditar(rs,1000,1003)['estado'],'observacion_completa_con_incidencias')

    def test_extremos_y_cobertura(self):
        for xs in ([fila(0,60000),fila(1)], [fila(0),fila(1,60000)], [fila(0)], []):
            m,rs=registros(xs);self.assertFalse(o.auditar(rs,1000,1001)['ok'])
        m,rs=registros([fila(1),fila(2)])
        self.assertIn('extremo_inicial_ausente',o.auditar(rs,1000,1002)['insuficiencias'])
        self.assertIn('extremo_final_ausente',o.auditar(rs,1001,1003)['insuficiencias'])

    def test_ambiguedad_sin_salto(self):
        m,rs=registros([fila(0),fila(1,60000,100000)])
        r=o.auditar(rs,1000,1001)
        self.assertFalse(r['fallos']);self.assertIn('comparacion_ambigua',r['insuficiencias'])

    def test_fallo_prevalece_sin_borrar_insuficiencia(self):
        m,rs=registros([fila(0),{},fila(2),fila(3,60000,2000000)])
        r=o.auditar(rs,1000,1003)
        self.assertEqual(r['estado'],'fallo');self.assertTrue(r['fallos'] and r['insuficiencias'])
        self.assertIsNone(rs[2]['observacion']['comparacion_entrante'])

    def test_no_monotonia_y_hueco_no_aprueban(self):
        for xs in ([fila(0),fila(2)], [fila(0),fila(1,salto=-2000000000)]):
            m,rs=registros(xs);self.assertFalse(o.auditar(rs,1000,1002)['ok'])

    def test_no_adivina_brackets_o_modo(self):
        for key in ('raw_antes_ns','raw_despues_ns','wall_ns','equipo'):
            x=fila(1);del x[key]
            m,rs=registros([fila(0),x]);self.assertFalse(o.auditar(rs,1000,1001)['ok'])
        self.assertFalse(o.auditar([fila(0),fila(1)],1000,1001)['ok'])
        x=fila(0);x['lectura_bracket_ns']=True
        with self.assertRaises(ValueError):o.triple(x)

    def test_estado_falseado_y_cierre_ausente(self):
        m,rs=registros([fila(0),fila(1)])
        rs[1]['observacion']['lecturas']=999
        self.assertIn('estado_no_reproducible',o.auditar(rs,1000,1001)['insuficiencias'])
        m,rs=registros([fila(0),fila(1)])
        self.assertIn('cierre_ausente',o.auditar(rs,1000,1001,True)['insuficiencias'])

    def test_cierre_explicito(self):
        m,rs=registros([fila(0),fila(1)])
        rs.append(dict(tipo='cierre_observacion',protocolo=o.MODO,desde_epoch=1000,hasta_epoch=1001,resumen=m.resumen(1000,1001,True)))
        self.assertTrue(o.auditar(rs,1000,1001,True)['ok'])
        rs.append(fila(2));self.assertFalse(o.auditar(rs,1000,1001,True)['ok'])

    def test_modo_historico_sigue_rechazando_lenta(self):
        self.assertEqual(v.evaluar_lectura(fila(1,60000),fila(0))['estado'],'insuficiente')


class Cadena(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
        self.b=Path(self.tmp.name);o._lectores.clear()
        self.guardar('control.json',dict(regla=o.MODO,modo='vip_mismo_reloj',desde_epoch=2000,hasta_epoch=5600,preflight_desde_epoch=1000,periodo_s=60,duracion_tanda_s=32,pid_supervisor=1,pid_vigilante_sensor=2,pid_vigilante_dc1=3,pid_vigilante_vips=4))
        self.guardar('preflight-aprobado.json',dict(estado='aprobado',tandas=3,regla=o.MODO))
        self.guardar('serie-preflight.json',dict(estado='apta_observacional',regla=o.MODO))
        self.guardar('vigilante-vips.jsonl',dict(wall_ns=1002000000000))
        for n in ('sensor','dc1'):self.escribir(n,[fila(0,equipo=n),fila(1,equipo=n),fila(2,equipo=n)])

    def guardar(self,n,d):
        (self.b/n).write_text(json.dumps(d)+'\n',encoding='utf-8')

    def escribir(self,n,xs):
        m,rs=registros(xs);p=self.b/f'vigilante-{n}.jsonl'
        p.write_text(''.join(json.dumps(x)+'\n' for x in rs),encoding='utf-8');return p

    def test_control_y_supervisor_consumen_nuevo_estado(self):
        self.assertTrue(ct.comprobar(self.b,1002,lambda p:True,True)['ok'])
        procesos={n:SimpleNamespace(poll=lambda:None) for n in ('sensor','dc1')}
        sup.vigilantes_sanos(procesos,self.b,1002)

    def test_pendiente_plazo_no_permite_arranque(self):
        p=self.escribir('sensor',[fila(0),fila(1),fila(2,60000)])
        r=ct.comprobar(self.b,1002,lambda p:True,True);self.assertFalse(r['ok'])
        r=ct.comprobar(self.b,1002,lambda p:True,False);self.assertTrue(r['ok']);self.assertFalse(r['conforme_observacional'])
        self.assertTrue(o.comprobar_archivo(p,1003.2)['ok'])
        self.assertFalse(o.comprobar_archivo(p,1003.200001)['ok'])

    def test_fallo_y_otra_ausencia_se_conservan_y_paran_vigia(self):
        self.escribir('sensor',[fila(0),fila(1),fila(2,60000,2000000)])
        (self.b/'vigilante-dc1.jsonl').unlink()
        r=ct.comprobar(self.b,1002,lambda p:True)
        self.assertEqual(r['motivo'],'exceso_observado');self.assertFalse(r['observaciones']['dc1']['ok'])
        a=SimpleNamespace(control_tiempo_dir=str(self.b),ejecucion='SINTETICO',v2ctl_remoto='/v2ctl.py',registro=str(self.b/'vigia.jsonl'))
        ordenes=[];vig=vg.Vigia(a,ejecutor=lambda c:ordenes.append(c),reloj=lambda:1002)
        with patch.object(ct,'comprobar',return_value=r):self.assertFalse(vig.control_temporal())
        self.assertTrue(vig.detenido);self.assertEqual(len(ordenes),1)
        self.assertTrue((self.b/'invalidaciones.jsonl').exists())

    def test_archivo_truncado_sustituido_ilegible(self):
        for caso in ('truncado','sustituido','ilegible'):
            with self.subTest(caso=caso):
                o._lectores.clear();p=self.escribir('sensor',[fila(0),fila(1)])
                self.assertTrue(o.comprobar_archivo(p,1001)['ok'])
                if caso=='sustituido':p.unlink();p.write_text('{}\n')
                elif caso=='truncado':p.write_text('')
                else:
                    with p.open('a') as f:f.write('{ilegible}\n')
                self.assertFalse(o.comprobar_archivo(p,1001)['ok'])

    def test_configuracion_no_finita_no_aprueba(self):
        for valor in (float('nan'),float('inf'),True):
            cfg=json.loads((self.b/'control.json').read_text(encoding='utf-8'))
            cfg['hasta_epoch']=valor;self.guardar('control.json',cfg)
            self.assertFalse(ct.comprobar(self.b,1002,lambda p:True,True)['ok'])

    def test_proceso_muerto_y_tanda_ausente(self):
        self.assertFalse(ct.comprobar(self.b,1002,lambda p:p!=2,True)['ok'])
        self.assertFalse(ct.comprobar(self.b,2041,lambda p:True)['ok'])


class VigilanteOperativo(unittest.TestCase):
    def ejecutar(self,xs,pausa=0,fallo_escritura=False):
        tiempo=[1000.0]
        class Archivo:
            def __init__(self):self.lineas=[]
            def __enter__(self):return self
            def __exit__(self,*a):return False
            def write(self,s):
                if fallo_escritura:raise OSError("disco simulado")
                self.lineas.append(json.loads(s))
            def flush(self):pass
        f=Archivo();it=iter(xs)
        def adquirir():
            x=next(it)
            if isinstance(x,Exception):raise x
            return x
        with patch.object(v,'_lector_nativo',lambda:None), patch.object(v,'muestra',side_effect=adquirir), patch.object(v.time,'time',side_effect=lambda:tiempo[0]), patch.object(v.time,'monotonic',side_effect=lambda:tiempo[0]), patch.object(v.time,'sleep',side_effect=lambda s:tiempo.__setitem__(0,tiempo[0]+s+pausa)), patch.object(Path,'open',return_value=f):
            rc=v.vigilar(1002,Path('sintetico'),regla=o.MODO,desde_epoch=1000)
        return rc,f.lineas

    def test_comando_interno_y_extraordinaria_no_reintento(self):
        rc,rs=self.ejecutar([fila(0),fila(1),fila(2,60000),fila(3)])
        self.assertEqual(rc,0);self.assertEqual(len(rs),5)
        self.assertTrue(o.auditar(rs,1000,1002,True)['ok'])

    def test_lenta_final_consecutiva_y_salto_paran(self):
        rc,rs=self.ejecutar([fila(0),fila(1),fila(2,60000),fila(3,60000)])
        self.assertEqual(rc,3);self.assertEqual(rs[-1]['resumen']['estado'],'insuficiente')
        rc,rs=self.ejecutar([fila(0),fila(1,salto=2000000)])
        self.assertEqual(rc,3);self.assertTrue(rs[-1]['resumen']['fallos'])

    def test_no_fallback_python(self):
        with patch.object(v,'_lector_nativo',None):
            with self.assertRaises(ValueError):v.vigilar(2000,Path('nunca'),regla=o.MODO)


    def test_error_adquisicion_conserva_ausencias(self):
        rc,rs=self.ejecutar([fila(0),OSError('fallo nativo')])
        self.assertEqual(rc,3);self.assertIn('error_adquisicion',rs[1]);self.assertNotIn('wall_ns',rs[1])
        self.assertFalse(rs[-1]['resumen']['ok'])

    def test_plazo_local_vencido_no_adquiere_para_buscar_aprobacion(self):
        rc,rs=self.ejecutar([fila(0)],pausa=1)
        self.assertEqual(rc,3);self.assertIn('plazo_lectura_vencido',rs[-1]['resumen']['insuficiencias'])
        self.assertEqual(rs[-1]['resumen']['lecturas'],1)

    def test_fallo_escritura_no_devuelve_exito(self):
        import io
        err=io.StringIO()
        with patch.object(v.sys,'stderr',err):
            with self.assertRaises(OSError):self.ejecutar([fila(0)],fallo_escritura=True)
        self.assertIn('registro_no_guardado',err.getvalue())


def tanda():
    from test_regla_temporal_prospectiva import tanda as base
    a,s,d=base()
    for host in (s,d):
        for i,m in enumerate(host['muestras']):
            m.update(t1_usuario_ns=10**12+i*4*10**9,t1_raw_ns=10**9+i*4*10**9)
    return a,s,d


class Consumidores(unittest.TestCase):
    def test_tanda_invalida_no_se_relaja_y_no_se_atribuye(self):
        a,s,d=tanda()
        r=regla.evaluar_tanda(a,s,d,o.MODO)
        self.assertEqual(r['estado'],'apta_observacional');self.assertFalse(r['continuidad_fisica_garantizada'])
        d['muestras'][0]['error']='respuesta invalida'
        self.assertEqual(regla.evaluar_tanda(a,s,d,o.MODO)['estado'],'indeterminado')

    def test_serie_nueva_conserva_fallo_y_cobertura_independientes(self):
        ts=[]
        for t in (1000,1060,1120):
            a,s,d=tanda()
            for bruto in (s,d):
                for i,x in enumerate(bruto['muestras']):x['mitad_local_epoch']=t+i*4
            ts.append(dict(previsto_epoch=t,auditoria=a,sensor1=s,dc1=d))
        _,sensor=registros([fila(t,b=60000 if t==30 else 200) for t in range(153)])
        _,dc=registros([fila(t,equipo='dc1') for t in range(153)])
        with patch.object(regla.serie,'cargar_validador_vips',return_value=SimpleNamespace(validar=lambda *a:{'estado':'valido'})):
            r=regla.evaluar_serie(ts,sensor,dc,[],{'a':{'eventos':[]},'b':{'eventos':[]}},1000,1120,o.MODO)
            self.assertEqual(r['estado'],'apta_observacional')
            self.assertFalse(r['continuidad_fisica_garantizada'])
            self.assertEqual(r['vigilancia_observacional']['sensor1']['lecturas_lentas'],1)
            _,sensor=registros([fila(0),fila(1,salto=2000000)])
            r=regla.evaluar_serie(ts,sensor,[],[],{'a':{'eventos':[]},'b':{'eventos':[]}},1000,1120,o.MODO)
            self.assertEqual(r['estado'],'no_apta');self.assertTrue(r['fallos'] and r['insuficiencias'])

    def test_comandos_supervisor_modo_nativo_y_margen_cierre(self):
        import ejecutar_tres_tandas_ntp as tres
        ordenes=[]
        def proceso(cmd,**kwargs):
            ordenes.append(cmd)
            return SimpleNamespace(pid=123,poll=lambda:None,wait=lambda timeout:0,terminate=lambda:None)
        with tempfile.TemporaryDirectory() as tmp:
            base=Path(tmp)/'nuevo'
            with patch.dict(sup.os.environ,{'CF_ADQUIRENTE_RELOJ':'nativo'}), patch.object(sup.time,'time',return_value=100), patch.object(sup,'capturar_instantaneas'), patch.object(sup,'verificar_scripts'), patch.object(tres,'preflight_dos_vip'), patch.object(tres,'capturar_marcadores',return_value={}), patch.object(tres,'leer_eventos',return_value={}), patch.object(tres,'verificar_eventos',return_value={'a':{'eventos':[]},'b':{'eventos':[]}}), patch.object(tres,'fuentes_vigentes'), patch.object(sup,'tanda'), patch.object(sup,'esperar'), patch.object(sup,'inicializar_vigilantes'), patch.object(sup,'verificar_serie'), patch.object(sup.subprocess,'Popen',side_effect=proceso):
                self.assertEqual(sup.ejecutar(base,1200,4800,600,'10.10.60.1','vip_mismo_reloj',o.MODO),0)
            locales=[c for c in ordenes if any('vigilar_reloj_c10.py' in x for x in c)]
            self.assertEqual(len(locales),2)
            for c in locales:
                self.assertIn(o.MODO,c);self.assertIn('nativo',c);self.assertIn('4836',c)


class ExtremosAdicionales(unittest.TestCase):
    def test_periodo_invalido_no_aprueba(self):
        _,rs=registros([fila(0),fila(1)])
        for desde,hasta in ((float('nan'),1001),(1000,float('inf')),(True,1001),(1001,1000)):
            r=o.auditar(rs,desde,hasta)
            self.assertFalse(r['ok']);self.assertIn('periodo_invalido',r['insuficiencias'])

    def test_sonda_fallo_y_ausencia_sin_clasificar_palabras(self):
        a,s,d=tanda()
        s['muestras'][1]['t1_usuario_ns']+=10**8
        d['muestras'][0]['error']='texto arbitrario'
        a['sensor1']['motivo']='sin discontinuidad'
        r=regla.evaluar_tanda(a,s,d,o.MODO)
        self.assertEqual(r['estado'],'fallo');self.assertTrue(r['fallos'] and r['insuficiencias'])
        a,s,d=tanda()
        s['muestras'][0].pop('t1_raw_ns')
        self.assertEqual(regla.evaluar_tanda(a,s,d,o.MODO)['estado'],'indeterminado')


class DNSDependencias(unittest.TestCase):
    def test_todas_las_filas_y_ambos_lados_de_lenta_se_conservan(self):
        import anotar_observacion_dns as dns
        m,rs=registros([fila(0),fila(1,60000),fila(2)])
        aristas=[r['observacion']['comparacion_entrante'] for r in rs[1:]]
        indices={h:(m.resumen(1000,1002,True),aristas) for h in ('sensor','dc1')}
        calidad={'por_transaccion':[{'transaccion_id':'uno','perfil':'P1','instantes':{
            'generador_inicio':1001,'dc1_consulta':1001,'sensor1_consulta_primera':1001,
            'dc1_respuesta':1001.5,'sensor1_respuesta_primera':1001.5}},
            {'transaccion_id':'sin_marca','perfil':'P2'}]}
        r=dns.anotar(calidad,{'bloques':[{'id':'B1','inicio_s':0,'fin_s':2}]},1000,indices)
        self.assertEqual(len(r['por_transaccion']),2)
        marca=r['por_transaccion'][0]['marcas']['dc1_consulta']
        self.assertEqual(len(marca['aristas']),2)
        self.assertEqual(marca['aristas'][0]['lecturas_insuficientes'],[1])
        self.assertEqual(r['por_transaccion'][1]['marcas']['dc1_consulta']['estado'],'indeterminada')
        indices['dc1'][0]['ok']=False
        r=dns.anotar(calidad,{'bloques':[]},1000,indices)
        self.assertEqual(r['por_transaccion'][0]['marcas']['dc1_consulta']['estado'],'indeterminada')

    def test_cierre_causal_no_afirma_continuidad_fisica(self):
        import preparar_continuidad_atribucion_c10 as p
        archivos=[]
        for h in ('sensor','dc1'):
            m,rs=registros([fila(i,equipo=h) for i in range(35)])
            rs.append(dict(tipo='cierre_observacion',protocolo=o.MODO,desde_epoch=1000,hasta_epoch=1034,resumen=m.resumen(1000,1034,True)))
            archivos.append(rs)
        with patch.object(p.serie,'cargar_validador_vips',return_value=SimpleNamespace(validar=lambda *a:{'estado':'valido'})), patch('ejecutar_tres_tandas_ntp.verificar_eventos',return_value={'a':{'eventos':[]},'b':{'eventos':[]}}):
            r=p.preparar({'regla':o.MODO,'modo':'vip_mismo_reloj','desde_epoch':1000,'hasta_epoch':1002},*archivos,[],{'a':{'eventos':[]},'b':{'eventos':[]}},[],{})
        self.assertEqual(r['estado'],'indeterminada')
        self.assertEqual(r['hasta_dc1_epoch'],1034)
        self.assertFalse(any('eje temporal' in x for x in r['motivos']))


class CierrePublico(unittest.TestCase):
    def test_consumidor_final_exige_cierre_explicito(self):
        import auditar_serie_ntp_c10 as a
        m,rs=registros([fila(0),fila(1)])
        self.assertFalse(a.continuidad_entre_tandas(rs,1000,1001,regla=o.MODO)['ok'])
        rs.append(dict(tipo='cierre_observacion',protocolo=o.MODO,desde_epoch=1000,hasta_epoch=1001,resumen=m.resumen(1000,1001,True)))
        self.assertTrue(a.continuidad_entre_tandas(rs,1000,1001,regla=o.MODO)['ok'])
