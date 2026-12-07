"""Cierre de anclas usando emparejadores y C10 existentes sin cambiar criterios."""
import json,subprocess,sys,time
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'captura'))

def cerrar(base,plan,limite):
    from comprobacion_acotada import guardar,leer
    import contraste_dns as dns
    import cobertura_v2 as cobertura
    import revisar_criterios as criterios
    selections={'captura_sensor':['captura_sensor.pcap','captura_sensor-manifiesto.json','captura_sensor.tcpdump.log'],
                'captura_dc1':['captura_dc1.pcap','captura_dc1-manifiesto.json','captura_dc1.tcpdump.log'],
                'dns':['anclas.jsonl']}
    def fetch(item):
        role,n=item;spec=plan['trabajadores'][role];remote=str(Path(spec['plan']).parent/n)
        cmd=['scp','-q','-o','BatchMode=yes','-o','ConnectTimeout=2',spec['host']+':'+remote,str(base/n)]
        subprocess.run(cmd,check=True,capture_output=True,timeout=max(.01,min(4,limite-time.time())))
    with ThreadPoolExecutor(max_workers=7) as pool:list(pool.map(fetch,[(r,n) for r,ns in selections.items() for n in ns]))
    def reloj(item):
        role,host=item
        r=subprocess.run(['ssh','-n','-o','BatchMode=yes','-o','ConnectTimeout=2',host,
                          'timedatectl show -p NTPSynchronized'],capture_output=True,text=True,
                         timeout=max(.01,min(3,limite-time.time())))
        return role,dict(rc=r.returncode,stdout=r.stdout,epoch=time.time())
    with ThreadPoolExecutor(max_workers=4) as pool:
        guardar(base/'relojes-fin.json',dict(pool.map(reloj,{'sensor1':'sensor1','dc1':'dcadmin@10.10.10.20','clientes':'clientes','srvdmz':'srvdmz'}.items())))
    return evaluar(base,plan)

def evaluar(base,plan):
    from comprobacion_acotada import guardar,leer
    import contraste_dns as dns
    import cobertura_v2 as cobertura
    import revisar_criterios as criterios
    from anclas_dns_acotada import utc
    ms=[leer(base/('captura_'+x+'-manifiesto.json')) for x in ('sensor','dc1')]
    from integridad_captura import manifiesto_valido
    if any(not manifiesto_valido(m,base/('captura_'+role+'.pcap')) for role,m in zip(('sensor','dc1'),ms)):raise ValueError('captura_no_integra')
    tx=[json.loads(l) for l in (base/'anclas.jsonl').read_text().splitlines()]
    if len(tx)!=32 or any(t.get('error') for t in tx):raise ValueError('anclas_incompletas')
    if len({t['transaccion_id'] for t in tx})!=32:raise ValueError('anclas_duplicadas')
    dns.ILEGIBLES.clear();pop={'10.10.20.20'}
    sensor=dns.leer_pcap([base/'captura_sensor.pcap'],pop)
    dc=dns.leer_pcap([base/'captura_dc1.pcap'],pop)
    if dns.ILEGIBLES:raise ValueError('pcap_ilegible')
    # Proyeccion del mismo PCAP, explicitamente NO es una tercera referencia.
    contraste=dns.contrastar(tx,dc,sensor,dc,[(ms[1]['inicio'],ms[1]['fin'])],[],False)
    contraste['origen_registro_dc1']='proyeccion_del_pcap_no_referencia_adicional'
    P=base/plan['ejecucion'];P.mkdir();CAP=P/'captura';CAP.mkdir();(CAP/'pcap').mkdir()
    import shutil
    shutil.copyfile(base/'captura_sensor.pcap',CAP/'pcap/live-acotada.pcap')
    guardar(CAP/'manifiesto.json',dict(ejecucion=P.name,inicio=utc(ms[0]['inicio']),fin=utc(ms[0]['fin']),pcap_ficheros=1))
    # Cobertura de las anclas con el emparejador operativo. EVE no se inventa:
    # se conservan sus faltantes, aunque las diferencias temporales sean calculables.
    cob=cobertura.medir(CAP,tx);(P/'cobertura').mkdir();guardar(P/'cobertura/cobertura.json',cob)
    guardar(P/'calidad-contraste-dns.json',contraste)
    inicio=leer(base/'precondiciones.json')['relojes_inicio'];fin=leer(base/'relojes-fin.json')
    with (P/'preflight-lab.jsonl').open('x') as f:
        for role in ('sensor1','dc1','clientes','srvdmz'):
            x=inicio[role]
            f.write(json.dumps(dict(comprobacion='ntp_'+role,resultado='ok' if x['rc']==0 and criterios.ntp_txt(x['stdout']) is True else 'fallo'))+'\n')
    for role,name in [('sensor1','sensor1'),('dc1','10.10.10.20'),('srvdmz','srvdmz')]:
        if fin[role]['rc']!=0:raise ValueError('reloj_fin_ilegible:'+role)
        (P/('relojes-fin-'+name+'.txt')).write_text(fin[role]['stdout'])
    guardar(P/'manifiesto-fin.json',dict(tipo='anclas_diagnosticas_sin_perfiles',entorno_fin=dict(ntp_sincronizado='yes' if fin['clientes']['rc']==0 and criterios.ntp_txt(fin['clientes']['stdout']) is True else 'no')))
    result=criterios.c10(P,P,P,CAP)
    guardar(P/'c10.json',result)
    # El C10 completo exige ademas las comprobaciones de relojes de inicio/fin.
    # Su ausencia produce pendientes; no se reemplazan por la marca 'sincronizado'.
    ok=(result.get('ok') is True and not cob['errores'] and
        contraste['ambiguos']['total']==0 and
        contraste['sin_transaccion_clasificacion']['no_explicados']==0 and
        all(r['estado']=='comprobado' and not r['discrepancias'] for r in contraste['por_transaccion']))
    return dict(ok=ok,c10=result,anclas=32,intervalo_captura=[ms[0]['inicio'],ms[0]['fin']],
                intervalo_util=[tx[0]['inicio_utc'],tx[-1]['fin_utc']],errores_cobertura=cob['errores'])
