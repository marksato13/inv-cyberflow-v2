"""Arnes corregido: una sola comprobacion, maximo 240 s incluyendo parada."""
from pathlib import Path
import json,time,subprocess,os,sys,math,hashlib
from types import SimpleNamespace

MAXIMO=240.0
RESERVA_PARADA=30.0

def ciclo_tecnico(listo,validar,parar,ahora=time.monotonic,dormir=time.sleep):
    inicio=ahora();r={'aprobada':False,'generacion':False,'reintentos':0}
    try:
        while True:
            if ahora()-inicio >= MAXIMO-RESERVA_PARADA:
                raise RuntimeError('sin_margen_para_validacion_y_parada')
            preparado=listo()
            if ahora()-inicio >= MAXIMO-RESERVA_PARADA:
                raise RuntimeError('comprobacion_previa_fuera_de_margen')
            if preparado:break
            dormir(min(.2,MAXIMO-RESERVA_PARADA-(ahora()-inicio)))
        r['validacion']=validar()
        if ahora()-inicio >= MAXIMO-RESERVA_PARADA:
            raise RuntimeError('validacion_fuera_de_margen')
        r['funcional_conforme']=True
    except Exception as exc:
        r['error']=str(exc)
    finally:
        try:r['parada']=parar()
        except Exception as exc:r['error_parada']=str(exc)
        r['duracion_total_monotonic_s']=ahora()-inicio
        r['aprobada']=(r.get('funcional_conforme') is True and r.get('parada',{}).get('ok') is True
                       and 0<=r['duracion_total_monotonic_s']<=MAXIMO)
        if r['duracion_total_monotonic_s']>MAXIMO:r['error_limite']='maximo_240s_superado'
    return r

def ejecutar(b,op):
    sys.path.insert(0,str(op))
    import control_temporal_c10 as ct
    import vigia_v2 as vg
    def save(n,x):
        with (b/n).open('x') as f:json.dump(x,f,indent=2)
    plan=json.loads((b/'plan.json').read_text())
    assert not (b/'inicio.json').exists(),'intento ya iniciado; no repetir'
    # Alineacion anterior al inicio de la comprobacion; no cuenta como adquisicion.
    pre=math.ceil((time.time()+30)/60)*60
    while time.time()<pre-20:time.sleep(min(.2,pre-20-time.time()))
    inicio=time.time();desde=pre+600;hasta=desde+3600;c=b/'control'
    save('inicio.json',dict(inicio_epoch=inicio,fin_limite_epoch=inicio+MAXIMO,preflight_desde=pre,
         desde_plan_no_ejecutado=desde,hasta_plan_no_ejecutado=hasta,
         plan_sha256=hashlib.sha256((b/'plan.json').read_bytes()).hexdigest()))
    cmd=['python3',str(op/'ejecutar_supervision_c10.py'),str(c),'--desde-epoch',str(desde),
         '--hasta-epoch',str(hasta),'--preflight-desde-epoch',str(pre),'--referencia','10.10.60.1',
         '--modo','vip_mismo_reloj','--regla',plan['regla']]
    save('comando.json',dict(cmd=cmd,env={'CF_ADQUIRENTE_RELOJ':'nativo'}))
    procesos=[];log=(b/'supervisor.log').open('x')
    def listo():
        if not procesos:
            procesos.append(subprocess.Popen(cmd,env={**os.environ,'CF_ADQUIRENTE_RELOJ':'nativo'},
                             stdin=subprocess.DEVNULL,stdout=log,stderr=subprocess.STDOUT))
        p=procesos[0]
        if p.poll() is not None:raise RuntimeError('supervisor_termino:'+str(p.returncode))
        if (c/'fallo.json').exists():raise RuntimeError('supervisor_fallo')
        return (c/'preflight-aprobado.json').exists()
    def validar():
        check=ct.comprobar(c,solo_preflight=True);save('controlador.json',check)
        if not check['ok']:raise RuntimeError('controlador_no_conforme')
        a=SimpleNamespace(control_tiempo_dir=str(c),registro=str(b/'vigia.jsonl'),
          ejecucion='TECNICA-V3-R2-SIN-GENERACION',v2ctl_remoto='/home/adminclientes/cyberflow-v2/codigo/operacion/v2ctl.py')
        v=vg.Vigia(a);ok=v.control_temporal();save('vigia-resultado.json',dict(ok=ok,detenido=v.detenido))
        if not ok or v.detenido:raise RuntimeError('vigia_no_conforme')
        records=[]
        for t in (pre,pre+60,pre+120):
            for host in ('sensor','dc1'):
                data=json.loads((c/f'tanda-{t}-{host}.json').read_text());ms=data['muestras']
                if len(ms)!=8 or any('error' in m or m.get('regla')!=plan['regla'] or
                    type(m.get('tx_kernel_ns')) is not int or type(m.get('rx_kernel_ns')) is not int for m in ms):
                    raise RuntimeError('consulta_no_conforme')
                records.append(dict(tanda=t,equipo=host,consultas=8,inciertas=sum(m['adquisicion_incierta'] for m in ms)))
        return dict(tandas=records,controlador=True,vigia=True)
    def parar():
        estados=[]
        if (c/'control.json').exists():ct.cancelar(c,'fin_unica_comprobacion_tecnica_r2')
        for p in procesos:
            try:p.wait(timeout=3)
            except subprocess.TimeoutExpired:p.terminate();p.wait(timeout=3)
        for host,label in [('sensor1','sensor'),('dcadmin@10.10.10.20','dc1')]:
            pattern='[v]igilar_reloj_c10.py.*--hasta-epoch '+str(hasta+36)
            r=subprocess.run(['ssh','-n','-o','ConnectTimeout=5',host,
              "pkill -TERM -f '"+pattern+"'; rc=$?; test $rc -eq 0 -o $rc -eq 1"],capture_output=True,text=True,timeout=7)
            save('parada-'+label+'.json',dict(rc=r.returncode,stdout=r.stdout,stderr=r.stderr));estados.append(r.returncode)
        r=subprocess.run(['bash',str(op/'comprobar_parado.sh')],capture_output=True,text=True,timeout=22)
        save('parada-final.json',dict(rc=r.returncode,stdout=r.stdout,stderr=r.stderr));estados.append(r.returncode)
        return dict(ok=all(x==0 for x in estados),rcs=estados)
    r=ciclo_tecnico(listo,validar,parar)
    fin=time.time();r.update(inicio_epoch=inicio,fin_epoch=fin,duracion_total_wall_s=fin-inicio)
    # Comprobacion independiente: nunca aprobar por un salto o discrepancia de reloj.
    if not 0<=r['duracion_total_wall_s']<=MAXIMO:
        r['aprobada']=False;r['error_limite_wall']='maximo_240s_superado_o_reloj_invertido'
    save('resultado.json',r);log.close();print(json.dumps(r),flush=True)
    return 0 if r['aprobada'] else 3

def main():
    b=Path(sys.argv[2]);op=Path('/home/gadmin/cyberflow-v2/codigo/operacion')
    if sys.argv[1]=='preparar':
        b.mkdir(exist_ok=False)
        with (b/'plan.json').open('x') as f:json.dump(dict(
          candidato_operativo='7bcc77e913c5244e3234f0a1612e4ae99892dcf1',regla='diagnostico_adquisicion_v3',
          arnes_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),registrado_epoch=time.time(),
          duracion_maxima_s=MAXIMO,incluye='arranque, adquisicion, validacion y parada; reloj monotonic y wall',
          reserva_parada_s=RESERVA_PARADA,alineacion='inicio 20s antes del minuto de primera tanda',
          cierre='al completar tres tandas y validaciones, sin esperar al maximo',
          aceptacion=['3 tandas de 8 consultas por equipo','TX/RX y protocolo validos','controlador y vigia conformes',
                      'parada verificada','duracion total <=240s en ambos relojes'],
          generacion=False,reintentos=0,fallo='detener; no continuar a hora'),f,indent=2)
        return 0
    if sys.argv[1]!='ejecutar':raise ValueError('accion desconocida')
    return ejecutar(b,op)
if __name__=='__main__':raise SystemExit(main())
