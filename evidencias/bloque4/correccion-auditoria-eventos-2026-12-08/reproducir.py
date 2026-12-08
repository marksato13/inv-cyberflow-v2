"""Reproduccion de la correccion auditoria_eventos_v2 (2026-12-08) desde un clon del repositorio.

  python reproducir.py            # todo, incluida la prueba de 49 h (~2-3 min)
  python reproducir.py --rapido   # sin la prueba de 49 h

Comprueba: SHA256SUMS; coherencia del reanalisis publicado de HORA-INT-20261207 (continuidad de tramos
por inode, ventanas, ventana guardada); vinculo_temporal_v1 recalculado sobre la evidencia publicada de
la hora; presupuesto de 49 h recalculado; y las pruebas offline del auditor y del vinculo.
El reanalisis en si necesita los brutos privados de pfSense (solo se publican sus SHA-256).
"""
import hashlib
import json
import subprocess
import sys
from pathlib import Path

E = Path(__file__).resolve().parent
R = E.parents[2]
fallos = []


def ok(cond, que):
    print(('OK   ' if cond else 'FALLO ') + que)
    if not cond:
        fallos.append(que)


for linea in (E / 'SHA256SUMS').read_text(encoding='utf-8').splitlines():
    h, nombre = linea.split(None, 1)
    nombre = nombre.lstrip('*')
    ok(hashlib.sha256((E / nombre).read_bytes()).hexdigest() == h, 'sha256 ' + nombre)

ra = json.loads((E / 'reanalisis-eventos-hora.json').read_text(encoding='utf-8'))
ok(ra['dictaminal'] is False, 'reanalisis marcado como no dictaminal')
ok(all(v['coincide'] for v in ra['ventana_guardada'].values()), 'ventana filtrada de las 20:14 = copia de las 20:54 (A y B)')
for marca, regs in ra['desde_marcador'].items():
    for k, v in regs.items():
        t = v['tramos_indice']
        cont = all((b['inode'] == a['inode'] and b['desde'] == a['hasta'])
                   or (b['inode'] != a['inode'] and a['fin_fichero'] and b['desde'] == 0) for a, b in zip(t, t[1:]))
        # sin tramos = el fichero no crecio desde el marcador (ntpd.log no se escribio en la hora)
        inicio_ok = (t[0]['desde'] == v['comprobaciones']['tam_marcador'] if t else
                     v['comprobaciones']['tam_actual'] == v['comprobaciones']['tam_marcador'] and v['rotaciones_seguidas'] == 0)
        ok(cont and inicio_ok and not v['almacen']['problemas']
           and v['comprobaciones']['fin_de_linea_en_desplazamiento'] and v['marcador_final_coherente'],
           f'{marca} {k}: cadena continua desde el marcador ({len(t)} tramos, {v["rotaciones_seguidas"]} rotaciones)')
        ok(all(w['estado'] == 'sin_eventos' and w['eventos'] == [] for w in v['ventanas'].values()),
           f'{marca} {k}: ventanas sin_eventos con cobertura')

sys.path.insert(0, str(R / 'operacion'))
import vinculo_temporal as V  # noqa: E402
vt = V.desde_prueba(R / 'evidencias' / 'bloque4' / 'hora-integrada-2026-12-07' / 'prueba', 'V2-HORA-INT-20261207T232800Z')
pub = json.loads((E / 'vinculo-temporal-hora.json').read_text(encoding='utf-8'))
ok(json.loads(json.dumps(vt)) == pub, 'vinculo_temporal_v1 recalculado = publicado')
ok(vt['ok'] and 'P4/fuera' not in vt['perfil_tramo_real'] and vt['perfil_tramo_si_se_usara_d'].get('P4/fuera') == 3,
   'las 3 transacciones P4 caen en T5 con t0 real (fuera solo si se usa D nominal)')

sys.path.insert(0, str(E))
import calcular_presupuesto_49h as C  # noqa: E402
ok(json.loads(json.dumps(C.calcular())) == json.loads((E / 'presupuesto-49h.json').read_text(encoding='utf-8')),
   'presupuesto de 49 h recalculado = publicado')

args = [sys.executable, '-m', 'unittest', '-q', 'test_vinculo_temporal']
mods = ['test_auditoria_eventos_pf.Rotaciones', 'test_auditoria_eventos_pf.Fallos', 'test_auditoria_eventos_pf.Limites',
        'test_auditoria_eventos_pf.Remoto', 'test_auditoria_eventos_pf.Vigilante']
if '--rapido' not in sys.argv:
    mods.append('test_auditoria_eventos_pf.Cuarenta_Y_Nueve_Horas')
r = subprocess.run(args + mods, cwd=R / 'tests', capture_output=True, text=True)
print(r.stdout[-400:] + r.stderr[-600:])
ok(r.returncode == 0, 'pruebas offline del auditor y del vinculo')
print('\nRESULTADO:', 'conforme' if not fallos else f'{len(fallos)} fallos')
sys.exit(1 if fallos else 0)
