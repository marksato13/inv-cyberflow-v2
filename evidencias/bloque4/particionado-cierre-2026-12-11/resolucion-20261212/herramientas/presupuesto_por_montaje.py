"""Presupuesto por montaje: conserva v5; cuota SQL medida aparte; no autoriza captura."""
import argparse,json,math
from pathlib import Path
def calcular(v5,libres,sql=None,drenaje=None):
 partes=v5['equipos']['sensor1']['escenarios']['pico_sostenido']['partes_bytes']
 sensor_base=sum(partes.values())
 bastion=v5['equipos']['bastion']['escenarios']['pico_sostenido']['partes_bytes']
 reserva_sensor=max(v5['equipos']['sensor1']['reserva_bytes'],math.ceil(libres['sensor1']/5))
 # Otros de v5 se ubican conservadoramente en raiz, no se duplican en datos.
 datos=sum(v for k,v in bastion.items() if k!='otros')
 root=bastion['otros']
 out={}
 for name,base,reserva in [('sensor1',sensor_base,reserva_sensor),('bastion-datos',datos,max(v5['equipos']['bastion']['reserva_bytes'],(libres['bastion-datos']+4)//5)),('bastion-raiz',root,max((3318366208+4)//5,(libres['bastion-raiz']+4)//5))]:
  extra=(sql or 0)+(drenaje or 0) if name=='sensor1' else 0
  requerido=base+extra+reserva;deficit=max(0,requerido-libres[name])
  # Si la reserva vuelve a calcularse al ampliar, res=max(historica,.2*(libre+X)).
  piso_historico=reserva
  ampliacion=max(0,base+extra+piso_historico-libres[name],((base+extra)*5+3)//4-libres[name])
  out[name]=dict(libre=libres[name],reserva=reserva,base=base,sql=sql if name=='sensor1' else 0,drenaje=drenaje if name=='sensor1' else 0,deficit_minimo_sin_provisiones_pendientes=deficit,ampliacion_libre_minima_bytes=ampliacion)
 return dict(version=8,decision='bloqueado',montajes=out,partidas_sensor_v5=partes,partidas_bastion_v5=bastion,sql_pendiente=sql is None,drenaje_pendiente=drenaje is None,nota='No sumar suplemento provisional v6 de134200352 ni antigua cota1GiB ademas de la nueva cuota. La imagen preasignada se paga una vez al montaje anfitrion; sus bloques internos no se cuentan otra vez. Se conservan todos los artefactos previos ya reflejados en libre.')
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--v5',type=Path,required=True);p.add_argument('--libres',type=Path,required=True);p.add_argument('--sql',type=int);p.add_argument('--drenaje',type=int);a=p.parse_args()
 print(json.dumps(calcular(json.loads(a.v5.read_text()),json.loads(a.libres.read_text()),a.sql,a.drenaje),indent=2))
