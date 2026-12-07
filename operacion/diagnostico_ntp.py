"""AdquisiciÃƒÆ’Ã‚Â³n diagnÃƒÆ’Ã‚Â³stica ÃƒÆ’Ã‚Â­ntegra; no certifica cotas fÃƒÆ’Ã‚Â­sicas ni C10."""
import copy
import struct

MODO = "diagnostico_adquisicion_v3"
APTO = "integra_sin_cota_fisica"


def validar(m, ip):
    from sondar_ntp_kernel import comparar_adquisiciones, ntp_sello
    r = copy.deepcopy(m)
    motivos = []
    if 'asociacion_tx' in m and m['asociacion_tx'] != 'unica_por_peticion':
        motivos.append('asociacion_tx:'+str(m['asociacion_tx']))
    try:
        a, b = m['adquisicion_inicio_ns'], m['adquisicion_fin_ns']
        if any(not isinstance(x, list) or len(x) != 3 or
               any(type(v) is not int or v < 0 for v in x) or x[2] < x[0] for x in (a, b)):
            raise ValueError('triples_invalidos')
        c = comparar_adquisiciones(a, b)
        r['comparacion_relojes'] = c
        if c['delta_raw_intervalo_ns'][0] <= 0 or b[1] <= a[1]:
            motivos.append('orden_adquisicion_invalido')
        if c['estado'] == 'discontinuidad_demostrada':
            motivos.append('exceso_operativo_demostrado_50us')
        p, q = bytes.fromhex(m['consulta_hex']), bytes.fromhex(m['respuesta_hex'])
        if len(p) != 48 or len(q) < 48 or m['envio_bytes'] != 48:
            raise ValueError('longitud_o_envio_invalido')
        if m['destino'] != [ip, 123] or m['origen'] != [ip, 123]:
            motivos.append('origen_destino_invalido')
        if (m['flags_rx'] & 40 or m['flags_tx'] & 40 or
            not bytes.fromhex(m['paquete_tx_hex']).endswith(p)):
            motivos.append('truncamiento_o_tx_no_asociado')
        if p[0] != 0x23 or p[40:48] != ntp_sello(a[1]):
            motivos.append('consulta_no_asociada')
        if q[0] & 7 != 4 or (q[0] >> 3) & 7 != 4 or q[0] >> 6 == 3 or not 1 <= q[1] <= 15:
            motivos.append('protocolo_version_modo_leap_stratum')
        if q[24:32] != p[40:48]:motivos.append('originate_no_coincide')
        if q[32:40] == bytes(8) or q[40:48] == bytes(8):motivos.append('marcas_servidor_ausentes')
        def ns(raw):
            s, f = struct.unpack('!II', raw)
            return (s-2208988800)*10**9 + (f*10**9)//2**32
        t1, t4 = m['tx_kernel_ns'], m['rx_kernel_ns']
        t2, t3 = ns(q[32:40]), ns(q[40:48])
        if type(t1) is not int or type(t4) is not int:raise ValueError('marcas_kernel_ausentes')
        if not a[1] <= t1 <= t4 <= b[1]:motivos.append('orden_local_invalido')
        if not 0 <= t3-t2 <= 100000000:motivos.append('procesamiento_invalido')
        if not 0 <= (t4-t1)-(t3-t2) <= 800000000:motivos.append('retardo_invalido')
        if 'error' in m:motivos.append('error_adquisicion_conservado')
        r.update(stratum=q[1], refid_hex=q[12:16].hex(), leap=q[0] >> 6,
                 t1_usuario_ns=a[1], t4_usuario_ns=b[1],
                 t1_raw_ns=(a[0]+a[2])//2, t4_raw_ns=(b[0]+b[2])//2,
                 mitad_local_epoch=(t1+t4)/2e9,
                 retardo_red_ms=((t4-t1)-(t3-t2))/1e6,
                 diferencias_observadas_ns=[t3-t4, t2-t1],
                 intervalo_fisico_ns=None, cota_deriva_fisica=None,
                 incertidumbre='no_acotada_fisicamente',
                 brackets_ns=[a[2]-a[0], b[2]-b[0]],
                 adquisicion_incierta=c['estado']=='insuficiente')
    except (KeyError, ValueError, TypeError, IndexError, struct.error) as exc:
        motivos.append('evidencia_invalida:'+str(exc))
    r.update(regla=MODO, motivos=motivos, estado_adquisicion='rechazada' if motivos else APTO)
    return r


def auditar(sensor, dc1, identidad, modo):
    resultados, motivos, adyacencias = {}, [], {}
    for nombre, datos, ip in [('sensor1', sensor, '10.10.60.1'), ('dc1', dc1, '10.10.10.1')]:
        filas = datos.get('muestras') if isinstance(datos, dict) else None
        if not isinstance(filas, list):filas=[]
        rs=[validar(m, ip) if isinstance(m, dict) else {'estado_adquisicion':'rechazada','original':m} for m in filas]
        resultados[nombre]=rs
        if (not isinstance(datos,dict) or datos.get('referencia')!=ip or len(filas)!=8 or
            [m.get('i') if isinstance(m,dict) else None for m in filas]!=list(range(8))):
            motivos.append(nombre+':integridad_o_denominador')
        if any(m['estado_adquisicion']!=APTO for m in rs):motivos.append(nombre+':consulta_invalida')
        adyacencias[nombre] = []
        for a,b in zip(rs,rs[1:]):
            if a['estado_adquisicion']==b['estado_adquisicion']==APTO:
                x,y=a['adquisicion_fin_ns'],b['adquisicion_inicio_ns']
                lo,hi,w=y[0]-x[2],y[2]-x[0],y[1]-x[1]
                adyacencias[nombre].append({'indices':[a['i'],b['i']], 'raw_ns':[lo,hi], 'residual_ns':[w-hi,w-lo], 'cota_fisica':None})
            if a['estado_adquisicion']==b['estado_adquisicion']==APTO and (
                b['adquisicion_inicio_ns'][0]<=a['adquisicion_fin_ns'][2] or
                b['t1_usuario_ns']<=a['t4_usuario_ns']):motivos.append(nombre+':orden_entre_consultas')
    if modo!='vip_mismo_reloj' or not isinstance(identidad,dict) or identidad.get('estado')!='valido':
        motivos.append('identidad_no_acreditada')
    estados={(m.get('stratum'),m.get('refid_hex')) for rs in resultados.values() for m in rs}
    if len(estados)!=1 or any(None in x for x in estados):motivos.append('identidad_ntp_no_uniforme')
    pares = []
    for a in resultados['sensor1']:
        for b in resultados['dc1']:
            if a['estado_adquisicion']==b['estado_adquisicion']==APTO:
                separacion=abs(a['mitad_local_epoch']-b['mitad_local_epoch'])
                if separacion <= .02:
                    x,y=a['diferencias_observadas_ns'],b['diferencias_observadas_ns']
                    pares.append({'sensor_i':a['i'],'dc1_i':b['i'],'separacion_s':separacion,
                                  'diferencias_algebraicas_ns':[x[0]-y[1],x[1]-y[0]],
                                  'intervalo_fisico_ns':None})
    return {'regla':MODO,'estado':'indeterminado' if motivos else APTO,
            'fallos':[], 'insuficiencias':motivos,'consultas':resultados,
            'denominador_por_equipo':8, 'adyacencias':adyacencias, 'pares_observados':pares,
            'seleccion_minimo':False, 'pares_requeridos_para_integridad':False, 'comparacion':{'identidad_vips':identidad,'modo':modo},
            'estado_tanda':'cota_fisica_no_acreditada', 'atribucion_causal':'indeterminada',
            'intervalo_fisico_ns':None,'puerta_025':'no_aplicable_a_integridad',
            'c10_formal':'no_evaluado_ni_modificado'}
