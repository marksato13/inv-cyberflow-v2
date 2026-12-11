"""Presupuesto 49 h v3 (11-dic). Parte de v1 (08-dic, presupuesto-49h.json) y de v2 (10-dic) y cambia:

- temporales del cierre: la cota sin medir de v1/v2 (49 h x PCAP bruto/h = descomprimir todo) se sustituye
  por lo MEDIDO el 11-dic repitiendo el análisis de cierre sobre una copia de la hora del 07-dic
  (cierre-resumen.json): pico de la carpeta de trabajo por encima de sus salidas finales + pico de /tmp.
  Se escala por horas y por factor de carga y se multiplica por un margen de 2 (no linealidad no medida).
- CSV de V1: se mantienen las tasas de v2 (4,36 / 6,54 / 8,72 MB/h) tras revisarlas con 1429 h de su
  propio contenido (tasa-csv-20261211.json: máximo horario observado 5,49 MB/h; p95 30 días 5,04).
- libre de partida: medido tras la limpieza del grupo A (11-dic).
- bastión: todo en /srv/cf-datos (volumen_datos), sin segmentación (escenario tal cual) y con lectura
  incremental (RSS 18,9 MB a tamaño de 49 h, bench-vips-49h.json).

RESERVA (definición explícita): cabe si necesidad <= 0,8 x LIBRE DE PARTIDA del volumen donde se escribe,
es decir, al final de las 49 h queda al menos el 20 % del espacio que estaba libre al empezar. NO es el
20 % del tamaño total del disco; ese otro criterio se calcula aparte solo como referencia.
Uso: presupuesto_v3.py ../correccion-auditoria-eventos-2026-12-08/presupuesto-49h.json salida.json
"""
import json
import sys
from pathlib import Path

H = 49
GB = 1e9
v1 = json.load(open(sys.argv[1], encoding='utf-8'))
aqui = Path(__file__).parent
cierre = json.load(open(aqui / 'cierre-resumen.json', encoding='utf-8'))

TEMP_CIERRE_H = (cierre['pico_trabajo_bytes'] - cierre['final_trabajo_bytes']) + cierre['pico_tmp_sobre_inicio_bytes']
MARGEN_CIERRE = 2
K = {'media_hora': 1.0}                       # factor de carga respecto a la hora medida (v1)
gen_h = v1['escenarios_bruto_gb_h']
for e in gen_h:
    K[e] = gen_h[e] / gen_h['media_hora']
CSV_MB_H = {'media_hora': 4.36, 'p95_sostenido': 6.54, 'pico_sostenido': 8.72}
ANADIDOS_S1 = {
    'multilayer_v3_csv_v1': {e: CSV_MB_H[e] * H / 1000 for e in CSV_MB_H},
    'registros_v1_logrotate_cota': {'media_hora': 0.5, 'p95_sostenido': 0.65, 'pico_sostenido': 0.8},
    'journal': {'media_hora': 0.11, 'p95_sostenido': 0.2, 'pico_sostenido': 0.3},
}
LIBRE = {   # bytes libres medidos el 11-dic ~01:10 UTC tras la limpieza del grupo A (df -B1)
    'sensor1': dict(libre=136_662_634_496, total=207_953_018_880, volumen='/ (ubuntu-lv)'),
    'bastion_datos': dict(libre=79_627_137_024, total=83_953_082_368, volumen='/srv/cf-datos (sda3)'),
}
out = dict(horas=H, version=3,
           reserva=dict(regla='necesidad <= 0.8 x libre_de_partida', fraccion=0.2, base='libre_de_partida',
                        aclaracion='20 % del espacio LIBRE al empezar, no del tamaño total del disco'),
           temporales_cierre=dict(medido_bytes_por_hora=TEMP_CIERRE_H, margen=MARGEN_CIERRE,
                                  cota_v2_sustituida_gb={e: v1['equipos']['sensor1'][e]['partes_gb']['temporales_cierre_cota']
                                                         for e in gen_h}),
           equipos={})
for eq, clave, vol in (('sensor1', 'sensor1', 'sensor1'), ('bastion', 'bastion_tal_cual', 'bastion_datos')):
    L = LIBRE[vol]
    out['equipos'][eq] = dict(volumen=L['volumen'], libre_partida_gb=round(L['libre'] / GB, 3),
                              total_gb=round(L['total'] / GB, 3), escenarios={})
    for e in gen_h:
        partes = dict(v1['equipos'][clave][e]['partes_gb'])
        if eq == 'sensor1':
            partes['temporales_cierre_cota'] = None
            del partes['temporales_cierre_cota']
            partes['temporales_cierre_medido'] = round(H * TEMP_CIERRE_H * K[e] * MARGEN_CIERRE / GB, 3)
            for k, v in ANADIDOS_S1.items():
                partes[k] = round(v[e], 3)
        nec = round(sum(partes.values()), 3)
        lib = L['libre'] / GB
        out['equipos'][eq]['escenarios'][e] = dict(
            partes_gb=partes, necesidad_gb=nec, libre_necesario_gb=round(nec / 0.8, 3),
            queda_tras_49h_gb=round(lib - nec, 3), queda_pct_del_libre=round(100 * (lib - nec) / lib, 1),
            cabe_con_reserva=nec <= 0.8 * lib,
            referencia_20pct_del_total=dict(queda_gb=round(lib - nec, 3), minimo_gb=round(0.2 * L['total'] / GB, 3),
                                            cumple=lib - nec >= 0.2 * L['total'] / GB))
json.dump(out, open(sys.argv[2], 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
for eq, v in out['equipos'].items():
    for e, f in v['escenarios'].items():
        print(eq, e, 'nec', f['necesidad_gb'], 'queda', f['queda_tras_49h_gb'], f"({f['queda_pct_del_libre']} % del libre)",
              'cabe', f['cabe_con_reserva'], '| ref 20% total', f['referencia_20pct_del_total']['cumple'])
print('temporales cierre medidos MB/h', round(TEMP_CIERRE_H / 1e6, 2), 'cota v2', out['temporales_cierre']['cota_v2_sustituida_gb'])
