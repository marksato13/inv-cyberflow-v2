"""60 anclas DNS identificadas de la hora integrada (D+30, D+90, ..., D+3570).

Salen de 10.10.20.20 (gestion de Clientes), fuera de la poblacion P1-P6: el registro DNS
de DC1, la conciliacion, la extraccion y la cobertura de perfiles no las ven ni las cuentan.
No son transacciones espontaneas. Cada ancla es independiente: un error se conserva y no
oculta ni impide las siguientes; el cierre las evalua todas con el denominador fijo de 60.
"""
import argparse
import datetime
import json
import os
import socket
import struct
import sys
import time
from pathlib import Path

from calendario_hora import DNS, TARDANZA_DNS, ORIGEN_ANCLAS, DURACION
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'generador'))
from transacciones import _registros_a  # noqa: E402

SERVIDOR = ('10.10.10.20', 53)
NOMBRE = 'portal.cf-v2.lab'
ESPERADA = '10.10.30.10'


def utc(t):
    return datetime.datetime.fromtimestamp(t, datetime.timezone.utc).isoformat()


def consulta(i, nombre=NOMBRE):
    tid = 45000 + i
    question = b''.join(bytes([len(x)]) + x.encode('ascii') for x in nombre.split('.')) + b'\0' + struct.pack('!HH', 1, 1)
    return tid, struct.pack('!HHHHHH', tid, 0x100, 1, 0, 0, 0) + question


def esperar(epoch, wall=time.time, dormir=time.sleep):
    while True:
        w = wall()
        if w >= epoch:
            return w
        dormir(min(.01, epoch - w))


def ejecutar(desde, ejecucion, registro, wall=time.time, dormir=time.sleep, fabrica=None, emitir=None):
    fabrica = fabrica or socket.socket; filas = []
    with Path(registro).open('x', encoding='utf-8') as out:
        for i, offset in enumerate(DNS):
            previsto = desde + offset
            r = dict(transaccion_id=f'{ejecucion}-ANCLA-{i:03}', ejecucion_id=ejecucion,
                     perfil='ANCLA_DIAGNOSTICA', accion='dns', protocolo='dns', clase='ok',
                     origen_ip=ORIGEN_ANCLAS, destino_ip=SERVIDOR[0], destino_puerto=53,
                     dns_nombre=NOMBRE, previsto_epoch=previsto, timeout=False)
            try:
                if wall() > previsto + TARDANZA_DNS:
                    raise TimeoutError('slot_perdido_sin_recuperacion')
                r['despacho_epoch'] = esperar(previsto, wall, dormir)
                r['inicio_utc'] = utc(wall())
                with fabrica(socket.AF_INET, socket.SOCK_DGRAM) as s:
                    s.settimeout(.8); s.bind((ORIGEN_ANCLAS, 0)); r['origen_puerto'] = s.getsockname()[1]
                    tid, p = consulta(i); r.update(dns_id=tid, consulta_hex=p.hex(), bytes_enviados=len(p))
                    if r['despacho_epoch'] - previsto > TARDANZA_DNS:
                        raise TimeoutError('despacho_tardio')
                    if s.sendto(p, SERVIDOR) != len(p):
                        raise ValueError('envio_incompleto')
                    q, peer = s.recvfrom(4096)
                    r.update(respuesta_hex=q.hex(), bytes_recibidos=len(q), origen_respuesta=list(peer))
                    rid, flags, qd, an, _, _ = struct.unpack('!HHHHHH', q[:12])
                    ips, ttl = _registros_a(q, qd, an)
                    r.update(dns_id_coincide=rid == tid, dns_rcode=flags & 15, dns_respuestas=ips, dns_ttl=ttl)
                    if (tuple(peer) != SERVIDOR or rid != tid or flags & 0x8000 == 0 or flags & 0x200 or flags & 15
                            or qd != 1 or q[12:len(p)] != p[12:] or ESPERADA not in ips):
                        raise ValueError('respuesta_dns_invalida')
            except (OSError, ValueError, RuntimeError, struct.error, IndexError) as exc:
                r['error'] = str(exc); r['timeout'] = isinstance(exc, (TimeoutError, socket.timeout))
            r.setdefault('inicio_utc', utc(wall())); r['fin_utc'] = utc(wall())
            filas.append(r); out.write(json.dumps(r) + '\n'); out.flush(); os.fsync(out.fileno())
            if emitir:
                emitir(r)
    errores = [r['transaccion_id'] for r in filas if 'error' in r]
    return dict(previstas=len(DNS), filas=len(filas), errores=errores,
                ok=len(filas) == len(DNS) and not errores, fin_previsto=desde + DURACION)


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--desde', type=float, required=True); p.add_argument('--ejecucion', required=True)
    p.add_argument('--registro', required=True)
    a = p.parse_args()
    if time.time() > a.desde + DNS[0] - 5:
        raise SystemExit('anclas_tarde_no_iniciar')
    r = ejecutar(a.desde, a.ejecucion, a.registro, emitir=lambda x: print(json.dumps(dict(tipo='ancla', fila=x)), flush=True))
    print(json.dumps(dict(tipo='final', resultado=r)), flush=True)
    return 0 if r['ok'] else 3


if __name__ == '__main__':
    raise SystemExit(main())
