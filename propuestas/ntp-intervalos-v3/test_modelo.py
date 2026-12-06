import unittest,copy,sys
from pathlib import Path
from modelo import consulta,tanda,cadena,MODO
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'operacion'))
import ejecutar_supervision_c10 as operativo

def muestra(i=0):
 t=1000000000+i*4000000000
 return {'i':i,'inicio':[t,t,t+100],'fin':[t+400000,t+400000,t+400100], 't_ns':[t+10000,t+110000,t+120000,t+220000], 'protocolo':{'version':4,'modo':4,'leap':0,'stratum':2,'kod':False,'origen_correcto':True,'originate_correcto':True,'longitud_valida':True,'marcas_no_nulas':True,'tx_asociado':True}}
def contrato():return {'tipo':'supuesto_sintetico','fuente':'fixture algebraica; NO evidencia fisica','alcance':'consulta_y_transporte_al_ancla','raw_a_wall_num':1,'raw_a_wall_den':1,'variacion_theta_ns':1000,'transporte_ns':1000,'u_marcas_ns':[10]*4,'desde_ns':0,'hasta_ns':100000000000}
def tanda_ok():return tanda([muestra(i) for i in range(8)],[muestra(i) for i in range(8)],{'sensor':contrato(),'dc1':contrato()})
class Pruebas(unittest.TestCase):
 def test_cadena_completa_sintetica(self):
  r=cadena([tanda_ok() for _ in range(3)]);self.assertTrue(r['preflight_simulado']);self.assertFalse(r['permiso_generacion_real'])
 def test_ambigua_conservada_y_cotas_propagadas(self):
  m=muestra();m['inicio'][2]+=102215
  base=consulta(muestra(),contrato())
  a=consulta(m,contrato());self.assertGreater(a['intervalo_ns'][1]-a['intervalo_ns'][0],base['intervalo_ns'][1]-base['intervalo_ns'][0]);self.assertEqual(a['adquisicion'],'incierta');self.assertEqual(a['original'],m)
  c=contrato();c['u_marcas_ns']=[2000]*4;c['variacion_theta_ns']=2000
  b=consulta(m,c);self.assertLess(b['intervalo_ns'][0],a['intervalo_ns'][0]);self.assertGreater(b['intervalo_ns'][1],a['intervalo_ns'][1])
 def test_ambigua_sin_cota_no_se_rescata(self):
  m=muestra();m['inicio'][2]+=102215
  self.assertIn('cotas_ausentes',consulta(m)['motivos'])
 def test_exceso_manda_sobre_ausencia(self):
  m=muestra();m['fin'][1]+=100000
  r=consulta(m);self.assertIn('exceso_operativo_demostrado',r['motivos']);self.assertIn('cotas_ausentes',r['motivos'])
 def test_protocolo_con_bracket_ambiguo(self):
  for k,v in [('version',3),('modo',3),('leap',3),('stratum',0),('kod',True),('origen_correcto',False),('originate_correcto',False),('longitud_valida',False),('marcas_no_nulas',False),('tx_asociado',False)]:
   with self.subTest(k=k):
    m=muestra();m['inicio'][2]+=102215;m['protocolo'][k]=v;self.assertIn('protocolo_invalido',consulta(m,contrato())['motivos'])
 def test_evidencia_ausente(self):
  for k in ['inicio','fin','t_ns','protocolo']:
   m=muestra();del m[k];self.assertEqual(consulta(m,contrato())['estado'],'rechazada')
 def test_denominador_orden_y_duplicados(self):
  for indices in [range(7),range(9),[0,1,2,3,4,5,6,6],reversed(range(8))]:
   r=tanda([muestra(i) for i in indices],[muestra(i) for i in range(8)],{'sensor':contrato(),'dc1':contrato()});self.assertEqual(r['estado'],'detener');self.assertEqual(r['denominador_por_equipo'],8)
 def test_una_mala_detiene_serie_control_vigia_cierre(self):
  s=[muestra(i) for i in range(8)];del s[6]['protocolo']
  t=tanda(s,[muestra(i) for i in range(8)],{'sensor':contrato(),'dc1':contrato()});r=cadena([tanda_ok(),tanda_ok(),t])
  self.assertFalse(r['preflight_simulado']);self.assertEqual(r['vigia_simulado'],'detener');self.assertEqual(r['cierre_simulado'],'no_aprobada');self.assertEqual(len(t['consultas']['sensor']),8)
 def test_sin_identidad_y_presupuesto(self):
  c=contrato();c['transporte_ns']=1000000
  for identidad,ct in [(False,contrato()),(True,c)]:self.assertEqual(tanda([muestra(i) for i in range(8)],[muestra(i) for i in range(8)],{'sensor':ct,'dc1':ct},identidad)['estado'],'detener')
 def test_cota_nan_negativa_fuera_de_cobertura(self):
  for k,v in [('variacion_theta_ns',float('nan')),('variacion_theta_ns',-1),('hasta_ns',0),('tipo','real_no_revisada')]:
   c=contrato();c[k]=v;self.assertEqual(consulta(muestra(),c)['estado'],'rechazada')
 def test_bracket_amplio_toda_tanda_no_mejora(self):
  s=[muestra(i) for i in range(8)];s[6]['inicio'][2]+=102215
  t=tanda(s,[muestra(i) for i in range(8)],{'sensor':contrato(),'dc1':contrato()})
  self.assertEqual(len(t['pares']),8);self.assertGreater(t['pares'][6]['ancho_ns'],t['pares'][5]['ancho_ns']);self.assertEqual(t['estado'],'detener')
 def test_fallo_durante_no_aprueba_cierre(self):self.assertEqual(cadena([tanda_ok()]*3,True)['cierre_simulado'],'no_aprobada')
 def test_perdida_y_protocolo_en_cadena(self):
  for cambio in ['registro_nulo','bracket_sin_cotas','protocolo_y_bracket']:
   s=[muestra(i) for i in range(8)];c=contrato()
   if cambio=='registro_nulo':s[6]=None
   else:
    s[6]['inicio'][2]+=102215
    if cambio=='bracket_sin_cotas':c=None
    else:s[6]['protocolo']['originate_correcto']=False
   t=tanda(s,[muestra(i) for i in range(8)],{'sensor':c,'dc1':contrato()})
   r=cadena([tanda_ok(),tanda_ok(),t]);self.assertEqual(r['cierre_simulado'],'no_aprobada');self.assertFalse(r['permiso_generacion_real']);self.assertEqual(len(t['consultas']['sensor']),8)
 def test_modos_separados(self):
  self.assertEqual(tanda([],[],{},modo='observacion_intervalos_v2')['motivos'],['modo_no_soportado'])
  with self.assertRaises(ValueError):operativo.ejecutar(Path('NO_CREAR'),0,3600,0,'10.10.60.1','vip_mismo_reloj',MODO)
  self.assertFalse(Path('NO_CREAR').exists())
if __name__=='__main__':unittest.main(verbosity=2)
