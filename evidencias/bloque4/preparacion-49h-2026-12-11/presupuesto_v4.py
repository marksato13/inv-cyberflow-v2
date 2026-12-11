"""Presupuesto prospectivo; conserva la cota antigua del cierre hasta medir la escala.

No certifica 49 h. CSV por factor de carga, coexistencia original+gzip y reserva
del 20 % del libre inicial. Las tasas son escenarios, no cuantiles nuevos medidos.
"""
import argparse
import json
from pathlib import Path


def calcular(v1, libre, compresion):
    horas = 49
    tasas = v1['escenarios_bruto_gb_h']
    ratio = max(x['comprimido']['bytes'] / x['original']['bytes']
                for x in compresion['ficheros'].values())
    r = dict(version=4, horas=horas, csv_base_mb_h=4.25,
             reserva=dict(fraccion=0.2, base='libre_al_iniciar', regla='necesidad <= 0.8 * libre'),
             compresion=dict(ratio_peor_observado=ratio,
                 tratamiento='se mantiene todo el original y se suma el gzip durante el cierre',
                 limite='ratio observado, no cota universal de compresibilidad'), equipos={})
    for equipo, clave in [('sensor1', 'sensor1'), ('bastion', 'bastion_tal_cual')]:
        escenarios = {}
        for nombre, tasa in tasas.items():
            factor = tasa / tasas['media_hora']
            partes = dict(v1['equipos'][clave][nombre]['partes_gb'])
            if equipo == 'sensor1':
                partes['csv_v1'] = 4.25 * factor * horas / 1000
                # Provisiones heredadas: no se presentan como nuevas mediciones.
                partes['registros_v1_provision_heredada'] = {'media_hora': .5, 'p95_sostenido': .65, 'pico_sostenido': .8}[nombre]
                partes['journal_provision_heredada'] = {'media_hora': .11, 'p95_sostenido': .2, 'pico_sostenido': .3}[nombre]
            else:
                partes['gzip_coexistente_estimado'] = partes['vigilantes_sin_comprimir'] * ratio
            necesidad = sum(partes.values())
            espacio = libre[equipo] / 1e9
            escenarios[nombre] = dict(factor_carga=factor, csv_mb_h=4.25 * factor if equipo == 'sensor1' else None,
                partes_gb=partes, necesidad_gb=necesidad, libre_inicial_gb=espacio,
                restante_gb=espacio-necesidad, cabe_segun_hipotesis=necesidad <= .8 * espacio,
                aceptacion_operativa='pendiente')
        r['equipos'][equipo] = escenarios
    r['limites'] = [
        'La cota original de temporales se conserva: la primera medicion carece de evidencia suficiente y las escalas posteriores fallaron.',
        'La repeticion corregida esta separada; no se sustituye su resultado por una extrapolacion.',
        'El crecimiento del EVE se incluye en la partida heredada y su nueva tasa en reposo se documenta aparte.',
        'Las provisiones de journal y logs no son cotas verificadas de crecimiento de todos los servicios.',
        'No se han iniciado ni autorizado las 49 h.']
    return r


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--v1', type=Path, required=True)
    ap.add_argument('--entradas', type=Path, required=True)
    a = ap.parse_args()
    entradas = json.loads(a.entradas.read_text())
    print(json.dumps(calcular(json.loads(a.v1.read_text()), entradas['libre_bytes'], entradas['compresion']), indent=2))
