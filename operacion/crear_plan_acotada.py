"""Congela plan UTC antes del preflight; no despliega ni inicia la prueba."""
import argparse,hashlib,json,re
from pathlib import Path
from calendario_acotado import TIPO,REGLA,NTP,DNS,validar
from preparar_fuentes_acotada import FUENTES
from trabajador_acotada import AUXILIAR_SENSOR,AUXILIAR_FUENTE

def crear(base,t0):
    if not re.fullmatch(r'[A-Za-z0-9_-]+',base.name):raise ValueError('id_invalido')
    if (base/'plan.json').exists() or (base/'intento.lock').exists():raise ValueError('plan_o_intento_existente')
    base.mkdir(parents=True,exist_ok=True);op=Path(__file__).parent
    homes={'sensor1':'/home/m4rk','dcadmin@10.10.10.20':'/home/dcadmin','clientes':'/home/adminclientes','localhost':'/home/gadmin'}
    roles={'vigilante-sensor':'sensor1','vigilante-dc1':'dcadmin@10.10.10.20','vigilante-vips':'localhost',
           'ntp_sensor':'sensor1','ntp_dc1':'dcadmin@10.10.10.20','dns':'clientes','captura_sensor':'sensor1','captura_dc1':'dcadmin@10.10.10.20'}
    workers={}
    for role,host in roles.items():
        remote=Path(homes[host])/'cyberflow-v2/revisiones'/base.name
        workers[role]=dict(host=host,script=str(remote/'operacion/trabajador_acotada.py'),plan=str(remote/'plan.json'))
    names=['integridad_captura.py','calendario_acotado.py','sonda_absoluta.py','anclas_dns_acotada.py','trabajador_acotada.py',
           'sondar_ntp_kernel.py','diagnostico_ntp.py','adquirir_reloj.py','libcf_reloj.so','vigilar_reloj_c10.py','observacion_intervalos.py','validar_reloj_vips.py']
    plan=dict(tipo=TIPO,regla=REGLA,maximo_s=240,captura_s=[8,200],ntp_s=list(NTP),dns_s=list(DNS),
              fin_tanda_s=168,cierre_s=210,tardanza_max_s=.05,reintentos=0,perfiles=False,continuar_hora=False,
              t0=t0,ejecucion=base.name,fuentes=FUENTES,interfaces_captura=dict(sensor='ens37',dc1='ens224'),
              trabajadores=workers,nat_revisado_sha256='d1b867d70647dc6abac2cfbe208e1d5c5c4111ee2e943cd29e7b07bec7122efe',
              respaldos={r:'/var/lib/cyberflow-respaldos/'+base.name+'-'+r for r in FUENTES},
              hashes={n:hashlib.sha256((op/n).read_bytes()).hexdigest() for n in names},
              auxiliar_sensor=dict(ruta=AUXILIAR_SENSOR,sha256=hashlib.sha256((op/AUXILIAR_FUENTE).read_bytes()).hexdigest()))
    validar(plan)
    with (base/'plan.json').open('x') as f:json.dump(plan,f,indent=2)
    return plan
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('directorio',type=Path);p.add_argument('--t0',type=float,required=True);a=p.parse_args()
    print(json.dumps(crear(a.directorio,a.t0),indent=2))
