"""Reproduce conciliacion y dictamen real, sin SSH ni nuevas mediciones."""
import hashlib,json,sys
from pathlib import Path
b=Path(__file__).resolve().parent
raiz=b.parents[2]
sys.path.insert(0,str(raiz/'operacion'))
import observacion_intervalos as o
m=json.loads((b/'manifiesto-por-equipo.json').read_text(encoding='utf-8'))
for equipo in ('bastion','sensor1','dc1'):
    esperado={x['ruta']:x['hash_objetivo'] for x in m['archivos'] if x['equipo']==equipo}
    final=json.loads((b/'despliegue'/('hashes-finales-'+equipo+'.json')).read_text(encoding='utf-8'))
    assert len(final)==len(esperado)==24
    assert all(x['hash']==esperado[x['ruta']] for x in final)
print('72 hashes finales coinciden con manifiesto por equipo')
v=b/'validacion'
if not v.exists():raise SystemExit('validacion aun no publicada; no aprobar')
plan=json.loads((v/'plan-previo.json').read_text(encoding='utf-8'))
assert plan['hasta_epoch']-plan['desde_epoch']==600
assert plan['regla']==o.MODO and plan['max_bracket_ns']==50000 and plan['max_ppm']==100 and plan['max_gap_s']==1.2
original=json.loads((v/('dictamen-aborto.json' if (v/'fallo.json').exists() else 'dictamen.json')).read_text(encoding='utf-8'))
resultados={}
for host in ('sensor1','dc1'):
    with (v/('vigilante-'+host+'.jsonl')).open(encoding='utf-8') as f:
        resultados[host]=o.auditar((json.loads(l) for l in f),plan['desde_epoch'],plan['hasta_epoch'],True)
    assert resultados[host]==original['resultados'][host],host
    print(host+': '+resultados[host]['estado'])
if (v/'fallo.json').exists():assert original['estado']=='no_aprobada'
else:assert original['estado']==('aprobada' if all(x['ok'] for x in resultados.values()) else 'no_aprobada')
print('Dictamen reproducido: '+original['estado']+'; no certifica C10 ni 49 h')

# El aborto posterior se reproduce con su primera lectura real y reloj registrado.
import tempfile,shutil
from types import SimpleNamespace
import ejecutar_supervision_c10 as supervisor
h=b/'preflight-hora';control=h/'control'
fallo=json.loads((control/'fallo.json').read_text(encoding='utf-8'))
assert fallo['motivo']=='observacion_no_conforme'
assert not list(control.glob('tanda-*'))
assert not (control/'preflight-aprobado.json').exists()
with tempfile.TemporaryDirectory() as tmp:
    dest=Path(tmp)
    shutil.copy2(control/'control.json',dest/'control.json')
    for host in ('sensor','dc1'):
        shutil.copy2(control/('vigilante-'+host+'.jsonl'),dest/('vigilante-'+host+'.jsonl'))
    o._lectores.clear()
    try:
        supervisor.vigilantes_sanos({n:SimpleNamespace(poll=lambda:None) for n in ('sensor','dc1')},dest,fallo['epoch'],permitir_inicio=True)
    except o.ErrorObservacion as exc:
        assert exc.resultados==fallo['observaciones']
    else:raise AssertionError('no reproduce aborto original')
print('Aborto posterior reproducido: una lectura valida por host; comparaciones_ausentes; cero tandas')
paradas=json.loads((b/'parada-final-original.json').read_text(encoding='utf-8'))
assert paradas[0]['rc']==0 and json.loads(paradas[0]['stdout'].splitlines()[-1])=={'parado':'si','fallos':0,'no_verificados':0}
assert all(x['rc']==1 and not x['stdout'] and not x['stderr'] for x in paradas[1:])
print('Parada final: global si; sin procesos temporales (pgrep rc=1, no error)')
