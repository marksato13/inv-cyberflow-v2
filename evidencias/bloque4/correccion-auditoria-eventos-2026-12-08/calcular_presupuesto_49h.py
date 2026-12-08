"""Presupuesto de 49 h por equipo a partir de lo medido en HORA-INT-20261207 y del estado de los equipos
el 2026-12-08 ~02:10 UTC (df/free/du de solo lectura). No usa solo el promedio de 0,409 GB/h: proyecta tres
escenarios de carga (media de la hora, p95 por minuto sostenido y pico por minuto sostenido), porque el
programa de 49 h tiene niveles mas altos que el programa diagnostico de la hora (todo en nivel 'base').

Uso: python calcular_presupuesto_49h.py  ->  escribe presupuesto-49h.json junto a este fichero.
"""
import json
from pathlib import Path

H = 49
GB = 1e9
MB = 1e6

# --- medido en la hora (capturas/<ID>/volumen.jsonl y manifiesto.json de Sensor1) ---
GEN_PCAP_BRUTO_H = 416_510_304          # 60 minutos de generacion
PCAP_MIN_P95 = 12_428_374               # bytes brutos por minuto (73 minutos de captura)
PCAP_MIN_MAX = 19_077_227
PCAP_BRUTO_RUN, PCAP_GZ_RUN = 471_205_414, 191_862_808   # en disco se guarda .pcap.gz
GEN_EVE_H, EVE_MIN_MAX = 16_316_145, 360_527
EVE_COPIA_RUN = 18_338_737              # copia de EVE dentro de capturas/<ID>/eve
PRUEBA_RUN = 110_042_264                # pruebas/<ID> (registros, extraccion, conciliacion...)
PRUEBA_PARTES = dict(extremo_pcap=53_455_933, control_temporal=34_180_196, suricata_stats=4_953_061,
                     sondeo_span=942_806)
EVE_V2_ACTUAL = 1_968_728_916           # /var/log/suricata/v2/eve.json, sin rotacion automatica
EVE_V2_REPOSO_60S = 90_873
CIERRE_RSS_MAX = 201 * MB               # analisis-salida.txt (Maximum resident set size)

# --- bastion (VM-GESTION): run dir de la hora ---
VIGILANTES_H = dict(vips=21_479_575, sensor=4_550_467, dc1=4_514_532, preflight_delta=764_886)
VIGILANTES_GZ_H = dict(vips=359_517, sensor=384_536, dc1=383_599)
OTROS_RUN_BASTION = 433_193 + 942_806   # servidor-http-80 + sondeo-span
COPIAS_BASTION = 2                       # revisiones/<hora> y ejecuciones/<ID>/control-temporal
AUDITOR_49H_POR_REGISTRO = 4_414_401 + 1_047_506 + 11_188   # prueba de 49 h (tramos.gz + indice + estado)
AUDITOR_REGISTROS_CON_SPAM = 2           # system.log de A y B; ntpd.log es despreciable

# --- otros equipos, por hora ---
DC1_H = 6_854_522                        # revisiones de DC1 (anclas DNS) de la hora, cota
CLIENTES_H = 2_315_624
SRVDMZ_H = 53_455_933 + 171

ESTADO = {   # bytes libres, RAM disponible, vCPU (2026-12-08 ~02:10 UTC)
    'bastion': dict(disco_libre=952_270_848, disco_total=19_817_906_176, ram_total=2_069_471_232,
                    ram_disponible=1_369_927_680, swap_usado=506_986_496, vcpu=2),
    'sensor1': dict(disco_libre=110_707_286_016, disco_total=186_815_037_440, ram_total=8_326_553_600,
                    ram_disponible=6_637_154_304, swap_usado=474_480_640, vcpu=4),
    'dc1': dict(disco_libre=34_627_985_408, disco_total=39_749_976_064, ram_total=4_112_351_232,
                ram_disponible=1_496_805_376, swap_usado=524_288, vcpu=2),
    'clientes': dict(disco_libre=4_589_047_808, disco_total=14_130_044_928, ram_total=2_062_659_584,
                     ram_disponible=1_637_875_712, swap_usado=0, vcpu=2),
    'srvdmz': dict(disco_libre=26_170_761_216, disco_total=35_093_504_000, ram_total=2_063_048_704,
                   ram_disponible=1_592_741_888, swap_usado=0, vcpu=1),
}
RESERVA = 0.20   # fraccion del disco libre que debe quedar al final


def escenarios():
    return {'media_hora': GEN_PCAP_BRUTO_H, 'p95_sostenido': PCAP_MIN_P95 * 60, 'pico_sostenido': PCAP_MIN_MAX * 60}


def calcular():
    gz = PCAP_GZ_RUN / PCAP_BRUTO_RUN
    out = dict(horas=H, reserva_final=RESERVA, ratio_gz_pcap=round(gz, 4), escenarios_bruto_gb_h={}, equipos={})
    for nombre, bruto_h in escenarios().items():
        k = bruto_h / GEN_PCAP_BRUTO_H   # factor de carga respecto a la hora medida
        out['escenarios_bruto_gb_h'][nombre] = round(bruto_h / GB, 3)
        s1 = dict(capturas_pcap_gz=H * bruto_h * gz,
                  eve_v2_crecimiento=H * max(GEN_EVE_H * k, EVE_MIN_MAX * 60 if nombre == 'pico_sostenido' else 0),
                  eve_copia_en_capturas=H * EVE_COPIA_RUN * k,
                  pruebas_registros=H * (PRUEBA_PARTES['extremo_pcap'] * k + PRUEBA_PARTES['control_temporal']
                                         + PRUEBA_PARTES['suricata_stats'] + PRUEBA_PARTES['sondeo_span']),
                  pruebas_resto=H * (PRUEBA_RUN - sum(PRUEBA_PARTES.values())) * k,
                  temporales_cierre_cota=H * bruto_h)   # no medido: cota si el cierre descomprimiera todo
        bas_sin = dict(vigilantes_sin_comprimir=COPIAS_BASTION * H * sum(VIGILANTES_H.values()),
                       otros=H * OTROS_RUN_BASTION * k, auditor_eventos=AUDITOR_REGISTROS_CON_SPAM * AUDITOR_49H_POR_REGISTRO)
        bas_gz = dict(bas_sin, vigilantes_sin_comprimir=0,
                      vigilantes_gz_por_hora=COPIAS_BASTION * H * (sum(VIGILANTES_GZ_H.values()) + VIGILANTES_H['preflight_delta']))
        equipos = dict(sensor1=s1, bastion_tal_cual=bas_sin, bastion_con_segmentos_gz=bas_gz,
                       dc1=dict(anclas=H * DC1_H * k), clientes=dict(generador=H * CLIENTES_H * k),
                       srvdmz=dict(extremo=H * SRVDMZ_H * k))
        for eq, partes in equipos.items():
            est = ESTADO['bastion' if eq.startswith('bastion') else eq]
            total = sum(partes.values())
            queda = est['disco_libre'] - total
            out['equipos'].setdefault(eq, {})[nombre] = dict(
                partes_gb={p: round(v / GB, 3) for p, v in partes.items()}, total_gb=round(total / GB, 3),
                libre_gb=round(est['disco_libre'] / GB, 3), queda_gb=round(queda / GB, 3),
                cabe_con_reserva=queda >= RESERVA * est['disco_libre'])
    out['memoria'] = {eq: dict(ram_total_gb=round(e['ram_total'] / GB, 2), ram_disponible_gb=round(e['ram_disponible'] / GB, 2),
                               swap_usado_gb=round(e['swap_usado'] / GB, 2), vcpu=e['vcpu']) for eq, e in ESTADO.items()}
    out['memoria']['sensor1']['cierre_rss_1h_gb'] = round(CIERRE_RSS_MAX / GB, 3)
    out['memoria']['bastion']['lectura_integra_vigilante_vips_49h_gb'] = round(H * VIGILANTES_H['vips'] / GB, 3)
    out['memoria']['bastion']['auditor_eventos_pico_por_consulta_mb'] = 1.03
    out['notas'] = [
        'EVE v2 de Sensor1 ya ocupa %.2f GB y crece %.1f MB/h en reposo sin rotacion automatica.' % (EVE_V2_ACTUAL / GB, EVE_V2_REPOSO_60S * 60 / MB),
        'temporales_cierre_cota no esta medido: el cierre de la hora no registro el pico de disco; es la cota si descomprimiera todo.',
        'El bastion no cabe tal cual: los vigilantes escriben %.1f MB/h sin comprimir y hay dos copias; '
        'hora_integrada lee vigilante-vips.jsonl entero en cada comprobacion (%.2f GB a las 49 h).' % (sum(VIGILANTES_H.values()) / MB, H * VIGILANTES_H['vips'] / GB),
    ]
    return out


if __name__ == '__main__':
    r = calcular()
    (Path(__file__).with_name('presupuesto-49h.json')).write_text(json.dumps(r, indent=1, ensure_ascii=False) + '\n', encoding='utf-8')
    for eq, v in r['equipos'].items():
        print(eq, {k: (x['total_gb'], x['queda_gb'], x['cabe_con_reserva']) for k, x in v.items()})
