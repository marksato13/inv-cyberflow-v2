"""Presupuesto 49 h v2 (08-dic): parte del presupuesto publicado (presupuesto-49h.json) y añade lo
que faltaba en Sensor1: multilayer-v3.csv (V1), registros V1 con logrotate, journal; y aplica la
liberación propuesta (limpieza verificada + traslado a archivo). Regla de reserva igual que v1:
cabe si lo que queda tras las 49 h >= 20 % del libre de partida, es decir necesidad <= 0,8 x libre.
Uso: presupuesto_v2.py presupuesto-49h.json libre.json salida.json"""
import json, sys

v1 = json.load(open(sys.argv[1], encoding='utf-8'))
libre = json.load(open(sys.argv[2], encoding='utf-8'))   # {"sensor1": {...}, "bastion": {...}}
H = 49
# Añadidos Sensor1 (GB en 49 h) por escenario
csv_mb_h = {'media_hora': 4.36, 'p95_sostenido': 4.36 * 1.5, 'pico_sostenido': 4.36 * 2}
anadidos = {
    'multilayer_v3_csv_v1': {k: round(v * H / 1000, 3) for k, v in csv_mb_h.items()},
    # logrotate: motor_decision.log y ciclos.jsonl (maxsize 200M, rotate 14, gz) y feed-v2 (200M, 14):
    # cota de crecimiento hasta su régimen estacionario
    'registros_v1_logrotate_cota': {'media_hora': 0.5, 'p95_sostenido': 0.65, 'pico_sostenido': 0.8},
    # journal: 2,3 GB en 44 días (~2,2 MB/h); tope de journald por defecto 4 GB
    'journal': {'media_hora': 0.11, 'p95_sostenido': 0.2, 'pico_sostenido': 0.3},
}
out = {'horas': H, 'reserva_regla': 'necesidad <= 0.8 x libre de partida', 'equipos': {}}
for eq, clave_v1, extra in (('sensor1', 'sensor1', True), ('bastion', 'bastion_con_segmentos_gz', False),
                            ('bastion_tal_cual', 'bastion_tal_cual', False)):
    host = 'sensor1' if eq == 'sensor1' else 'bastion'
    L = libre[host]
    out['equipos'][eq] = {}
    for esc, d in v1['equipos'][clave_v1].items():
        partes = dict(d['partes_gb'])
        if extra:
            for k, v in anadidos.items():
                partes[k] = v[esc]
        nec = round(sum(partes.values()), 3)
        fila = {'partes_gb': partes, 'necesidad_gb': nec, 'libre_necesario_gb': round(nec / 0.8, 3)}
        for fase, lib in (('hoy', L['hoy']), ('tras_limpieza', L['hoy'] + L['limpieza']),
                          ('tras_limpieza_y_archivo', L['hoy'] + L['limpieza'] + L['archivo'])):
            fila[fase] = {'libre_gb': round(lib, 3), 'queda_tras_49h_gb': round(lib - nec, 3),
                          'falta_gb': round(max(0.0, nec / 0.8 - lib), 3), 'cabe_con_reserva': nec <= 0.8 * lib}
        out['equipos'][eq][esc] = fila
json.dump(out, open(sys.argv[3], 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
for eq, v in out['equipos'].items():
    for esc, f in v.items():
        print(eq, esc, 'nec', f['necesidad_gb'], '| falta hoy', f['hoy']['falta_gb'], '| tras limpieza',
              f['tras_limpieza']['falta_gb'], '| tras archivo', f['tras_limpieza_y_archivo']['falta_gb'])
