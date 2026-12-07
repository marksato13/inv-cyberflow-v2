"""32 transacciones diagnosticas identificadas; no ejecuta perfiles."""
import argparse,datetime,json,socket,struct,sys
from pathlib import Path
from calendario_acotado import Reloj,DNS
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'generador'))
from transacciones import _registros_a

def utc(t):return datetime.datetime.fromtimestamp(t,datetime.timezone.utc).isoformat()

def consulta(s, i, nombre='portal.cf-v2.lab'):
    tid=44000+i
    question=b''.join(bytes([len(x)])+x.encode('ascii') for x in nombre.split('.'))+b'\0'+struct.pack('!HH',1,1)
    return tid,struct.pack('!HHHHHH',tid,0x100,1,0,0,0)+question

def ejecutar(t0,ejecucion,origen,registro,reloj=None,fabrica=None,emitir=None):
    reloj=reloj or Reloj();fabrica=fabrica or socket.socket;filas=[]
    with Path(registro).open('x',encoding='utf-8') as out:
        for i,offset in enumerate(DNS):
            r=dict(transaccion_id=f'{ejecucion}-ANCLA-{i:03}',ejecucion_id=ejecucion,
                   perfil='ANCLA_DIAGNOSTICA',accion='dns',protocolo='dns',
                   clase='ok',origen_ip=origen,destino_ip='10.10.10.20',destino_puerto=53,
                   dns_nombre='portal.cf-v2.lab',previsto_epoch=t0+offset,timeout=False)
            try:
                r['despacho_epoch']=reloj.esperar(t0+offset,t0+176)
                r['inicio_utc']=utc(reloj.wall())
                with fabrica(socket.AF_INET,socket.SOCK_DGRAM) as s:
                    s.settimeout(.8);s.bind((origen,0));r['origen_puerto']=s.getsockname()[1]
                    tid,p=consulta(s,i);r.update(dns_id=tid,consulta_hex=p.hex(),bytes_enviados=len(p))
                    if s.sendto(p,('10.10.10.20',53))!=len(p):raise ValueError('envio_incompleto')
                    q,peer=s.recvfrom(4096);r.update(respuesta_hex=q.hex(),bytes_recibidos=len(q),origen_respuesta=list(peer))
                    rid,flags,qd,an,_,_=struct.unpack('!HHHHHH',q[:12])
                    ips,ttl=_registros_a(q,qd,an)
                    r.update(dns_id_coincide=rid==tid,dns_rcode=flags&15,dns_respuestas=ips,dns_ttl=ttl)
                    if peer!=('10.10.10.20',53) or rid!=tid or flags&0x8000==0 or flags&0x200 or flags&15 or qd!=1 or q[12:len(p)]!=p[12:] or '10.10.30.10' not in ips:
                        raise ValueError('respuesta_dns_invalida')
            except (OSError,ValueError,RuntimeError,struct.error,IndexError) as exc:
                r['error']=str(exc);r['timeout']=isinstance(exc,TimeoutError)
            r.setdefault('inicio_utc',utc(reloj.wall()));r['fin_utc']=utc(reloj.wall())
            filas.append(r);out.write(json.dumps(r)+'\n');out.flush()
            if emitir:emitir(r)
            if 'error' in r:break
    return dict(previstas=32,filas=len(filas),ok=len(filas)==32 and not any('error' in r for r in filas))

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--t0',type=float,required=True);p.add_argument('--ejecucion',required=True)
    p.add_argument('--origen',required=True);p.add_argument('--registro',required=True);a=p.parse_args()
    r=ejecutar(a.t0,a.ejecucion,a.origen,a.registro);print(json.dumps(r),flush=True);raise SystemExit(0 if r['ok'] else 3)
