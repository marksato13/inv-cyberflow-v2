#!/usr/bin/python3 -I
"""Auxiliar root r3: identidad y candado NUEVOS para la comprobacion ACOTADA-R3 (correccion de coordinacion tras R2).

Copia de cf_captura_acotada.py (con --immediate-mode) con estado propio; el
auxiliar y el candado consumidos de ACOTADA-ABS-20261207 no se tocan ni rearman.
Una captura DNS fija, sin rutas ni filtros proporcionados.

Instalar root:root 0755. No importa codigo del checkout. El PCAP sale por
stdout; el usuario abre el archivo. El estado y el candado son solo de root.
"""
import json,math,os,signal,subprocess,sys,time
from pathlib import Path

STATE=Path('/var/lib/cyberflow-acotada-captura-r3')
FILTER='udp port 53 and host 10.10.20.20 and host 10.10.10.20'
MAX=192.0

def duracion(valor):
    n=float(valor)
    if not math.isfinite(n) or not 0<n<=MAX:raise ValueError('duracion_fuera_de_limite')
    return n

def comando(n):
    return ['/usr/bin/timeout','--signal=INT','--kill-after=2',str(duracion(n)),
            '/usr/bin/tcpdump','--immediate-mode','-i','ens37','-n','-s','0','-U','-w','-',FILTER]

def ticks(pid):return Path('/proc/%d/stat'%pid).read_text().split()[21]

def parar():
    path=STATE/'proceso.json'
    if not path.exists():return 0
    x=json.loads(path.read_text());pid=x['pid']
    try:
        if ticks(pid)!=x['ticks']:raise RuntimeError('pid_reutilizado_no_senalizar')
        if os.getpgid(pid)!=pid:raise RuntimeError('grupo_distinto')
        os.killpg(pid,signal.SIGINT)
        end=time.monotonic()+2
        while time.monotonic()<end:
            try:
                if ticks(pid)!=x['ticks'] or Path('/proc/%d/stat'%pid).read_text().split()[2]=='Z':return 0
            except FileNotFoundError:return 0
            time.sleep(.02)
        os.killpg(pid,signal.SIGKILL)
        return 0
    except ProcessLookupError:return 0
    except FileNotFoundError:return 0

def main(args):
    if os.geteuid()!=0:raise PermissionError('root_requerido')
    if args==['comprobar']:
        if not Path('/sys/class/net/ens37').exists():raise RuntimeError('interfaz_ausente')
        if (STATE/'intento.json').exists():raise RuntimeError('intento_ya_consumido')
        subprocess.run(['/usr/bin/tcpdump','-D'],check=True,stdout=subprocess.DEVNULL)
        subprocess.run(['/usr/bin/timeout','--version'],check=True,stdout=subprocess.DEVNULL)
        print('CAPTURA_ACOTADA_R3_LISTA');return 0
    if args==['parar']:return parar()
    if len(args)!=2 or args[0]!='capturar':raise ValueError('argumentos_invalidos')
    seconds=duracion(args[1])
    STATE.mkdir(mode=0o700,exist_ok=True)
    if STATE.is_symlink() or STATE.stat().st_uid!=0 or STATE.stat().st_mode & 0o077:raise RuntimeError('estado_no_protegido')
    with (STATE/'intento.json').open('x') as f:json.dump(dict(inicio_epoch=time.time(),duracion_s=seconds,filtro=FILTER),f)
    p=subprocess.Popen(comando(seconds),stdin=subprocess.DEVNULL,start_new_session=True)
    with (STATE/'proceso.json').open('x') as f:json.dump(dict(pid=p.pid,ticks=ticks(p.pid)),f)
    def cortar(sig,frame):parar()
    signal.signal(signal.SIGTERM,cortar);signal.signal(signal.SIGHUP,cortar)
    try:
        rc=p.wait(timeout=seconds+3)
        return 0 if rc in (0,124) else rc
    finally:
        if p.poll() is None:parar();p.wait(timeout=2)

if __name__=='__main__':raise SystemExit(main(sys.argv[1:]))
