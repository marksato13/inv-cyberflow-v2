"""Regresiones sin red: reloj/procesos simulados, supervisor real."""
import json
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
from contextlib import ExitStack
from test_observacion_intervalos import fila, registros, o, sup, ct
import ejecutar_tres_tandas_ntp as tres

class Arranque(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.b = Path(self.tmp.name)
        self.ps = {n: SimpleNamespace(poll=lambda: None) for n in ('sensor','dc1')}
        (self.b/'control.json').write_text(json.dumps(dict(regla=o.MODO,iniciado_epoch=1000)))
        for n in self.ps: (self.b/f'vigilante-{n}.jsonl').touch()
    def escribir(self, xs):
        _, rs = registros(xs)
        for n in self.ps:
            with (self.b/f'vigilante-{n}.jsonl').open('a') as f:
                for r in rs: f.write(json.dumps(r)+'\n')
    def test_vacio_primera_segunda(self):
        sup.vigilantes_sanos(self.ps,self.b,1000,True)
        _,rs=registros([fila(0),fila(1)])
        for i in range(2):
            for n in self.ps:
                with (self.b/f'vigilante-{n}.jsonl').open('a') as f:f.write(json.dumps(rs[i])+'\n')
            sup.vigilantes_sanos(self.ps,self.b,1000+i,True)
            if i==0:
                with self.assertRaises(o.ErrorObservacion):sup.vigilantes_sanos(self.ps,self.b,1000)
                self.assertFalse(ct.comprobar(self.b,1000,lambda p:True,True)['ok'])
            else:sup.vigilantes_sanos(self.ps,self.b,1001)
    def test_plazo_sin_segunda(self):
        self.escribir([fila(0)])
        sup.vigilantes_sanos(self.ps,self.b,1002.999,True)
        with self.assertRaises(o.ErrorObservacion):sup.vigilantes_sanos(self.ps,self.b,1003,True)
    def test_segunda_no_admite_plazo_vencido(self):
        self.escribir([fila(0),fila(1)])
        with patch.object(sup.time,'time',return_value=1003):
            with self.assertRaisesRegex(RuntimeError,'plazo_inicio_vencido'):
                sup.inicializar_vigilantes(self.ps,self.b)

    def test_muerto(self):
        self.escribir([fila(0)])
        self.ps['sensor']=SimpleNamespace(poll=lambda:1)
        with self.assertRaises(o.ErrorObservacion) as cm:sup.vigilantes_sanos(self.ps,self.b,1000,True)
        self.assertEqual(cm.exception.resultados['sensor']['motivo'],'proceso_muerto')
    def test_extremo_insuficiente(self):
        self.escribir([fila(0,50001)])
        with self.assertRaises(o.ErrorObservacion) as cm:sup.vigilantes_sanos(self.ps,self.b,1000,True)
        self.assertIn('extremo_inicial_insuficiente',cm.exception.resultados['sensor']['insuficiencias'])
    def test_ilegible(self):
        (self.b/'vigilante-sensor.jsonl').write_text('{mal}\n')
        with self.assertRaises(o.ErrorObservacion):sup.vigilantes_sanos(self.ps,self.b,1000,True)
    def test_fallo_e_insuficiencia_simultaneos(self):
        self.escribir([fila(0,50001),fila(1,salto=2000000)])
        with self.assertRaises(o.ErrorObservacion) as cm:sup.vigilantes_sanos(self.ps,self.b,1001,True)
        r=cm.exception.resultados['sensor']
        self.assertEqual(r['estado'],'fallo')
        self.assertTrue(r['fallos'] and r['insuficiencias'])
    def test_tanda_bloqueada(self):
        self.escribir([fila(0)])
        with patch.object(sup.time,'time',return_value=1000), patch.object(sup.subprocess,'Popen') as pop:
            with self.assertRaises(o.ErrorObservacion):sup.tanda(self.b,1005,self.ps,'10.10.60.1',regla=o.MODO)
            pop.assert_not_called()

    def test_ejecutar_desde_arranque_hasta_fallo_sin_sondas(self):
        # Se usa ejecutar, tanda, esperar y vigilantes_sanos reales. El fallo
        # posterior a la segunda fila prueba que se supero la primera.
        base=self.b/'operativo'; reloj=[1000.0]; ps=[]; escritos=[0]
        _,rs=registros([fila(0),fila(1)])
        def pop(cmd,**kw):
            p=SimpleNamespace(pid=123+len(ps),returncode=None,poll=lambda:None)
            p.terminate=lambda:setattr(p,'returncode',-15)
            ps.append(p);return p
        def dormir(s):
            reloj[0]+=s
            if reloj[0]>=1002:raise RuntimeError('fin_tecnico_simulado')
            cantidad=1 if reloj[0]<1001 else 2
            while escritos[0]<cantidad:
                for n in ('sensor','dc1'):
                    with (base/f'vigilante-{n}.jsonl').open('a') as f:f.write(json.dumps(rs[escritos[0]])+'\n')
                escritos[0]+=1
            (base/'vigilante-vips.jsonl').write_text(json.dumps({'wall_ns':int(reloj[0]*1e9)})+'\n')
        with ExitStack() as st:
            st.enter_context(patch.dict(sup.os.environ,{'CF_ADQUIRENTE_RELOJ':'nativo'}))
            st.enter_context(patch.object(sup.time,'time',side_effect=lambda:reloj[0]))
            st.enter_context(patch.object(sup.time,'sleep',side_effect=dormir))
            st.enter_context(patch.object(sup.subprocess,'Popen',side_effect=pop))
            for obj,n in ((sup,'capturar_instantaneas'),(sup,'verificar_scripts'),(tres,'preflight_dos_vip'),(tres,'capturar_marcadores')):
                st.enter_context(patch.object(obj,n,return_value={}))
            self.assertEqual(sup.ejecutar(base,1800,5400,1200,'10.10.60.1','vip_mismo_reloj',o.MODO),3)
        self.assertEqual(escritos[0],2)
        self.assertEqual(json.loads((base/'fallo.json').read_text())['detalle'],'fin_tecnico_simulado')
        self.assertEqual(len(ps),3)
        self.assertTrue(all(p.returncode==-15 for p in ps))
        self.assertFalse((base/'preflight-aprobado.json').exists())
        self.assertFalse(list(base.glob('tanda-*')))
