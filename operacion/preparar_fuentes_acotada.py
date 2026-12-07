"""Preparacion privilegiada explicita, separada del intento de 240 s.

Ejecutar solo tras revisar el plan. No cambia firewall, NTP RATE ni horarios
historicos. No instala paquetes, no obtiene contrasenas ni modifica sudoers.
"""
import argparse,hashlib,json,os,subprocess,time
from pathlib import Path

FUENTES={'sensor':dict(ip='10.10.60.46',dev='ens34',vip='10.10.60.1'),
         'dc1':dict(ip='10.10.10.46',dev='ens224',vip='10.10.10.1')}
DROP=Path('/etc/systemd/timesyncd.conf.d/80-cyberflow-acotada.conf')

def run(cmd):return subprocess.run(cmd,capture_output=True,text=True,check=True,timeout=8)
def save(p,x):
    with p.open('x') as f:json.dump(x,f,indent=2)

def ejecutar(rol,accion,base):
    if os.geteuid()!=0:raise PermissionError('requiere_root_para_cambio_con_respaldo')
    base=Path(base)
    if accion=='aplicar':
        base.mkdir(parents=True,exist_ok=False)
        save(base/'antes.json',dict(rol=rol,epoch=time.time(),direcciones=json.loads(run(['ip','-j','address']).stdout)))
        if rol in FUENTES:
            s=FUENTES[rol]
            # Ausencia ARP no prueba inventario. Se exige reserva administrativa
            # previa fuera del pool DHCP, documentada y revisada por separado.
            reserva=Path('/var/lib/cyberflow-reservas')/(s['ip']+'.json')
            data=json.loads(reserva.read_text())
            if data.get('rol')!=rol or data.get('ip')!=s['ip'] or data.get('fuera_pool_dhcp') is not True:
                raise ValueError('reserva_administrativa_ausente')
            dad=run(['arping','-D','-I',s['dev'],'-c','3','-w','4',s['ip']])
            save(base/'dad.json',dict(rc=dad.returncode,stdout=dad.stdout,stderr=dad.stderr))
            run(['ip','address','add',s['ip']+'/32','dev',s['dev']])
            try:
                route=json.loads(run(['ip','-j','route','get',s['vip'],'from',s['ip']]).stdout)
                if len(route)!=1 or route[0]['dev']!=s['dev'] or route[0].get('from')!=s['ip']:
                    raise ValueError('ruta_distinta')
                save(base/'aplicado.json',dict(fuente=s,ruta=route,epoch=time.time()))
            except Exception:
                run(['ip','address','del',s['ip']+'/32','dev',s['dev']]);raise
        elif rol=='clientes':
            exists=DROP.exists();old=DROP.read_bytes() if exists else None
            save(base/'drop-anterior.json',dict(ruta=str(DROP),existia=exists,hex=old.hex() if old is not None else None,sha256=hashlib.sha256(old).hexdigest() if old is not None else None))
            text=run(['systemd-analyze','cat-config','systemd/timesyncd.conf']).stdout
            (base/'configuracion-antes.txt').write_text(text)
            DROP.parent.mkdir(exist_ok=True);DROP.write_text('[Time]\nNTP=10.10.20.1\nFallbackNTP=\n')
            save(base/'aplicado.json',dict(sha256=hashlib.sha256(DROP.read_bytes()).hexdigest(),epoch=time.time(),pendiente='verificar fuente efectiva y sincronizacion antes de cualquier intento'))
            run(['systemctl','restart','systemd-timesyncd'])
        else:raise ValueError('rol_invalido')
    elif accion=='revertir':
        before=json.loads((base/'antes.json').read_text())
        if before['rol']!=rol:raise ValueError('respaldo_de_otro_equipo')
        if rol in FUENTES:
            s=FUENTES[rol]
            if any(a.get('local')==s['ip'] for d in before['direcciones'] for a in d['addr_info']):raise ValueError('direccion_preexistente_no_borrar')
            if (base/'aplicado.json').exists():run(['ip','address','del',s['ip']+'/32','dev',s['dev']])
        else:
            b=json.loads((base/'drop-anterior.json').read_text())
            expected=json.loads((base/'aplicado.json').read_text())['sha256']
            if hashlib.sha256(DROP.read_bytes()).hexdigest()!=expected:raise ValueError('configuracion_cambiada_no_sobrescribir')
            if b['existia']:DROP.write_bytes(bytes.fromhex(b['hex']))
            else:DROP.unlink()
            run(['systemctl','restart','systemd-timesyncd'])
        save(base/'revertido.json',dict(epoch=time.time(),rol=rol))
    else:raise ValueError('accion_invalida')

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--rol',choices=['sensor','dc1','clientes'],required=True)
    p.add_argument('--accion',choices=['aplicar','revertir'],required=True);p.add_argument('--respaldo',type=Path,required=True)
    a=p.parse_args();ejecutar(a.rol,a.accion,a.respaldo)
