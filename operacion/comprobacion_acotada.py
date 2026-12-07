"""Supervisor de UNA comprobacion. Procesos remotos tienen cierre propio.

No usa ejecutar() de la hora ni cambia su contrato historico. El controlador
temporal y Vigia consumen este contrato explicitamente identificado.
"""
import argparse,hashlib,json,os,shlex,subprocess,sys,time
from pathlib import Path
from types import SimpleNamespace
from calendario_acotado import validar,MAXIMO,FIN_TANDA,CIERRE,TIPO,REGLA

REQUISITOS=('dependencias','hashes','reserva_sensor','reserva_dc1','sin_conflicto_sensor',
 'sin_conflicto_dc1','ruta_sensor','ruta_dc1','origen_servidor_sensor','origen_servidor_dc1',
 'reloj_clientes','reloj_sensor','reloj_dc1','protecciones_ntp','daemons_activos','v2_parado','sin_nat')

def guardar(path,dato):
    with Path(path).open('x',encoding='utf-8') as f:json.dump(dato,f,indent=2)

def leer(path):return json.loads(Path(path).read_text(encoding='utf-8'))

def precondiciones(plan,base,ahora):
    validar(plan)
    r=leer(base/'precondiciones.json')
    if r.get('plan_sha256')!=hashlib.sha256((base/'plan.json').read_bytes()).hexdigest():
        raise ValueError('precondiciones_de_otro_plan')
    if not 0<=ahora-r['epoch']<=120:raise ValueError('precondiciones_caducadas')
    for nombre in REQUISITOS:
        x=r.get('comprobaciones',{}).get(nombre,{})
        if x.get('ok') is not True:raise ValueError('precondicion:'+nombre)
        archivo=base/x['archivo']
        if hashlib.sha256(archivo.read_bytes()).hexdigest()!=x['sha256']:
            raise ValueError('evidencia_previa_distinta:'+nombre)
    if not ahora+5<=plan['t0']<=ahora+60:raise ValueError('t0_sin_margen_fijado')
    return r

def comprobar(base,ahora,vivo):
    """Puerta consumida tambien por control_temporal_c10 y Vigia."""
    def no(m):return dict(ok=False,motivo=m,evidencia=str(base),detalle=m)
    try:
        p=validar(leer(base/'plan.json'));t=ahora-p['t0']
        if (base/'fallo.json').exists():return no(leer(base/'fallo.json')['motivo'])
        cfg=leer(base/'control.json')
        if cfg.get('tipo')!=TIPO or cfg.get('regla')!=REGLA:return no('modo_distinto')
        if (base/'resultado.json').exists():
            r=leer(base/'resultado.json')
            return dict(ok=r.get('aprobada') is True,estado='cerrada',motivo='cierre_no_aprobado',evidencia=str(base),detalle='')
        if t>=MAXIMO:return no('plazo_total_vencido')
        if not vivo(cfg['pid_supervisor']):return no('supervisor_muerto')
        for role in ('ntp_sensor','ntp_dc1','dns'):
            path=base/(role+'.jsonl')
            rows=[json.loads(s) for s in path.read_text().splitlines()] if path.exists() else []
            if any(x.get('error') or x.get('fila',{}).get('error') for x in rows):return no('medicion_fallida:'+role)
        if t>=FIN_TANDA:
            from diagnostico_ntp import auditar,APTO
            a=leer(base/'auditoria.json')
            rec=auditar(leer(base/'ntp_sensor-final.json'),leer(base/'ntp_dc1-final.json'),a['comparacion']['identidad_vips'],'vip_mismo_reloj')
            if rec!=a or rec['estado']!=APTO:return no('tanda_no_reproducible')
        if t>=CIERRE:return no('cierre_no_completado')
        return dict(ok=True,estado='observando',conforme_observacional=False,permiso='solo_comprobacion_sin_perfiles')
    except (OSError,ValueError,KeyError,TypeError) as e:return no('evidencia_acotada_ilegible:'+str(e))

AUDITORIA_DESDE=164  # ultima NTP en +160; el plazo de la tanda sigue siendo FIN_TANDA (+168)

def lineas_completas(path):
    """Filas JSON terminadas en salto de linea; un fragmento final es escritura en curso."""
    texto=Path(path).read_text(encoding='utf-8')
    completas=texto.split('\n')[:-1]
    return [json.loads(x) for x in completas]

def decidir_tanda(base,plan,ahora):
    """Decide la tanda NTP sin convertir 'pendiente' en conformidad.

    Pendiente solo si TODO lo observado es conforme salvo que la ultima lectura de
    identidad aun no alcanza +164. Cualquier problema, lectura invalida, hueco o
    fallo NTP decide de inmediato. Llegado FIN_TANDA sin decision: fallo.
    """
    from diagnostico_ntp import auditar,APTO
    import validar_reloj_vips as vip
    t0=plan['t0'];desde,hasta=t0+48,t0+AUDITORIA_DESDE
    vencido=ahora>=t0+FIN_TANDA
    finales=[base/(r+'-final.json') for r in ('ntp_sensor','ntp_dc1')]
    if not all(f.exists() for f in finales):
        return dict(estado='fallo',motivo='tanda_fuera_de_plazo:ntp_final_ausente') if vencido else dict(estado='pendiente',motivo='ntp_final_ausente')
    sensor,dc1=leer(finales[0]),leer(finales[1])
    try:filas=lineas_completas(base/'vigilante-vips.jsonl')
    except (OSError,ValueError) as e:
        return dict(estado='fallo',motivo='identidad_ilegible:'+type(e).__name__,
                    auditoria=auditar(sensor,dc1,dict(estado='indeterminado',problemas=[],insuficiencias=['archivo de identidad ilegible']),'vip_mismo_reloj'))
    ident=vip.validar(filas,desde,hasta)
    previa=auditar(sensor,dc1,dict(estado='valido'),'vip_mismo_reloj')
    tiempos=[x.get('wall_ns',0)/1e9 for x in filas if isinstance(x,dict) and x.get('equipo')=='vips']
    solo_extremo_final=(ident['estado']=='indeterminado' and not ident['problemas'] and
        ident['insuficiencias']==['cobertura de identidad incompleta'] and
        bool(tiempos) and tiempos[0]<=desde and tiempos[-1]<hasta)
    if solo_extremo_final and previa['estado']==APTO and not vencido:
        return dict(estado='pendiente',motivo='identidad_sin_extremo_final',lecturas=len(filas))
    val=auditar(sensor,dc1,ident,'vip_mismo_reloj')
    if val['estado']==APTO and not vencido:return dict(estado='apta',auditoria=val,lecturas=len(filas))
    if val['estado']==APTO:motivo='tanda_fuera_de_plazo:decision_tras_fin_tanda'
    elif solo_extremo_final and previa['estado']==APTO:motivo='tanda_fuera_de_plazo:identidad_sin_extremo_final'
    else:motivo='tanda_no_conforme'
    return dict(estado='fallo',motivo=motivo,auditoria=val,lecturas=len(filas))

class Procesos:
    def __init__(self,base,plan):self.base=base;self.plan=plan;self.ps={};self.files=[]
    def iniciar(self,role):
        spec=self.plan['trabajadores'][role]
        # Lista estructurada; los valores no pasan por interpolacion de shell.
        command=['ssh','-n','-o','BatchMode=yes','-o','ConnectTimeout=3',spec['host'],
                 shlex.join(['python3',spec['script'],'--rol',role,'--plan',spec['plan']])]
        if spec['host']=='localhost':command=['python3',spec['script'],'--rol',role,'--plan',spec['plan']]
        out=(self.base/(role+'.jsonl')).open('x');err=(self.base/(role+'.stderr')).open('x')
        self.files.extend([out,err]);self.ps[role]=subprocess.Popen(command,stdout=out,stderr=err,stdin=subprocess.DEVNULL)
    def comprobar(self,transcurrido):
        for role,proc in self.ps.items():
            rc=proc.poll()
            if rc not in (None,0):raise RuntimeError('proceso_fallido:'+role+':'+str(rc))
            if rc==0 and role in ('vigilante-sensor','vigilante-dc1','vigilante-vips') and transcurrido<200:
                raise RuntimeError('vigilante_finalizado_antes_de_cierre:'+role)
    def esperar_cierre(self,limite):
        for role,proc in self.ps.items():
            if proc.wait(timeout=max(.01,limite-time.time()))!=0:
                raise RuntimeError('cierre_proceso_no_cero:'+role)
    def parar(self,limite):
        # SIGTERM al SSH no demuestra parada remota. Cada trabajador tiene
        # plazo local; ademas se ejecuta parada por PID registrado en su carpeta.
        resultados=[]
        # Mantener SSH y stdout abiertos hasta que los trabajadores cierren
        # capturas y manifiestos. Cortar antes el canal pierde evidencia.
        from concurrent.futures import ThreadPoolExecutor
        def stop(spec):
            try:
                cmd=['ssh','-n','-o','BatchMode=yes','-o','ConnectTimeout=2',spec['host'],
                     shlex.join(['python3',spec['script'],'--rol','parar','--plan',spec['plan']])]
                if spec['host']=='localhost':cmd=['python3',spec['script'],'--rol','parar','--plan',spec['plan']]
                r=subprocess.run(cmd,capture_output=True,text=True,timeout=max(.01,min(8,limite-time.monotonic())))
                return dict(host=spec['host'],rc=r.returncode,stdout=r.stdout,stderr=r.stderr)
            except Exception as e:return dict(host=spec['host'],rc=124,error=str(e))
        unique={s['host']:s for s in self.plan['trabajadores'].values()}
        with ThreadPoolExecutor(max_workers=len(unique)) as pool:resultados=list(pool.map(stop,unique.values()))
        for proc in self.ps.values():
            if proc.poll() is None:proc.kill()
            try:proc.wait(timeout=max(.01,min(1,limite-time.monotonic())))
            except subprocess.TimeoutExpired:pass
        for f in self.files:f.close()
        return dict(ok=all(r['rc']==0 for r in resultados),resultados=resultados)

def ejecutar(base,procesos_factory=Procesos,reloj=None,preflight=precondiciones,cerrar=None):
    import ejecutar_supervision_c10 as sup
    import control_temporal_c10 as ct
    from vigia_v2 import Vigia
    from calendario_acotado import Reloj
    reloj=reloj or Reloj();base=Path(base);plan=validar(leer(base/'plan.json'))
    # La ausencia de cualquier condicion no consume ni abre el intento.
    preflight(plan,base,reloj.wall())
    with (base/'intento.lock').open('x') as f:f.write(str(os.getpid()))
    reloj.esperar(plan['t0'],plan['t0']+1)
    inicio_m=reloj.mono();inicio_w=reloj.wall();ps=procesos_factory(base,plan)
    guardar(base/'control.json',dict(tipo=TIPO,regla=REGLA,pid_supervisor=os.getpid(),iniciado_epoch=inicio_w))
    result=dict(aprobada=False,reintentos=0,perfiles=False,continuar_hora=False)
    class VigiaAcotada(Vigia):
        def parar(self,motivo):
            self.detenido=True
            raise RuntimeError('vigia:'+motivo)
    a=SimpleNamespace(control_tiempo_dir=str(base),registro=str(base/'vigia.jsonl'),invalidaciones=str(base/'invalidaciones.jsonl'))
    vigia=VigiaAcotada(a,reloj=reloj.wall)
    try:
        for role in plan['trabajadores']:ps.iniciar(role)
        inicializado=False;auditoria=False;espera=[]
        while reloj.wall()<plan['t0']+200:
            t=reloj.wall()-plan['t0']
            if reloj.mono()-inicio_m>=200:raise TimeoutError('plazo_observacion_monotonic')
            ps.comprobar(t)
            if not inicializado:
                # Mismo arranque vacio -> lectura integra -> comparacion ordinaria.
                obs=sup.vigilantes_sanos({k.replace('vigilante-',''):v for k,v in ps.ps.items() if k.startswith('vigilante-')},base,reloj.wall(),permitir_inicio=True)
                inicializado=all(x['estado']!='pendiente' for x in obs.values())
                if t>=3 and not inicializado:raise RuntimeError('plazo_inicio_vencido')
            else:
                sup.vigilantes_sanos({k.replace('vigilante-',''):v for k,v in ps.ps.items() if k.startswith('vigilante-')},base,reloj.wall())
            for role in ('ntp_sensor','ntp_dc1'):
                path=base/(role+'.jsonl')
                if path.exists():
                    for line in path.read_text().splitlines():
                        row=json.loads(line)
                        if row.get('tipo')=='final' and not (base/(role+'-final.json')).exists():guardar(base/(role+'-final.json'),row['resultado'])
            if not auditoria and t>=AUDITORIA_DESDE:
                d=decidir_tanda(base,plan,reloj.wall())
                espera.append(dict(t=round(t,6),estado=d['estado'],motivo=d.get('motivo'),lecturas=d.get('lecturas')))
                if d['estado']!='pendiente':
                    guardar(base/'auditoria-espera.json',dict(regla='espera_identidad_v1',desde_s=AUDITORIA_DESDE,limite_s=FIN_TANDA,
                        evaluaciones=len(espera),primera=espera[0],decision=espera[-1],lecturas_identidad=d.get('lecturas')))
                    if d.get('auditoria') is not None:guardar(base/'auditoria.json',d['auditoria'])
                    auditoria=True
                    if d['estado']!='apta':raise RuntimeError(d['motivo'])
            if inicializado and not vigia.control_temporal():raise RuntimeError('control_no_conforme')
            reloj.dormir(.1)
        if not auditoria:raise RuntimeError('tanda_ausente')
        ps.esperar_cierre(plan['t0']+204)
        from observacion_intervalos import auditar
        for role in ('sensor','dc1'):
            with (base/('vigilante-'+role+'.jsonl')).open() as f:
                observation=auditar((json.loads(l) for l in f),plan['t0']+8,plan['t0']+200,exigir_cierre=True)
            guardar(base/('cierre-vigilante-'+role+'.json'),observation)
            if not observation['ok']:raise RuntimeError('cierre_vigilante_no_conforme:'+role)
        if cerrar is None:
            from cierre_acotada import cerrar as cerrar
        result['cierre']=cerrar(base,plan,plan['t0']+CIERRE)
        if reloj.wall()>=plan['t0']+CIERRE or reloj.mono()-inicio_m>=CIERRE:raise RuntimeError('cierre_fuera_de_plazo')
        if result['cierre'].get('ok') is not True:raise RuntimeError('cierre_no_conforme')
        result['mediciones_conformes']=True
    except Exception as exc:
        guardar(base/'fallo.json',dict(motivo=str(exc),epoch=reloj.wall()))
        result['error']=str(exc)
    finally:
        try:result['parada']=ps.parar(inicio_m+MAXIMO)
        except Exception as exc:result['parada']=dict(ok=False,error=str(exc))
        result.update(inicio_epoch=inicio_w,fin_epoch=reloj.wall(),duracion_monotonic_s=reloj.mono()-inicio_m,duracion_wall_s=reloj.wall()-inicio_w)
        result['aprobada']=bool(result.get('mediciones_conformes') and result['parada']['ok'] and 0<=result['duracion_monotonic_s']<=MAXIMO and 0<=result['duracion_wall_s']<=MAXIMO)
        guardar(base/'resultado.json',result)
    return result

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('directorio',type=Path);a=p.parse_args()
    r=ejecutar(a.directorio);print(json.dumps(r));raise SystemExit(0 if r['aprobada'] else 3)
