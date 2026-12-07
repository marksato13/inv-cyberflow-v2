"""C10 de las 60 anclas DNS de la hora integrada, con los evaluadores vigentes y sin cambiarlos.

Corre en Sensor1 DESPUES de cerrar_v2.sh. No modifica el dictamen de la ejecucion: escribe en
pruebas/<ID>/anclas-c10/ un directorio P' de nombre <ID> con su cobertura y su contraste DNS, y
evalua revisar_criterios.c10(P', E, G, CAP) con E, G y CAP de la propia ejecucion (relojes,
manifiesto de captura completo). Referencia DC1: PCAP propio de las anclas (captura_anclas_dc1).
Referencia Sensor1: los PCAP del archivador de la hora, poblacion {10.10.20.20}.
"""
import argparse
import json
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / 'captura')); sys.path.insert(0, str(RAIZ / 'operacion'))

from calendario_hora import DNS, ORIGEN_ANCLAS  # noqa: E402


def guardar(path, dato):
    with Path(path).open('x', encoding='utf-8') as f:
        json.dump(dato, f, ensure_ascii=False, indent=1)


def evaluar(s1, ejecucion, anclas, dc1_pcap, dc1_manifiesto):
    import contraste_dns as dns
    import cobertura_v2 as cobertura
    import revisar_criterios as criterios
    from integridad_captura import manifiesto_valido
    P = Path(s1) / 'pruebas' / ejecucion; CAP = Path(s1) / 'capturas' / ejecucion
    E, G = P / 'registros', P / 'generador' / ejecucion
    salida = P / 'anclas-c10'; Pa = salida / ejecucion
    Pa.mkdir(parents=True)
    tx = [json.loads(l) for l in Path(anclas).read_text(encoding='utf-8').splitlines() if l.strip()]
    errores = [t['transaccion_id'] for t in tx if t.get('error')]
    validas = [t for t in tx if not t.get('error')]
    m = json.loads(Path(dc1_manifiesto).read_text())
    dc1_integra = manifiesto_valido(m, Path(dc1_pcap))
    dns.ILEGIBLES.clear(); pop = {ORIGEN_ANCLAS}
    rutas = sorted(list((CAP / 'pcap').glob('*.pcap')) + list((CAP / 'pcap').glob('*.pcap.gz')), key=lambda p: p.name)
    sensor = dns.leer_pcap(rutas, pop)
    dc = dns.leer_pcap([Path(dc1_pcap)], pop)
    contraste = dns.contrastar(validas, dc, sensor, dc, [(m['inicio'], m['fin'])], [], False)
    contraste['origen_registro_dc1'] = 'proyeccion_del_pcap_de_anclas_no_referencia_adicional'
    contraste['ilegibles'] = list(dns.ILEGIBLES)
    cob = cobertura.medir(CAP, validas)
    (Pa / 'cobertura').mkdir(); guardar(Pa / 'cobertura' / 'cobertura.json', cob)
    guardar(Pa / 'calidad-contraste-dns.json', contraste)
    c10 = criterios.c10(Pa, E, G, CAP)
    ok = (len(tx) == len(DNS) and not errores and dc1_integra and c10.get('ok') is True and not cob['errores']
          and contraste['ambiguos']['total'] == 0
          and all(r['estado'] == 'comprobado' and not r['discrepancias'] for r in contraste['por_transaccion']))
    r = dict(ok=ok, previstas=len(DNS), filas=len(tx), errores=errores, dc1_pcap_integro=dc1_integra,
             c10=c10, errores_cobertura=cob['errores'], ambiguos=contraste['ambiguos']['total'],
             comprobadas=sum(r['estado'] == 'comprobado' for r in contraste['por_transaccion']),
             pcap_sensor_ficheros=len(rutas), regla='anclas_identificadas_fuera_de_poblacion',
             nota='medida auxiliar preregistrada; no sustituye ni modifica C10 de la ejecucion')
    guardar(salida / 'resultado.json', r)
    return r


if __name__ == '__main__':
    p = argparse.ArgumentParser()
    p.add_argument('--s1', default='/home/m4rk/cyberflow-v2'); p.add_argument('--ejecucion', required=True)
    p.add_argument('--anclas', required=True); p.add_argument('--dc1-pcap', required=True)
    p.add_argument('--dc1-manifiesto', required=True)
    a = p.parse_args()
    r = evaluar(a.s1, a.ejecucion, a.anclas, a.dc1_pcap, a.dc1_manifiesto)
    print(json.dumps({k: v for k, v in r.items() if k != 'c10'} | {'c10_ok': r['c10'].get('ok')}))
    raise SystemExit(0 if r['ok'] else 3)
