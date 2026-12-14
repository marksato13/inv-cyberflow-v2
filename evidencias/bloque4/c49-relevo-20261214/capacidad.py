"""Comprobación previa de cabida, sin crear un contrato ni habilitar tráfico."""
import json
from pathlib import Path
import sys

def dimensionar(f, libres, pago):
    if set(libres) != set(f.PISOS) or pago['coste'] != f.IMAGEN or pago['verificada'] is not True:
        raise ValueError('faltan montajes o pago')
    if any(type(n) is not int or n < 0 for n in libres.values()):
        raise ValueError('lectura inválida')
    bases = dict(libres, sensor1=pago['libre_previo'])
    datos = f.calcular(bases)
    salida = {}
    for k, m in datos.items():
        pagado = pago['coste'] if k == 'sensor1' else 0
        pendiente = m['pico'] - pagado
        minimo = pendiente + m['reserva'] if pagado else m['libre_necesario']
        if pagado and m['reserva'] != pago['reserva']:
            raise ValueError('reserva de Sensor1')
        salida[k] = dict(libre=libres[k], provision=pendiente, pagado=pagado,
                        reserva=m['reserva'], margen=libres[k]-m['reserva']-pendiente,
                        minimo=minimo, deficit=max(0, minimo-libres[k]))
    return salida

if __name__ == '__main__':
    root=Path(__file__).resolve().parent
    sys.path.insert(0,str(next(p for p in root.parents if (p/'operacion/fases_v2.py').is_file())/'operacion'))
    import fases_v2
    d=json.loads((root/'lecturas.json').read_bytes())
    x=dimensionar(fases_v2,d['libres'],d['pago'])
    if x!=d['saldos']:
        raise SystemExit('Discrepancia de presupuesto')
    print(json.dumps(x,indent=2,sort_keys=True))
    print('Montajes sin capacidad suficiente', [k for k,r in x.items() if r['deficit']])
