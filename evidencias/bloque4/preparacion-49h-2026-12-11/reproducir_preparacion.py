"""Recalcula decisiones sobre proyecciones; no afirma verificar los PCAP privados."""
import argparse
import json
import sys
from pathlib import Path


def reproducir(base, repo):
    sys.path.insert(0, str(repo / 'operacion'))
    import auditoria_eventos_pf as auditor
    previa = json.loads((base / 'medicion-anterior-proyeccion.json').read_text())
    escalas = {}
    for fase, pasos in previa['pasos'].items():
        errores = [p['paso'] for p in pasos if p['rc'] != 0]
        colision = fase in previa['fases_con_colision']
        escalas[fase] = dict(pasos=len(pasos), errores=errores, colision=colision,
                            utilizable=bool(pasos) and not errores and not colision)
    pasiva = json.loads((base / 'auditor-proyeccion.json').read_text())
    # Inicio inferido de la orden H=ahora+3900; NO es una ventana fijada
    # previamente por el controlador ni una nueva aceptación retrospectiva.
    hasta = 1796956002
    desde = hasta - 3900
    registros = {k: auditor.dictamen(v['estado'], desde, hasta)
                 for k, v in pasiva['registros'].items()}
    return dict(medicion_anterior=escalas,
                auditor_ventana_de_lanzamiento_inferida=dict(desde=desde, hasta=hasta,
                    estado='indeterminado' if any(v['estado'] == 'indeterminado'
                                                 for v in registros.values()) else 'determinado',
                    registros=registros),
                dos_rotaciones_en_cada_system=all(
                    v['estado']['rotaciones'] >= 2 for k, v in pasiva['registros'].items()
                    if k.endswith(':system.log')),
                limites=['El contenido y los hashes de los tramos privados solo fueron cotejados en el laboratorio.',
                         'No se reconstruye el codigo de salida del proceso auditor.',
                         'Los RC de pasos son evidencia conservada, no una nueva ejecucion de esos pasos.',
                         'No se modifican C10 ni los dictamenes historicos.'])


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--repo', type=Path, required=True)
    ap.add_argument('--base', type=Path, default=Path(__file__).parent)
    a = ap.parse_args()
    print(json.dumps(reproducir(a.base, a.repo), indent=2, ensure_ascii=False))
