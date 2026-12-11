"""Dictamen offline de una observación pasiva. Lee originales localmente y no abre SSH."""
import argparse
import hashlib
import json
import math
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / 'operacion'))
from auditoria_eventos_pf import dictamen, verificar_almacen

FUENTES = [(equipo, nombre) for equipo in ('a', 'b') for nombre in ('system.log', 'ntpd.log')]


def evaluar(directorio):
    d = Path(directorio)
    raw = (d / 'plan.json').read_bytes()
    plan = json.loads(raw)
    fin = json.loads((d / 'fin.json').read_bytes())
    desde, hasta = plan['desde'], plan['hasta']
    if not all(math.isfinite(t) for t in (desde, hasta)) or desde >= hasta:
        raise ValueError('intervalo fijado inválido')
    motivos = []
    if fin['plan_sha256'] != hashlib.sha256(raw).hexdigest():
        motivos.append('plan_no_coincide')
    if fin['rc'] != 0 or not (plan['inicio_previsto'] <= fin['inicio'] <= desde - 2
                              and hasta + 2 <= fin['fin'] <= plan['plazo_externo']):
        motivos.append('cierre_fuera_de_plazo_o_sin_rc_cero')
    encontrados = {tuple(p.relative_to(d).parts[:2]) for p in d.glob('*/*/estado.json')}
    if encontrados != set(FUENTES):
        motivos.append('identidades_de_fuente_incompletas_o_ajenas')
    out = {}
    for equipo, nombre in FUENTES:
        ruta = d / equipo / nombre
        k = f'{equipo}:{nombre}'
        try:
            estado = json.loads((ruta / 'estado.json').read_bytes())
            r = dictamen(estado, desde, hasta)
            alm = verificar_almacen(ruta)
            cobertura = (estado['base'] == '/var/log/' + nombre and estado['continuidad']
                         and estado['polls'] >= 2 and r['estado'] != 'indeterminado'
                         and estado['hueco_max_poll_s'] <= plan['hueco_max_s']
                         and not alm['problemas'] and alm['tramos'] == estado['tramos'])
            rotaciones = nombre != 'system.log' or estado['rotaciones'] >= 2
            out[k] = dict(cobertura=cobertura, rotaciones_suficientes=rotaciones,
                          rotaciones=estado['rotaciones'], tramos=alm['tramos'],
                          eventos=len(r['eventos']) if r['eventos'] is not None else None)
            if not cobertura or not rotaciones:
                motivos.append(k + ':cobertura_o_rotaciones_insuficientes')
        except (OSError, EOFError, ValueError, KeyError, TypeError) as exc:
            motivos.append(k + ':evidencia_' + type(exc).__name__)
    return dict(estado='indeterminado' if motivos else 'conforme_cobertura_y_rotaciones',
                desde=desde, hasta=hasta, rc=fin['rc'], motivos=motivos, fuentes=out)


if __name__ == '__main__':
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('directorio', type=Path)
    r = evaluar(ap.parse_args().directorio)
    print(json.dumps(r, indent=2))
    raise SystemExit(3 if r['motivos'] else 0)
