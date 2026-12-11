"""Evalúa instantáneas EVE sin iniciar captura ni tocar servicios."""
import argparse
from decimal import Decimal
import json
from pathlib import Path


def evaluar(plan, anterior, actual):
    razones = []
    lapso = Decimal(str(actual['monotono_s'])) - Decimal(str(anterior['monotono_s']))
    if not lapso.is_finite() or lapso <= 0 or lapso > Decimal(str(plan['max_hueco_s'])):
        razones.append('seguimiento_fuera_de_cadencia')
    if not actual['presente']:
        razones.append('eve_ausente')
    else:
        if (actual['dispositivo'], actual['inodo']) != (anterior['dispositivo'], anterior['inodo']):
            razones.append('identidad_eve_cambio')
        if actual['bytes'] < anterior['bytes'] or actual['bytes'] < actual['offset_completo']:
            razones.append('eve_truncado')
        if actual['offset_completo'] < anterior['offset_completo'] or not actual['ancla_anterior_ok']:
            razones.append('continuidad_lector_perdida')
        if lapso.is_finite() and lapso > 0:
            crecimiento = Decimal(actual['bytes'] - anterior['bytes']) / lapso
            if crecimiento > Decimal(plan['max_eve_bytes_s']):
                razones.append('crecimiento_eve_supera_envolvente')
    if not actual['seguidor_activo'] or actual['stats_edad_s'] is None:
        razones.append('seguidor_o_stats_ausente')
    elif not 0 <= actual['stats_edad_s'] <= plan['stats_max_edad_s']:
        razones.append('stats_fuera_de_guarda')
    if actual['servicio_reinicio'] or actual['continuidad_archivo_ok'] is not True:
        razones.append('cambio_servicio_o_archivo')
    umbrales = {}
    for nombre, montaje in plan['montajes'].items():
        reserva = (montaje['libre_inicial_bytes'] + 4) // 5
        observacion = actual['montajes'][nombre]
        sumandos = ['libre_bytes', 'restante_bytes', 'temporales_adicionales_bytes', 'drenaje_bytes']
        if any(type(observacion[k]) is not int or observacion[k] < 0 for k in sumandos):
            raise ValueError('medición o previsión inválida en ' + nombre)
        umbral = reserva + sum(observacion[k] for k in sumandos[1:])
        umbrales[nombre] = dict(reserva_bytes=reserva, umbral_bytes=umbral, libre_bytes=observacion['libre_bytes'])
        if observacion['libre_bytes'] < umbral:
            razones.append(nombre + ':reserva_insuficiente')
    return dict(decision='parar_y_conservar' if razones else 'continuidad_observada',
                razones=razones, montajes=umbrales)


if __name__ == '__main__':
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('entrada', type=Path)
    a = ap.parse_args()
    r = evaluar(**json.loads(a.entrada.read_bytes()))
    print(json.dumps(r, indent=2))
    raise SystemExit(3 if r['razones'] else 0)
