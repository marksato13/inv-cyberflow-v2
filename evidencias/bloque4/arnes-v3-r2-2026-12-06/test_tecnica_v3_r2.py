import unittest
from tecnica_v3_r2 import ciclo_tecnico

class Arnes(unittest.TestCase):
    def escenario(self,listo_en=174,validacion=1,parada=15,salto_sleep=0,error=False,parada_ok=True):
        t=[0.];calls=[]
        def listo():
            if error:raise RuntimeError('fallo supervisor')
            return t[0]>=listo_en
        def validar():t[0]+=validacion;calls.append('validar');return {'ok':True}
        def parar():t[0]+=parada;calls.append('parar');return {'ok':parada_ok}
        def dormir(dt):t[0]+=dt+salto_sleep
        r=ciclo_tecnico(listo,validar,parar,lambda:t[0],dormir)
        self.assertEqual(calls.count('parar'),1)
        return r,calls
    def test_fin_en_cuanto_listo_incluye_parada(self):
        r,c=self.escenario();self.assertTrue(r['aprobada']);self.assertLess(r['duracion_total_monotonic_s'],200)
    def test_sin_preflight_no_valida_ni_reintenta(self):
        r,c=self.escenario(listo_en=300);self.assertFalse(r['aprobada']);self.assertNotIn('validar',c)
    def test_planificador_rebasa_maximo_no_aprueba(self):
        r,c=self.escenario(salto_sleep=241);self.assertFalse(r['aprobada']);self.assertNotIn('validar',c)
    def test_validacion_lenta_no_aprueba(self):
        r,c=self.escenario(validacion=70);self.assertFalse(r['aprobada'])
    def test_parada_lenta_no_aprueba(self):
        r,c=self.escenario(parada=70);self.assertFalse(r['aprobada']);self.assertIn('error_limite',r)
    def test_fallo_supervisor_para_una_vez(self):
        r,c=self.escenario(error=True);self.assertFalse(r['aprobada']);self.assertEqual(c,['parar'])
    def test_fallo_parada_no_aprueba(self):
        r,c=self.escenario(parada_ok=False);self.assertFalse(r['aprobada'])
    def test_limite_inclusivo(self):
        for duration,expected in [(240,True),(240.000001,False),(240.2344005,False)]:
            t=[0.]
            def parar():t[0]=duration;return {'ok':True}
            r=ciclo_tecnico(lambda:True,lambda:{},parar,lambda:t[0],lambda x:None)
            self.assertEqual(r['aprobada'],expected)
    def test_error_en_parada_no_se_oculta(self):
        def parar():raise RuntimeError('parada fallida')
        r=ciclo_tecnico(lambda:True,lambda:{},parar,lambda:0,lambda x:None)
        self.assertFalse(r['aprobada']);self.assertIn('error_parada',r)
if __name__=='__main__':unittest.main(verbosity=2)
