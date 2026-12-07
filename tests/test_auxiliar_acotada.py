"""Pruebas del auxiliar privilegiado sin captura, root ni red."""
import sys,unittest,tempfile,json
from pathlib import Path
from unittest.mock import patch,Mock
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'operacion'))
import cf_captura_acotada as h

class Auxiliar(unittest.TestCase):
    def test_vigilante_local_arranca_y_para_sin_ssh(self):
        import comprobacion_acotada as a
        import preflight_acotada as pf
        import time
        with tempfile.TemporaryDirectory() as td:
            plan={'trabajadores':{'vigilante-vips':dict(host='localhost',script='/candidato/trabajador.py',plan='/candidato/plan.json')}}
            ps=a.Procesos(Path(td),plan);p=Mock();p.poll.return_value=0
            with patch.object(a.subprocess,'Popen',return_value=p) as pop:
                ps.iniciar('vigilante-vips');self.assertEqual(pop.call_args.args[0][0],'python3')
            with patch.object(a.subprocess,'run',return_value=Mock(returncode=0,stdout='',stderr='')) as run:
                self.assertTrue(ps.parar(time.monotonic()+5)['ok']);self.assertEqual(run.call_args.args[0][0],'python3')
                pf.ssh('localhost','true');self.assertEqual(run.call_args.args[0],['sh','-c','true'])
    def test_filtro_interfaz_salida_y_limite_fijos(self):
        c=h.comando(192)
        self.assertEqual(c[-1],h.FILTER)
        self.assertEqual(c[c.index('-i')+1],'ens37')
        self.assertEqual(c[c.index('-w')+1],'-')
        self.assertIn('--kill-after=2',c)
        for x in ('nan','inf','-1','0','192.0001','2; id'):
            with self.subTest(x=x),self.assertRaises(ValueError):h.duracion(x)
    def test_argumentos_no_permiten_comandos_o_rutas(self):
        with patch.object(h.os,'geteuid',return_value=0,create=True):
            for args in ([],['capturar','2','/etc/passwd'],['sh'],['parar','123']):
                with self.subTest(args=args),self.assertRaises(ValueError):h.main(args)
    def test_no_senaliza_pid_reutilizado(self):
        with tempfile.TemporaryDirectory() as td:
            p=Path(td);(p/'proceso.json').write_text(json.dumps(dict(pid=123,ticks='antes')))
            with patch.object(h,'STATE',p),patch.object(h,'ticks',return_value='otro'),patch.object(h.os,'killpg',create=True) as kill:
                with self.assertRaises(RuntimeError):h.parar()
                kill.assert_not_called()
    def test_intento_consumido_bloquea_preflight(self):
        with tempfile.TemporaryDirectory() as td:
            p=Path(td);(p/'intento.json').write_text('{}')
            with patch.object(h,'STATE',p),patch.object(h.os,'geteuid',return_value=0,create=True),patch.object(h.Path,'exists',return_value=True),patch.object(h.subprocess,'run') as run:
                with self.assertRaises(RuntimeError):h.main(['comprobar'])
                run.assert_not_called()
if __name__=='__main__':unittest.main()
