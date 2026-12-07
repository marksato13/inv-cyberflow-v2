"""Calendario prospectivo de UNA hora diagnostica integrada (no historico, no 49 h).

Sustituye, solo para esta hora, la cadena de tandas a 60 s / consultas a 4 s que el
ntpd de pfSense limito (RATE/KoD) el 07-dic. Se fija ANTES de ejecutar y no cambia
durante la ejecucion: el plan se registra con su SHA-256 y cada componente lo valida.

Unidades: segundos UTC (epoch). P = primera tanda previa; D = inicio de generacion.
"""
import math

TIPO = 'hora_integrada_v1'
REGLA = 'diagnostico_adquisicion_v3'           # auditoria de integridad por consulta (sin cambios)
PERIODO = 180                                  # una tanda cada 180 s
NTP = tuple(range(0, 113, 16))                 # 8 consultas por equipo, separadas 16 s
AUDITORIA_DESDE = 116                          # ultima consulta +112; la identidad debe cubrir +116
FIN_TANDA = 124                                # plazo de decision de cada tanda (8 s tras +116)
PREVIAS = 3                                    # tres tandas previas: P, P+180, P+360
DESDE_TRAS_P = 1080                            # D = P + 1080 (espacio para lanzar_v2.sh tras aprobar)
DURACION = 3600                                # generacion util [D, D+3600]
TANDAS_HORA = DURACION // PERIODO + 1          # D, D+180, ..., D+3600 (21)
MARGEN_FIN = 120                               # captura hasta fin del generador + 120 (lanzar_v2.sh)
VIGILANCIA_TRAS_H = FIN_TANDA + 33             # vigilantes hasta H+157 (como +201 tras +168 en la acotada)
ESPERA_VIGILANTES_TRAS_H = VIGILANCIA_TRAS_H + 3
OBSERVACION_TRAS_H = VIGILANCIA_TRAS_H - 1     # intervalo exigido a los vigilantes: [P, H+156]
DNS = tuple(range(30, DURACION, 60))           # 60 anclas DNS: D+30, D+90, ..., D+3570
TARDANZA_NTP = .05                             # presupuesto de despacho de cada consulta NTP
TARDANZA_DNS = 1.0                             # presupuesto de despacho de cada ancla (se registra)
GUARDA_NTPD_S = 2                              # 'minimum' por defecto de ntpd (discard)
PROMEDIO_NTPD_S = 8                            # 'average' por defecto de ntpd (discard)
FUENTES = {'sensor': dict(ip='10.10.60.46', dev='ens34', vip='10.10.60.1', daemon='10.10.60.11'),
           'dc1': dict(ip='10.10.10.46', dev='ens224', vip='10.10.10.1', daemon='10.10.10.20')}
ORIGEN_ANCLAS = '10.10.20.20'                  # gestion de Clientes: fuera de la poblacion P1-P6
POBLACION = tuple('10.10.20.%d' % i for i in range(21, 27))


def finitos(xs):
    return all(type(x) in (int, float) and math.isfinite(x) for x in xs)


def tandas_previas(p):
    return [p + k * PERIODO for k in range(PREVIAS)]


def tandas_hora(d):
    return [d + k * PERIODO for k in range(TANDAS_HORA)]


def derivados(p):
    """Todos los instantes del plan, derivados solo de P."""
    d = p + DESDE_TRAS_P
    h = d + DURACION
    pre = tandas_previas(p)
    hora = tandas_hora(d)
    return dict(p=p, desde=d, hasta=h, previas=pre, hora=hora,
                preflight_decidido_antes=pre[-1] + FIN_TANDA,
                anclas=[d + x for x in DNS], captura_hasta_prevista=h + MARGEN_FIN,
                vigilancia_hasta=h + VIGILANCIA_TRAS_H,
                espera_vigilantes_hasta=h + ESPERA_VIGILANTES_TRAS_H,
                observacion=[p, h + OBSERVACION_TRAS_H])


def consultas(p):
    """Instantes de todas las consultas NTP por equipo (identicos en ambos)."""
    x = derivados(p)
    return [t + o for t in x['previas'] + x['hora'] for o in NTP]


def comprobar_tasa(instantes, guarda=GUARDA_NTPD_S, promedio=PROMEDIO_NTPD_S):
    """Comprobacion offline conservadora frente a 'discard minimum/average' de ntpd.

    Exige separacion minima > guarda y que ningun par consecutivo quede por debajo del
    promedio (ntpd promedia exponencialmente los intervalos: si todos superan el
    promedio, la media tambien). No modela el daemon: la fuente es distinta.
    """
    gaps = [b - a for a, b in zip(instantes, instantes[1:])]
    return dict(consultas=len(instantes), separacion_min_s=min(gaps),
                ok=bool(gaps) and min(gaps) > guarda and min(gaps) >= promedio)


def comprobar_cobertura_dns(anclas, a, b):
    q = (b - a) / 4
    return dict(anclas=len(anclas), primera=anclas[0], ultima=anclas[-1],
                primer_cuarto_hasta=a + q, ultimo_cuarto_desde=b - q,
                ok=len(anclas) >= 30 and anclas[0] <= a + q and anclas[-1] >= b - q)


def validar(plan):
    """Valida el plan registrado; cualquier discrepancia con este contrato lo invalida."""
    esperado = dict(tipo=TIPO, regla=REGLA, periodo_s=PERIODO, ntp_s=list(NTP),
                    auditoria_desde_s=AUDITORIA_DESDE, fin_tanda_s=FIN_TANDA, previas=PREVIAS,
                    desde_tras_p_s=DESDE_TRAS_P, duracion_s=DURACION, dns_s=list(DNS),
                    vigilancia_tras_h_s=VIGILANCIA_TRAS_H, reintentos=0, continuar_49h=False,
                    fuentes=FUENTES, origen_anclas=ORIGEN_ANCLAS)
    for k, v in esperado.items():
        if plan.get(k) != v:
            raise ValueError('contrato_hora_invalido:' + k)
    p = plan.get('p')
    if not finitos([p]) or int(p) != p or p % 60:
        raise ValueError('p_invalido')
    x = derivados(p)
    if plan.get('desde_epoch') != x['desde'] or plan.get('hasta_epoch') != x['hasta']:
        raise ValueError('intervalo_generacion_distinto')
    if FIN_TANDA >= PERIODO or AUDITORIA_DESDE <= NTP[-1] or FIN_TANDA <= AUDITORIA_DESDE:
        raise ValueError('plazos_tanda_incoherentes')
    if not comprobar_tasa(consultas(p))['ok']:
        raise ValueError('tasa_ntp_incompatible')
    return plan


def verificar_offline(p, lanzar_s=420):
    """Holguras del calendario, calculadas antes de ejecutar.

    lanzar_s: tiempo que lanzar_v2.sh necesita desde su arranque hasta poder generar
    (archivador + sondas + guarda de 240 s); medido 304 s el 07-dic (sin modificar aqui).
    """
    x = derivados(p)
    inicio_lanzar = x['preflight_decidido_antes'] + 1
    holgura_lanzar = x['desde'] - inicio_lanzar - lanzar_s
    # Captura: arranque del archivador entre el inicio de lanzar_v2.sh y D-150 (PREVIO_S).
    peor = [comprobar_cobertura_dns(x['anclas'], a, x['captura_hasta_prevista'] + 15)
            for a in (inicio_lanzar, x['desde'] - 150)]
    tasa = comprobar_tasa(consultas(p))
    filas = dict(
        tandas_no_solapadas=FIN_TANDA < PERIODO,
        auditoria_tras_ultima_consulta=AUDITORIA_DESDE - NTP[-1],
        margen_decision_s=FIN_TANDA - AUDITORIA_DESDE,
        lanzar_cabe=holgura_lanzar >= 60, holgura_lanzar_s=holgura_lanzar,
        lanzar_exige_mas_de_300=x['desde'] - inicio_lanzar > 300,
        vigilantes_cubren_captura=x['vigilancia_hasta'] >= x['captura_hasta_prevista'] + 30,
        vigilantes_cubren_ultima_tanda=x['vigilancia_hasta'] >= x['hora'][-1] + FIN_TANDA + 30,
        tasa=tasa, cobertura_dns_peor_caso=peor,
        tandas_hora=len(x['hora']), consultas_por_equipo=len(consultas(p)))
    ok = (filas['tandas_no_solapadas'] and filas['lanzar_cabe'] and filas['lanzar_exige_mas_de_300']
          and filas['vigilantes_cubren_captura'] and filas['vigilantes_cubren_ultima_tanda']
          and tasa['ok'] and all(c['ok'] for c in peor))
    return dict(ok=ok, derivados=x, comprobaciones=filas)


def plan_base(p):
    x = derivados(p)
    return dict(tipo=TIPO, regla=REGLA, periodo_s=PERIODO, ntp_s=list(NTP),
                auditoria_desde_s=AUDITORIA_DESDE, fin_tanda_s=FIN_TANDA, previas=PREVIAS,
                desde_tras_p_s=DESDE_TRAS_P, duracion_s=DURACION, dns_s=list(DNS),
                vigilancia_tras_h_s=VIGILANCIA_TRAS_H, reintentos=0, continuar_49h=False,
                fuentes=FUENTES, origen_anclas=ORIGEN_ANCLAS, p=p,
                desde_epoch=x['desde'], hasta_epoch=x['hasta'])
