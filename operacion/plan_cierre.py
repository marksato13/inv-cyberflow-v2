"""Valida el contrato de cuota agregada usado por el cierre; no monta ni amplía discos."""
import argparse,hashlib,json,os,shlex
from pathlib import Path

def contrato(plan):
 if "c13" in plan or plan.get("autoriza_captura") is True:
  if __package__:from . import fases_v2
  else:import fases_v2
  fases_v2.contrato(plan,fases_v2.PROGRAMA)
 c=plan['cierre']
 for k in ('raiz','imagen','montaje_reserva'):
  p=Path(c[k])
  if not p.is_absolute() or '..' in p.parts:raise ValueError('ruta_cierre_invalida')
 if c['cuota_agregada_fs'] is not True or c['concurrencia']!=1 or c['plazo_s']!=1800 or c['ram_kib']!=4000000:
  raise ValueError('limites_cierre_incompatibles')
 for k in ('cuota_bytes','imagen_bytes','reserva_bytes'):
  if type(c[k]) is not int or c[k]<=0:raise ValueError('cota_invalida')
 if c['cuota_bytes']>c['imagen_bytes']:raise ValueError('cuota_no_financiada_por_imagen')
 return c

def comprobar(c):
 root=Path(c['raiz']);image=Path(c['imagen']);back=Path(c['montaje_reserva'])
 if not os.path.ismount(root):raise ValueError('cuota_fs_no_montada')
 st=os.statvfs(root)
 if st.f_blocks*st.f_frsize>c['cuota_bytes']:raise ValueError('fs_excede_cuota')
 if c.get("minimo_util_bytes") is not None and st.f_bavail*st.f_frsize < c["minimo_util_bytes"]:
  raise ValueError('cuota_util_insuficiente')
 if root.stat().st_dev==back.stat().st_dev:raise ValueError('cuota_no_aislada')
 dev=root.stat().st_dev
 fuente=Path('/sys/dev/block')/(str(os.major(dev))+':'+str(os.minor(dev)))/'loop/backing_file'
 if not fuente.is_file() or Path('/'+fuente.read_text().strip().lstrip('/')).resolve()!=image.resolve():
  raise ValueError('montaje_no_corresponde_imagen_financiada')
 s=image.stat()
 if c.get("minimo_util_bytes") is not None:
  if s.st_blocks*512>4294971392 or image.is_symlink() or root.is_symlink():
   raise ValueError('coste_o_ruta_no_admitida')
  if root.stat().st_uid!=os.geteuid() or root.stat().st_mode & 0o777!=0o700:
   raise ValueError('propietario_o_modo_incorrecto')
  if not os.access(root,os.W_OK|os.X_OK):
   raise ValueError('cuota_no_escribible')
 if s.st_dev!=back.stat().st_dev or s.st_size!=c['imagen_bytes'] or s.st_blocks*512<s.st_size:
  raise ValueError('imagen_no_preasignada')
 if os.statvfs(back).f_bavail*os.statvfs(back).f_frsize<c['reserva_bytes']:
  raise ValueError('reserva_no_financiada')
 return c

def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('plan',type=Path);p.add_argument('--sha256',required=True);p.add_argument('--comprobar-montaje',action='store_true');p.add_argument('--shell',action='store_true');a=p.parse_args()
 raw=a.plan.read_bytes()
 if hashlib.sha256(raw).hexdigest()!=a.sha256:raise ValueError('plan_cambiado')
 c=contrato(json.loads(raw))
 if a.comprobar_montaje:comprobar(c)
 if a.shell:
  print('TEMP_CIERRE='+shlex.quote(c['raiz']))
  print('CUOTA_CIERRE='+str(c['cuota_bytes']))
  print('RESERVA_CIERRE='+str(c['reserva_bytes']))
  print('MONTAJE_RESERVA='+shlex.quote(c['montaje_reserva']))
 else:print(json.dumps(c,sort_keys=True))
if __name__=='__main__':main()
