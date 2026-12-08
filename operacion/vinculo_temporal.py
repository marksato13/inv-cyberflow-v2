"""Vinculo calendario -> inicio real -> tramos/bloques -> guardas de una ejecucion V2 (regla vinculo_temporal_v1).

Regla (fijada tras HORA-INT-20261207, donde el generador arranco 3,7 s despues del D nominal y un contador
de publicacion, no el pipeline, uso D):
  1. El calendario fija D (no antes de). El generador arranca en t0_real >= D; cada perfil fija su t=0 con
     su propio evento 'inicio' (extraccion/metadatos_v2.arranques).
  2. Guarda de arranque: 0 <= t0_real(perfil) - D <= ARRANQUE_MAX_S y dispersion entre perfiles <= DISPERSION_MAX_S.
  3. Tramos (analisis_c10) y bloques/jornadas del programa se cuentan SIEMPRE desde t0_real del perfil; nunca
     desde D. Una transaccion pertenece al tramo que contiene inicio - t0_real(perfil).
  4. Ninguna transaccion empieza en t >= duracion_s (el generador deja de abrir); puede terminar despues
     (tras_fin_programa). Las ventanas cuyo cierre pasa de t0_real + duracion_s quedan fuera (E5).
  5. Guarda de captura: el ultimo paquete archivado >= fin real del generador + MARGEN_CAPTURA_S.
"""
import datetime as dt
import gzip
import json
from collections import Counter
from pathlib import Path

REGLA = 'vinculo_temporal_v1'
ARRANQUE_MAX_S = 30.0
DISPERSION_MAX_S = 2.0
MARGEN_CAPTURA_S = 110.0


def epoch(s):
    return dt.datetime.fromisoformat(s.replace('Z', '+00:00')).timestamp()


def jsonl(p):
    op = gzip.open if str(p).endswith('.gz') else open
    with op(p, 'rt', encoding='utf-8') as f:
        return [json.loads(x) for x in f if x.strip()]


def arranques(gen):
    t0 = {}
    for f in sorted(Path(gen).glob('eventos-P*.jsonl')):
        for e in jsonl(f):
            if e.get('tipo') == 'inicio':
                t0[e['perfil']] = epoch(e['utc']) - float(e.get('t_s', 0.0))
                break
    return t0


def tramo(tramos, s):
    for t in tramos:
        if t['inicio_s'] <= s < t['fin_s']:
            return t['id']
    return 'fuera'


def vincular(d_nominal, programa, t0, transacciones, ultimo_paquete_epoch, fin_generador_real_epoch):
    """Devuelve el vinculo y sus guardas. transacciones: [{'perfil', 'inicio_utc'}]."""
    dur = programa['duracion_s']
    tramos = programa.get('analisis_c10') or [dict(id=b['id'], inicio_s=b['inicio_s'], fin_s=b['fin_s'])
                                               for b in programa['bloques']]
    retraso = {p: round(v - d_nominal, 6) for p, v in t0.items()}
    disp = round(max(t0.values()) - min(t0.values()), 6) if t0 else None
    real, nominal, tardias = Counter(), Counter(), []
    for c in transacciones:
        ini = epoch(c['inicio_utc'])
        s = ini - t0[c['perfil']]
        real[(c['perfil'], tramo(tramos, s))] += 1
        nominal[(c['perfil'], tramo(tramos, ini - d_nominal))] += 1
        if s >= dur:
            tardias.append(dict(perfil=c['perfil'], t_s=round(s, 6)))
    margen = None if ultimo_paquete_epoch is None else round(ultimo_paquete_epoch - fin_generador_real_epoch, 3)
    guardas = dict(
        arranque_no_antes_de_d=all(v >= 0 for v in retraso.values()),
        arranque_en_plazo=all(v <= ARRANQUE_MAX_S for v in retraso.values()),
        dispersion_perfiles=disp is not None and disp <= DISPERSION_MAX_S,
        ninguna_transaccion_tras_duracion=not tardias,
        ninguna_transaccion_fuera_de_tramo=not any(k[1] == 'fuera' for k in real),
        captura_cubre_fin=margen is not None and margen >= MARGEN_CAPTURA_S,
    )
    return dict(regla=REGLA, d_nominal_epoch=d_nominal, t0_real_epoch=t0, retraso_s=retraso, dispersion_s=disp,
                limites=dict(arranque_max_s=ARRANQUE_MAX_S, dispersion_max_s=DISPERSION_MAX_S,
                             margen_captura_s=MARGEN_CAPTURA_S),
                perfil_tramo_real={f'{a}/{b}': n for (a, b), n in sorted(real.items())},
                perfil_tramo_si_se_usara_d={f'{a}/{b}': n for (a, b), n in sorted(nominal.items())},
                transacciones_tras_duracion=tardias, margen_captura_s=margen,
                guardas=guardas, ok=all(guardas.values()))


def desde_prueba(prueba, ejecucion):
    """Aplica la regla a un directorio pruebas/<ID> (o su copia publicada)."""
    P = Path(prueba)
    G = P / 'generador' / ejecucion
    lz = json.loads((P / 'registros' / 'lanzamiento.json').read_text(encoding='utf-8'))
    prog = json.loads((G / 'programa.json').read_text(encoding='utf-8'))
    conc = jsonl(P / 'conciliacion' / 'conciliacion.jsonl.gz')
    return vincular(lz['planificado']['generador_inicio_epoch'], prog, arranques(G), conc,
                    lz['real'].get('ultimo_paquete_epoch'), lz['real']['generador_fin_epoch'])


if __name__ == '__main__':
    import sys
    r = desde_prueba(sys.argv[1], sys.argv[2])
    print(json.dumps(r, indent=1, ensure_ascii=False))
    sys.exit(0 if r['ok'] else 1)
