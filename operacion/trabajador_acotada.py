"""Trabajador con plazo propio y parada por PID+inicio verificados."""
import argparse,json,math,os,re,signal,subprocess,sys,time
from pathlib import Path
from calendario_acotado import validar,Reloj

# Identidad nueva (r3): los auxiliares historico y r2 y sus candados consumidos se conservan sin rearmar.
AUXILIAR_SENSOR='/usr/local/sbin/cf-captura-acotada-r3'
AUXILIAR_FUENTE='cf_captura_acotada_r3.py'

def emitir(x):print(json.dumps(x),flush=True)
def ticks(pid):return Path(f'/proc/{pid}/stat').read_text().split()[21]
def captura_valida(rc,text,existe):
    return rc in (0,124) and bool(re.search(r'^0 packets dropped by kernel\s*$',text,re.M)) and existe

def detener(base):
    resultados=[]
    for role in ('captura_sensor','captura_dc1'):
        worker=base/('pid-'+role+'.json')
        if not worker.exists():continue
        x=json.loads(worker.read_text());pid=x['pid']
        try:
            if ticks(pid)!=x['ticks']:raise RuntimeError('pid_reutilizado')
            os.kill(pid,signal.SIGTERM)
            end=time.monotonic()+6
            while time.monotonic()<end and Path(f'/proc/{pid}').exists():
                if Path(f'/proc/{pid}/stat').read_text().split()[2]=='Z':break
                time.sleep(.02)
            if Path(f'/proc/{pid}').exists() and Path(f'/proc/{pid}/stat').read_text().split()[2]!='Z':raise RuntimeError('capturador_no_terminado')
        except ProcessLookupError:pass
        except FileNotFoundError:pass
        except Exception as e:resultados.append(dict(pid=pid,ok=False,error=str(e)))
        manifest=base/(role+'-manifiesto.json')
        try:
            m=json.loads(manifest.read_text())
            resultados.append(dict(rol=role,ok=m['terminado'] is True,manifiesto=manifest.name,parcial=m['parcial']))
        except Exception as e:resultados.append(dict(rol=role,ok=False,error='manifiesto_incompleto:'+str(e)))
    if (base/'pid-hijo-captura_sensor.json').exists():
        r=subprocess.run(['sudo','-n',AUXILIAR_SENSOR,'parar'],capture_output=True,text=True,timeout=4)
        resultados.append(dict(auxiliar_sensor=True,ok=r.returncode==0,stderr=r.stderr))
    for f in base.glob('pid-*.json'):
        if f.name in ('pid-captura_sensor.json','pid-captura_dc1.json','pid-hijo-captura_sensor.json','pid-hijo-captura_dc1.json'):continue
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

# Fin de los vigilantes: cubren +200 (CAPTURA) y terminan antes de que el supervisor
# deje de esperarlos (+204). Antes era +203 y podian salir hasta ~+205.
VIGILANCIA_HASTA=201

def ejecutar_captura(base,role,iface,t0):
    from integridad_captura import cerrar_manifiesto
    who=role[8:];abortado=[False];proc=None;stream=None;rc=None;error=None;terminado=False
    log=base/(role+'.tcpdump.log');pcap=base/(role+'.pcap');start=None
    def abortar(sig,frame):abortado[0]=True
    anteriores={sig:signal.signal(sig,abortar) for sig in (signal.SIGTERM,signal.SIGHUP,signal.SIGALRM)}
    try:
        while time.time()<t0+8 and not abortado[0]:time.sleep(min(.02,t0+8-time.time()))
        if abortado[0]:raise RuntimeError('aborto_antes_captura')
        Reloj().esperar(t0+8,t0+200)
        start=time.time()
        if pcap.exists():raise RuntimeError('captura_existente')
        cmd=['sudo','-n','timeout','--signal=INT','--kill-after=2',str(max(.01,t0+200-time.time())),
             'tcpdump','--immediate-mode','-i',iface,'-n','-s','0','-U','-w',str(pcap),
             'udp port 53 and host 10.10.20.20 and host 10.10.10.20']
        if who=='sensor':cmd=['sudo','-n',AUXILIAR_SENSOR,'capturar',str(min(192,max(.01,t0+200-time.time())))]
        with log.open('x') as f:
            stream=pcap.open('xb') if who=='sensor' else None
            proc=subprocess.Popen(cmd,stdout=stream if stream else f,stderr=f)
            with (base/('pid-hijo-'+role+'.json')).open('x') as q:json.dump(dict(pid=proc.pid,ticks=ticks(proc.pid),root=True,auxiliar_sensor=who=='sensor'),q)
            while proc.poll() is None and not abortado[0] and time.time()<t0+202:time.sleep(.02)
            if proc.poll() is None:
                abortado[0]=True
                stop=['sudo','-n',AUXILIAR_SENSOR,'parar'] if who=='sensor' else ['sudo','-n','/bin/kill','-INT',str(proc.pid)]
                subprocess.run(stop,check=True,capture_output=True,timeout=3)
            rc=proc.wait(timeout=3);terminado=True
    except Exception as exc:
        error=type(exc).__name__+':'+str(exc)
        if proc is not None and proc.poll() is None:
            try:
                stop=['sudo','-n',AUXILIAR_SENSOR,'parar'] if who=='sensor' else ['sudo','-n','/bin/kill','-INT',str(proc.pid)]
                subprocess.run(stop,check=True,capture_output=True,timeout=1)
                rc=proc.wait(timeout=1);terminado=True
            except Exception as stop_error:error+=';parada:'+str(stop_error)
    finally:
        if stream:stream.close()
        m=cerrar_manifiesto(pcap,log,start,time.time(),rc,abortado[0],terminado,error)
        with (base/(role+'-manifiesto.json')).open('x') as f:json.dump(m,f);f.flush();os.fsync(f.fileno())
        for sig,old in anteriores.items():signal.signal(sig,old)
    emitir(m);return 0 if m['ok'] else 3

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
            cmd=[sys.executable,str(op/'validar_reloj_vips.py'),'--hasta-epoch',str(t0+VIGILANCIA_HASTA)]
        else:
            cmd=[sys.executable,str(op/'vigilar_reloj_c10.py'),'-','--hasta-epoch',str(t0+VIGILANCIA_HASTA),'--desde-epoch',str(t0+8),'--adquirente','nativo','--regla','observacion_intervalos_v2']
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
        who=role[8:];iface=plan['interfaces_captura'][who]
        return ejecutar_captura(base,role,iface,t0)
    raise ValueError('rol_desconocido')
if __name__=='__main__':raise SystemExit(main())
