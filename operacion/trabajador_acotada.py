"""Trabajador con plazo propio y parada por PID+inicio verificados."""
import argparse,json,math,os,re,signal,subprocess,sys,time
from pathlib import Path
from calendario_acotado import validar,Reloj

def emitir(x):print(json.dumps(x),flush=True)
def ticks(pid):return Path(f'/proc/{pid}/stat').read_text().split()[21]
def captura_valida(rc,text,existe):
    return rc in (0,124) and bool(re.search(r'^0 packets dropped by kernel\s*$',text,re.M)) and existe

def detener(base):
    resultados=[]
    if (base/'pid-hijo-captura_sensor.json').exists():
        r=subprocess.run(['sudo','-n','/usr/local/sbin/cf-captura-acotada','parar'],capture_output=True,text=True,timeout=4)
        resultados.append(dict(auxiliar_sensor=True,ok=r.returncode==0,stderr=r.stderr))
    for f in base.glob('pid-*.json'):
        r=json.loads(f.read_text());pid=r['pid']
        if r.get('auxiliar_sensor'):continue
        try:
            if ticks(pid)!=r['ticks']:raise RuntimeError('pid_reutilizado')
            if pid==os.getpid():continue
            cmd=['sudo','-n','/bin/kill','-TERM',str(pid)] if r.get('root') else None
            if cmd:
                if subprocess.run(cmd,capture_output=True,timeout=2).returncode:raise RuntimeError('sin_permiso_parada')
            else:os.kill(pid,signal.SIGTERM)
            end=time.monotonic()+2
            while time.monotonic()<end and Path(f'/proc/{pid}').exists():
                if Path(f'/proc/{pid}/stat').read_text().split()[2]=='Z':break
                time.sleep(.05)
            if Path(f'/proc/{pid}').exists() and Path(f'/proc/{pid}/stat').read_text().split()[2]!='Z':raise RuntimeError('proceso_no_parado')
            resultados.append(dict(pid=pid,ok=True))
        except FileNotFoundError:resultados.append(dict(pid=pid,ok=True,ya_finalizado=True))
        except Exception as e:resultados.append(dict(pid=pid,ok=False,error=str(e)))
    emitir(dict(tipo='parada',resultados=resultados))
    return 0 if resultados and all(x['ok'] for x in resultados) else 3

def main():
    p=argparse.ArgumentParser();p.add_argument('--rol',required=True);p.add_argument('--plan',type=Path,required=True);a=p.parse_args()
    plan=validar(json.loads(a.plan.read_text()));base=a.plan.parent;role=a.rol;t0=plan['t0'];op=Path(__file__).parent
    if role=='parar':return detener(base)
    if time.time()>=t0+3:raise RuntimeError('trabajador_tarde_no_iniciar')
    with (base/('pid-'+role+'.json')).open('x') as f:json.dump(dict(pid=os.getpid(),ticks=ticks(os.getpid())),f)
    # Incluso perdiendo el canal SSH, este trabajador no sobrevive al cierre.
    signal.alarm(max(1,math.ceil(t0+205-time.time())))
    if role.startswith('vigilante-'):
        if role=='vigilante-vips':
            cmd=[sys.executable,str(op/'validar_reloj_vips.py'),'--hasta-epoch',str(t0+203)]
        else:
            cmd=[sys.executable,str(op/'vigilar_reloj_c10.py'),'-','--hasta-epoch',str(t0+203),'--desde-epoch',str(t0+8),'--adquirente','nativo','--regla','observacion_intervalos_v2']
        os.execv(sys.executable,cmd)
    if role.startswith('ntp_'):
        from sonda_absoluta import medir
        who=role[4:];source=plan['fuentes'][who]
        r=medir(source['vip'],source['ip'],t0,base/(role+'-muestras.jsonl'),emitir=lambda x:emitir(dict(tipo='consulta',fila=x)))
        emitir(dict(tipo='final',resultado=r));return 0 if r['validas']==8 else 3
    if role=='dns':
        from anclas_dns_acotada import ejecutar
        r=ejecutar(t0,plan['ejecucion'],'10.10.20.20',base/'anclas.jsonl',emitir=lambda x:emitir(dict(tipo='ancla',fila=x)))
        emitir(dict(tipo='final',resultado=r));return 0 if r['ok'] else 3
    if role in ('captura_sensor','captura_dc1'):
        who=role[8:];iface=plan['interfaces_captura'][who];Reloj().esperar(t0+8,t0+200)
        start=time.time();log=base/(role+'.tcpdump.log');pcap=base/(role+'.pcap')
        if pcap.exists():raise RuntimeError('captura_existente')
        cmd=['sudo','-n','timeout','--signal=INT','--kill-after=2',str(max(.01,t0+200-time.time())),
             'tcpdump','-i',iface,'-n','-s','0','-U','-w',str(pcap),
             'udp port 53 and host 10.10.20.20 and host 10.10.10.20']
        if who=='sensor':
            cmd=['sudo','-n','/usr/local/sbin/cf-captura-acotada','capturar',str(min(192,max(.01,t0+200-time.time())))]
        with log.open('x') as f:
            stream=pcap.open('xb') if who=='sensor' else None
            proc=subprocess.Popen(cmd,stdout=stream if stream else f,stderr=f)
            # sudo pertenece al usuario, su grupo no se usa para matar procesos ajenos.
            with (base/('pid-hijo-'+role+'.json')).open('x') as q:json.dump(dict(pid=proc.pid,ticks=ticks(proc.pid),root=True,auxiliar_sensor=who=='sensor'),q)
            try:rc=proc.wait(timeout=max(.01,t0+204-time.time()))
            finally:
                if stream:stream.close()
        fin=time.time();text=log.read_text();ok=captura_valida(rc,text,pcap.exists())
        r=dict(tipo='captura',inicio=start,fin=fin,rc=rc,ok=ok,pcap=pcap.name,log=log.name)
        with (base/(role+'-manifiesto.json')).open('x') as f:json.dump(r,f)
        emitir(r);return 0 if ok else 3
    raise ValueError('rol_desconocido')
if __name__=='__main__':raise SystemExit(main())
