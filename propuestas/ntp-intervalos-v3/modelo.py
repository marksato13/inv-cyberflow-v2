"""Prototipo OFFLINE; no importado por operacion; no concede permiso real."""
from copy import deepcopy
MODO='ntp_intervalos_v3_propuesta'

def entero(x):return type(x) is int

def consulta(m, contrato=None):
 if not isinstance(m,dict):return {'original':deepcopy(m),'estado':'rechazada','motivos':['evidencia_ilegible:registro_no_objeto'],'intervalo_ns':None}
 r={'indice':m.get('i'),'original':deepcopy(m),'estado':'rechazada','motivos':[], 'intervalo_ns':None}
 try:
  a,b=m['inicio'],m['fin']
  if len(a)!=3 or len(b)!=3 or not all(entero(x) for x in a+b) or a[0]<0 or b[0]<0 or a[2]<a[0] or b[2]<b[0]:raise ValueError('triple_invalido')
  lo,hi,w=b[0]-a[2],b[2]-a[0],b[1]-a[1]
  residual=[w-hi,w-lo]
  r.update(brackets_ns=[a[2]-a[0],b[2]-b[0]],raw_ns=[lo,hi],residual_ns=residual)
  if lo<=0: r['motivos'].append('raw_no_creciente')
  if residual[0]>50000 or residual[1]<-50000:r['motivos'].append('exceso_operativo_demostrado')
  r['adquisicion']='incierta' if max(r['brackets_ns'])>50000 or residual[0]<-50000 or residual[1]>50000 else 'compatible_observacional'
  # La validacion de protocolo no puede quedar detras de una excepcion de bracket.
  q=m['protocolo']
  if q['version']!=4 or q['modo']!=4 or q['leap']==3 or type(q['stratum']) is not int or not 1<=q['stratum']<=15 or q['kod'] or not q['origen_correcto'] or not q['originate_correcto'] or not q['longitud_valida'] or not q['marcas_no_nulas'] or not q['tx_asociado']:
   r['motivos'].append('protocolo_invalido')
  stamps=m['t_ns']
  if len(stamps)!=4 or not all(entero(x) for x in stamps):raise ValueError('marcas_ausentes')
  t1,t2,t3,t4=stamps
  if not a[1]<=t1<=t4<=b[1] or t3<t2:r['motivos'].append('orden_invalido')
  if contrato is None:r['motivos'].append('cotas_ausentes')
  else:
   if contrato.get('tipo')!='supuesto_sintetico' or not contrato.get('fuente') or contrato.get('alcance')!='consulta_y_transporte_al_ancla':r['motivos'].append('fundamento_no_revisado')
   vals=[contrato.get(k) for k in ('variacion_theta_ns','transporte_ns')]+contrato.get('u_marcas_ns',[])
   if len(vals)!=6 or not all(entero(x) and x>=0 for x in vals):raise ValueError('cotas_invalidas')
   if not all(entero(contrato.get(k)) and contrato[k]>0 for k in ('raw_a_wall_num','raw_a_wall_den')):raise ValueError('conversion_raw_sin_cota')
   if not contrato['desde_ns']<=a[1]<=b[1]<=contrato['hasta_ns']:r['motivos'].append('cota_fuera_de_cobertura')
  if r['motivos']:return r
  u1,u2,u3,u4=contrato['u_marcas_ns'];e=contrato['variacion_theta_ns'];z=contrato['transporte_ns']
  num,den=contrato['raw_a_wall_num'],contrato['raw_a_wall_den']
  ba,bb=[(x*num+den-1)//den for x in r['brackets_ns']]
  u1+=ba;u4+=bb
  r['incertidumbre_bracket_propagada_ns']=[ba,bb]
  # theta=referencia-local, referido a TX y luego transportado al ancla.
  L=t3-u3-(t4+u4)-e-z;U=t2+u2-(t1-u1)+z
  if L>U:r['motivos'].append('intervalo_incompatible');return r
  r.update(estado='utilizable_condicional_sintetica',intervalo_ns=[L,U],contrato=deepcopy(contrato))
 except (KeyError,TypeError,ValueError,IndexError) as e:r['motivos'].append('evidencia_ilegible:'+str(e))
 return r

def tanda(s,d,contratos,identidad=True,modo=MODO):
 result={'modo':modo,'estado':'detener','denominador_por_equipo':8,'consultas':{},'pares':[],'motivos':[]}
 if modo!=MODO:result['motivos'].append('modo_no_soportado');return result
 for nombre,filas in [('sensor',s),('dc1',d)]:
  if not isinstance(filas,list):filas=[]
  result['consultas'][nombre]=[consulta(x,contratos.get(nombre)) for x in filas]
  if len(filas)!=8 or [x.get('i') if isinstance(x,dict) else None for x in filas]!=list(range(8)):result['motivos'].append(nombre+':denominador_o_orden')
  if any(x['estado']!='utilizable_condicional_sintetica' for x in result['consultas'][nombre]):result['motivos'].append(nombre+':consulta_no_utilizable')
 if not identidad:result['motivos'].append('identidad_ausente_o_distinta')
 if result['motivos']:return result
 for a,b in zip(result['consultas']['sensor'],result['consultas']['dc1']):
  L=a['intervalo_ns'][0]-b['intervalo_ns'][1];U=a['intervalo_ns'][1]-b['intervalo_ns'][0]
  result['pares'].append({'i':a['indice'],'intervalo_dc1_menos_sensor_ns':[L,U],'ancho_ns':U-L})
  # Presupuesto diagnostico preexistente 0.25 ms (semiancho), estricto.
  if U-L>=500000:result['motivos'].append('presupuesto_025ms')
 result['estado']='detener' if result['motivos'] else 'apta_condicional_sintetica'
 return result

def cadena(tandas,fallo_durante=False):
 # Simulacion de contrato consulta->tanda->serie->control->vigia->cierre.
 # No sustituye ejecutar_supervision_c10 ni puede habilitar el lanzador real.
 apta=len(tandas)==3 and all(t.get('modo')==MODO and t.get('estado')=='apta_condicional_sintetica' for t in tandas)
 return {'serie': 'apta_sintetica' if apta else 'detener','preflight_simulado':apta,'permiso_generacion_real':False,'vigia_simulado':'detener' if not apta or fallo_durante else 'vigilar','cierre_simulado':'no_aprobada' if not apta or fallo_durante else 'condicionado_sintetico','dictamen_historico':'no_modificado','tandas':deepcopy(tandas)}
