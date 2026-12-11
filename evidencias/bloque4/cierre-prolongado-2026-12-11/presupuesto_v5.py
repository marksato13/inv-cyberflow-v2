"""Recalcula la previsión de disco desde las evidencias publicadas, en bytes."""

import argparse
import hashlib
import json
from decimal import Decimal, ROUND_CEILING
from pathlib import Path


BASE = Path(__file__).resolve().parent.parent / 'preparacion-49h-2026-12-11'
GB = 10**9
MIB = 2**20


def leer(ruta):
    contenido = ruta.read_bytes()
    return json.loads(contenido, parse_float=Decimal), hashlib.sha256(contenido).hexdigest()


def bytes_gb(cantidad):
    return int((Decimal(cantidad) * GB).to_integral_value(rounding=ROUND_CEILING))


def calcular(anterior, despliegue, crecimiento):
    inventario = {entrada['equipo']: entrada['resultado'] for entrada in despliegue['equipos']}
    sensor = inventario['sensor1']['libre_bytes']
    bastion = inventario['bastion']['volumen']['comprobaciones']['espacio']['libre_mb'] * 10**6
    espacio = {'sensor1': sensor, 'bastion': bastion}
    equipos = {}
    for equipo, escenarios in anterior['equipos'].items():
        libre = espacio[equipo]
        reserva = (libre + 4) // 5  # entero hacia arriba, 20% del libre inicial
        presupuestos = {}
        for nombre, escenario in escenarios.items():
            partes = {k: bytes_gb(v) for k, v in escenario['partes_gb'].items()}
            if equipo == 'bastion':
                observado = partes.pop('gzip_coexistente_estimado')
                original = partes['vigilantes_sin_comprimir']
                # Previsión de salida casi incompresible más holgura operativa y metadatos.
                partes['gzip_coexistente_incompresible_provision'] = max(
                    observado, (original * 101 + 99) // 100 + 64 * MIB)
            total = sum(partes.values())
            assert total >= bytes_gb(escenario['necesidad_gb']), (equipo, nombre)
            presupuestos[nombre] = dict(
                partes_bytes=partes, necesidad_bytes=total,
                libre_necesario_con_reserva_bytes=(total * 5 + 3) // 4,
                margen_sobre_reserva_bytes=libre - reserva - total,
                cabe_segun_hipotesis=total <= libre - reserva,
            )
        equipos[equipo] = dict(libre_observado_bytes=libre, reserva_bytes=reserva,
                              escenarios=presupuestos)
    return dict(
        version=5, horizonte_de_presupuesto_h=anterior['horas'],
        aprobacion_operativa='pendiente', autoriza_ejecucion=False,
        equipos=equipos,
        crecimiento_en_reposo_bytes_h={
            'eve_v2': float(crecimiento['eve_bytes_h']),
            'csv_v1': float(crecimiento['csv_bytes_h']),
        },
        controles_pendientes=[
            'Medir crecimiento de otros servicios por montaje y refrescar la capacidad libre.',
            'Medir coexistencia de PCAP originales/en cola y comprimidos, spill, temporales concurrentes y drenaje.',
            'Validar el techo operativo de escritura por intervalo y la autentica secuencia de cierre.',
        ],
        limites=[
            'Tasas de reposo medidas; no son estimaciones de pico. Se mantienen las partidas v4 de Sensor1.',
            'Bastion: libre redondeado hacia abajo a partir del df publicado en MB.',
            'Gzip: se prevé 101% del original más 64 MiB. Provisión presupuestaria, no garantía de cuota.',
            'Se cuentan EVE fuente y copia, originales de vigilantes y gzip, así como temporales heredados.',
            'Reconciliar cualquier volumen adicional por encima de las partidas con medición y reserva positiva.',
        ],
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--evidencia', type=Path, default=BASE)
    args = parser.parse_args()
    archivos = ('presupuesto-49h-v4.json', 'verificacion-despliegue.json', 'crecimiento-proyeccion.json')
    entradas = [leer(args.evidencia / nombre) for nombre in archivos]
    resultado = calcular(*(contenido for contenido, _ in entradas))
    resultado['entradas_sha256'] = {nombre: entrada[1] for nombre, entrada in zip(archivos, entradas)}
    print(json.dumps(resultado, indent=2, sort_keys=True))


if __name__ == '__main__':
    main()
