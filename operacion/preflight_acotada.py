"""Preflight de lectura y eco ICMP de fuentes; NO envia consultas NTP."""
import argparse,hashlib,json,shlex,subprocess,time
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from comprobacion_acotada import guardar,REQUISITOS
from calendario_acotado import validar
from trabajador_acotada import AUXILIAR_SENSOR

HOSTS={'sensor':'sensor1','dc1':'dcadmin@10.10.10.20','clientes':'clientes','srvdmz':'srvdmz'}
def ssh(host,cmd,timeout=6):
    argv=['sh','-c',cmd] if host=='localhost' else ['ssh','-n','-o','BatchMode=yes','-o','ConnectTimeout=2',host,cmd]
    r=subprocess.run(argv,capture_output=True,text=True,timeout=timeout)
    return dict(rc=r.returncode,stdout=r.stdout,stderr=r.stderr,epoch=time.time())

def ejecutar(base):
    base=Path(base);plan=validar(json.loads((base/'plan.json').read_text()));checks={};clocks={}
    def record(name,data,ok):
        namefile='previa-'+name+'.json';guardar(base/namefile,data)
        checks[name]=dict(ok=bool(ok),archivo=namefile,sha256=hashlib.sha256((base/namefile).read_bytes()).hexdigest())
    for who in ('sensor','dc1'):
        source=plan['fuentes'][who];host=HOSTS[who]
        q=ssh(host,shlex.join(['ip','-j','route','get',source['vip'],'from',source['ip']]))
        try:
            routes=json.loads(q['stdout']);ok=q['rc']==0 and len(routes)==1 and routes[0].get('from')==source['ip'] and routes[0].get('dev')==source['dev']
        except ValueError:ok=False
        record('ruta_'+who,q,ok)
        # Resultado privilegiado ya generado por preparar_fuentes_acotada:
        q=ssh(host,'cat '+shlex.quote(plan['respaldos'][who]+'/aplicado.json'))
        try:reserved=q['rc']==0 and json.loads(q['stdout'])['fuente']==source
        except (KeyError,ValueError):reserved=False
        record('reserva_'+who,q,reserved)
        q=ssh(host,'cat '+shlex.quote(plan['respaldos'][who]+'/dad.json'))
        try:dad=q['rc']==0 and json.loads(q['stdout'])['rc']==0
        except (KeyError,ValueError):dad=False
        record('sin_conflicto_'+who,q,dad)
        if ok and reserved and dad:
            # Fuente observada en la interfaz de la VIP, no inferida del bind.
            interface='vmx3.60' if who=='sensor' else 'vmx3.10'
            filter=f'icmp and src host {source["ip"]} and dst host {source["vip"]}'
            cmd=shlex.join(['timeout','6','tcpdump','-n','-c','1','-i',interface,filter])
            with ThreadPoolExecutor(max_workers=2) as pool:
                future=pool.submit(ssh,'admin@10.10.10.2',cmd,8)
                time.sleep(.5)
                echo=ssh(host,shlex.join(['ping','-n','-I',source['ip'],'-c','1','-W','2',source['vip']]))
                seen=future.result()
            success=seen['rc']==0 and echo['rc']==0 and (source['ip']+' > '+source['vip']+':') in seen['stdout']
            record('origen_servidor_'+who,dict(servidor=seen,eco=echo),success)
        else:record('origen_servidor_'+who,dict(no_ejecutado='fuente_no_verificada'),False)
    for role,host in HOSTS.items():
        q=ssh(host,'timedatectl show -p NTPSynchronized; timedatectl timesync-status --no-pager' if role!='dc1' else 'timedatectl show -p NTPSynchronized; chronyc -n sources')
        clocks['sensor1' if role=='sensor' else role]=q
        expected={'sensor':'Server: 10.10.60.1 ','dc1':'^* 10.10.10.1 ','clientes':'Server: 10.10.20.1 '}.get(role)
        if expected:record('reloj_'+role,q,q['rc']==0 and 'NTPSynchronized=yes' in q['stdout'] and expected in q['stdout'])
    q=ssh('admin@10.10.10.2','cat /var/etc/ntpd.conf; ntpq -c rv; ntpq -c sysstats')
    record('protecciones_ntp',q,q['rc']==0 and 'restrict default kod limited nomodify nopeer notrap' in q['stdout'] and 'sync_ntp' in q['stdout'] and 'leap_none' in q['stdout'])
    q=ssh('admin@10.10.10.2',"pfctl -a '*' -sn")
    record('sin_nat',q,q['rc']==0 and hashlib.sha256(q['stdout'].encode()).hexdigest()==plan['nat_revisado_sha256'])
    statuses={role:ssh(HOSTS[role],'systemctl is-active '+('chrony' if role=='dc1' else 'systemd-timesyncd')) for role in ('sensor','dc1','clientes')}
    record('daemons_activos',statuses,all(x['rc']==0 and x['stdout'].strip()=='active' for x in statuses.values()))
    q=subprocess.run(['bash',str(Path(__file__).with_name('comprobar_parado.sh'))],capture_output=True,text=True,timeout=35)
    record('v2_parado',dict(rc=q.returncode,stdout=q.stdout,stderr=q.stderr),q.returncode==0)
    hashes=[];dependencies=[]
    for host,spec in {x['host']:x for x in plan['trabajadores'].values()}.items():
        remote=Path(spec['script']).parent
        code='import sys;sys.path.insert(0,'+repr(str(remote))+');assert sys.version_info >= (3,12); print(sys.version)'
        if host in ('sensor1','dcadmin@10.10.10.20'):
            code+=';from adquirir_reloj import cargar,leer; print(leer(cargar()[1]))'
        q=ssh(host,shlex.join(['python3','-c',code]))
        dependencies.append(q)
        if host == 'sensor1':
            dependencies.append(ssh(host,'sudo -n '+AUXILIAR_SENSOR+' comprobar'))
            # El binario instalado debe ser el del plan, no solo responder a 'comprobar'.
            aux=ssh(host,'sha256sum '+shlex.quote(plan['auxiliar_sensor']['ruta']))
            if aux['rc']==0 and (aux['stdout'].split() or [''])[0]!=plan['auxiliar_sensor']['sha256']:aux['rc']=97
            dependencies.append(aux)
        if host == 'dcadmin@10.10.10.20':
            # Verificar privilegios de captura/parada antes del intento, sin
            # abrir captura, cambiar permisos ni enviar trafico de medicion.
            dependencies.append(ssh(host,'sudo -n tcpdump -D && sudo -n timeout --version && sudo -n /bin/kill -0 $$'))
        q=ssh(host,shlex.join(['sha256sum']+[str(remote/n) for n in plan['hashes']]))
        observed={Path(l.split()[-1]).name:l.split()[0] for l in q['stdout'].splitlines() if len(l.split())==2}
        q['coinciden']=q['rc']==0 and observed==plan['hashes'];hashes.append(q)
    record('dependencias',dependencies,all(q['rc']==0 for q in dependencies))
    record('hashes',hashes,all(q['coinciden'] for q in hashes))
    result=dict(epoch=time.time(),plan_sha256=hashlib.sha256((base/'plan.json').read_bytes()).hexdigest(),comprobaciones=checks,relojes_inicio=clocks)
    guardar(base/'precondiciones.json',result)
    ok=all(checks.get(n,{}).get('ok') is True for n in REQUISITOS)
    print(json.dumps(dict(preflight=ok,pendientes=[n for n in REQUISITOS if not checks.get(n,{}).get('ok')])));return 0 if ok else 3

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('directorio',type=Path);a=p.parse_args();raise SystemExit(ejecutar(a.directorio))
