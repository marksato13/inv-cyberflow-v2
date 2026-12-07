"""Adquisicion NTP con origen ligado y slots absolutos; conserva cada fila."""
import argparse
import json
import socket
import time
import os
from pathlib import Path
import sondar_ntp_kernel as kernel
from calendario_acotado import Reloj, REGLA, NTP, FIN_TANDA

def medir(host, origen, t0, registro, reloj=None, fabrica=None, emitir=None):
    reloj=reloj or Reloj(); fabrica=fabrica or socket.socket
    ip=socket.gethostbyname(host); filas=[]
    with Path(registro).open('x',encoding='utf-8') as out:
        def conservar(fila):
            filas.append(fila);out.write(json.dumps(fila)+'\n');out.flush();os.fsync(out.fileno())
            if emitir:emitir(fila)
        with fabrica(socket.AF_INET,socket.SOCK_DGRAM) as s:
            s.bind((origen,0));s.settimeout(.8)
            s.setsockopt(socket.SOL_SOCKET,kernel.SO_TIMESTAMPING,kernel.TX_SCHED|kernel.RX_SOFTWARE|kernel.SOFTWARE)
            if s.getsockname()[0]!=origen:raise RuntimeError('origen_no_ligado')
            for i,offset in enumerate(NTP):
                fila=dict(i=i,previsto_epoch=t0+offset,origen_solicitado=origen,
                          origen_socket=list(s.getsockname()),regla=REGLA)
                try:
                    fila['despacho_epoch']=reloj.esperar(t0+offset,t0+FIN_TANDA)
                    fila.update(kernel.una(s,ip,i,regla=REGLA))
                except Exception as exc:
                    fila.update(getattr(exc,'evidencia',{}));fila['error']=str(exc)
                    fila.setdefault('error_tipo',type(exc).__name__)
                fila['fin_epoch']=reloj.wall();conservar(fila)
                if 'error' in fila:
                    for j in range(i+1,len(NTP)):
                        conservar(dict(i=j,previsto_epoch=t0+NTP[j],regla=REGLA,
                                       adquirida=False,error='no_adquirida_tras_fallo'))
                    break
    return dict(referencia=ip,regla=REGLA,muestras=filas,
                validas=sum('error' not in f for f in filas),origen_solicitado=origen)

def main():
    p=argparse.ArgumentParser();p.add_argument('--host',required=True);p.add_argument('--origen',required=True)
    p.add_argument('--t0',type=float,required=True);p.add_argument('--registro',required=True)
    a=p.parse_args();r=medir(a.host,a.origen,a.t0,a.registro);print(json.dumps(r),flush=True)
    return 0 if r['validas']==8 else 3
if __name__=='__main__':raise SystemExit(main())
