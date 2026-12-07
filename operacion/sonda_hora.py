"""Tanda NTP de la hora integrada: origen ligado, slots absolutos (+0..+112 cada 16 s).

Misma adquisicion que sonda_absoluta.py (validada en ACOTADA-R3): socket ligado a la fuente
diagnostica, asociacion TX por peticion completa (sondar_ntp_kernel, modo
diagnostico_adquisicion_v3), cada fila conservada con fsync. Tras el primer error, RATE
incluido, no se envia nada mas en la tanda: los slots restantes quedan no adquiridos.
"""
import argparse
import json
import os
import socket
from pathlib import Path

import sondar_ntp_kernel as kernel
from calendario_acotado import Reloj
from calendario_hora import NTP, AUDITORIA_DESDE, REGLA


def medir(host, origen, t0, registro, reloj=None, fabrica=None, emitir=None):
    reloj = reloj or Reloj(); fabrica = fabrica or socket.socket
    ip = socket.gethostbyname(host); filas = []
    with Path(registro).open('x', encoding='utf-8') as out:
        def conservar(fila):
            filas.append(fila); out.write(json.dumps(fila) + '\n'); out.flush(); os.fsync(out.fileno())
            if emitir:
                emitir(fila)
        with fabrica(socket.AF_INET, socket.SOCK_DGRAM) as s:
            s.bind((origen, 0)); s.settimeout(.8)
            s.setsockopt(socket.SOL_SOCKET, kernel.SO_TIMESTAMPING,
                         kernel.TX_SCHED | kernel.RX_SOFTWARE | kernel.SOFTWARE)
            if s.getsockname()[0] != origen:
                raise RuntimeError('origen_no_ligado')
            for i, offset in enumerate(NTP):
                fila = dict(i=i, previsto_epoch=t0 + offset, origen_solicitado=origen,
                            origen_socket=list(s.getsockname()), regla=REGLA)
                try:
                    fila['despacho_epoch'] = reloj.esperar(t0 + offset, t0 + AUDITORIA_DESDE)
                    fila.update(kernel.una(s, ip, i, regla=REGLA))
                except Exception as exc:
                    fila.update(getattr(exc, 'evidencia', {})); fila['error'] = str(exc)
                    fila.setdefault('error_tipo', type(exc).__name__)
                fila['fin_epoch'] = reloj.wall(); conservar(fila)
                if 'error' in fila:
                    for j in range(i + 1, len(NTP)):
                        conservar(dict(i=j, previsto_epoch=t0 + NTP[j], regla=REGLA,
                                       adquirida=False, error='no_adquirida_tras_fallo'))
                    break
    return dict(referencia=ip, regla=REGLA, muestras=filas, t0=t0,
                validas=sum('error' not in f for f in filas), origen_solicitado=origen)


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--host', required=True); p.add_argument('--origen', required=True)
    p.add_argument('--t0', type=float, required=True); p.add_argument('--registro', required=True)
    a = p.parse_args()
    r = medir(a.host, a.origen, a.t0, a.registro)
    print(json.dumps(r), flush=True)
    return 0 if r['validas'] == len(NTP) else 3


if __name__ == '__main__':
    raise SystemExit(main())
