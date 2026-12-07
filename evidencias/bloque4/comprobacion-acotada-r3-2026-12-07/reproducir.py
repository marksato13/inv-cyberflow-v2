"""Reproduccion offline de ACOTADA-R3-20261207 (comprobacion unica, aprobada).

Modo publico (sin laboratorio ni originales), desde la raiz de un clon:
  python evidencias/bloque4/comprobacion-acotada-r3-2026-12-07/reproducir.py
Verifica SHA256SUMS y recalcula con el codigo real del repositorio, comparando con
resumen.json y con los ficheros publicados:
  - la espera de identidad (comprobacion_acotada.decidir_tanda) con 76 y 77 lecturas;
  - la auditoria NTP (diagnostico_ntp.auditar + validar_reloj_vips.validar);
  - el cierre de ambos vigilantes (observacion_intervalos.auditar, +8..+200);
  - C10 (revisar_criterios.c10) sobre los intermedios publicados;
  - conteos, intervalos, emparejamiento de las 32 anclas y duraciones.

Modo originales (PCAP y anclas privados, con respuestas DNS de la zona interna):
  python reproducir.py --originales <privado/lanzamiento> --verificar
regenera las proyecciones y vuelve a ejecutar cierre_acotada.evaluar desde los PCAP,
comprobando que c10.json, calidad-contraste-dns.json y cobertura.json coinciden.
"""
import hashlib
import json
import shutil
import struct
import sys
import tempfile
from pathlib import Path

AQUI = Path(__file__).resolve().parent
REPO = AQUI.parents[2]
sys.path.insert(0, str(REPO / 'operacion'))
L = AQUI / 'lanzamiento'
ID = 'ACOTADA-R3-20261207'


def j(p):
    return json.loads(Path(p).read_text(encoding='utf-8'))


def jl(p):
    return [json.loads(x) for x in Path(p).read_text(encoding='utf-8').splitlines() if x.strip()]


def sha(b):
    return hashlib.sha256(b).hexdigest()


def rt(x):
    return json.loads(json.dumps(x))


# ---------- proyecciones desde originales privados ----------
def tramas(ruta):
    d = Path(ruta).read_bytes()
    end = '<' if d[:4] in (b'\xd4\xc3\xb2\xa1', b'\x4d\x3c\xb2\xa1') else '>'
    nano = d[:4] in (b'\x4d\x3c\xb2\xa1', b'\xa1\xb2\x3c\x4d')
    i = 24
    while i < len(d):
        s, us, incl, orig = struct.unpack(end + 'IIII', d[i:i + 16])
        raw = d[i + 16:i + 16 + incl]
        assert len(raw) == incl == orig
        yield s + us / (1e9 if nano else 1e6), raw
        i += 16 + incl


def proyectar_trama(ts, raw):
    o, vlan = 14, None
    tipo = struct.unpack('!H', raw[12:14])[0]
    if tipo == 0x8100:
        vlan = struct.unpack('!H', raw[14:16])[0] & 0xFFF
        tipo = struct.unpack('!H', raw[16:18])[0]
        o = 18
    assert tipo == 0x0800
    ihl = (raw[o] & 15) * 4
    ip = raw[o:o + struct.unpack('!H', raw[o + 2:o + 4])[0]]
    sport, dport, ulen = struct.unpack('!HHH', ip[ihl:ihl + 6])
    dns = ip[ihl + 8:ihl + ulen]
    did, fl = struct.unpack('!HH', dns[:4])
    return dict(ts=round(ts, 6), vlan=vlan, src='.'.join(map(str, ip[12:16])), sport=sport,
                dst='.'.join(map(str, ip[16:20])), dport=dport, ttl=ip[8], dns_id=did, qr=fl >> 15,
                rcode=fl & 15, sha256_ip=sha(ip), sha256_dns=sha(dns))


def generar(priv):
    priv = Path(priv)
    caps = {}
    for rol, host in (('sensor', 'sensor1'), ('dc1', 'dcadmin@10.10.10.20')):
        p = priv / host / ID / f'captura_{rol}.pcap'
        caps[rol] = dict(sha256_pcap=sha(p.read_bytes()), filas=[proyectar_trama(t, r) for t, r in tramas(p)])
    anclas = []
    for a in jl(priv / 'clientes' / ID / 'anclas.jsonl'):
        x = {k: v for k, v in a.items() if not k.endswith('_hex')}
        x['sha256_consulta'] = sha(bytes.fromhex(a['consulta_hex']))
        x['sha256_respuesta'] = sha(bytes.fromhex(a['respuesta_hex']))
        anclas.append(x)
    return (json.dumps(caps, indent=1) + '\n',
            ''.join(json.dumps(x, ensure_ascii=False) + '\n' for x in anclas))


def reevaluar_cierre(priv):
    """Ejecuta cierre_acotada.evaluar desde los PCAP privados en un directorio temporal."""
    import cierre_acotada
    priv = Path(priv)
    with tempfile.TemporaryDirectory() as td:
        b = Path(td)
        for rol, host in (('sensor', 'sensor1'), ('dc1', 'dcadmin@10.10.10.20')):
            for n in (f'captura_{rol}.pcap', f'captura_{rol}-manifiesto.json', f'captura_{rol}.tcpdump.log'):
                shutil.copyfile(priv / host / ID / n, b / n)
        shutil.copyfile(priv / 'clientes' / ID / 'anclas.jsonl', b / 'anclas.jsonl')
        for n in ('plan.json', 'precondiciones.json', 'relojes-fin.json'):
            shutil.copyfile(priv / 'bastion' / ID / n, b / n)
        r = cierre_acotada.evaluar(b, j(b / 'plan.json'))
        E = b / ID
        cob = j(E / 'cobertura/cobertura.json'); cob['parametros'].pop('capturas', None)
        pub = j(L / 'ejecucion/cobertura/cobertura.json'); pub['parametros'].pop('capturas', None)
        return dict(ok=r['ok'], c10=j(E / 'c10.json') == j(L / 'ejecucion/c10.json'),
                    contraste=j(E / 'calidad-contraste-dns.json') == j(L / 'ejecucion/calidad-contraste-dns.json'),
                    cobertura=cob == pub)


# ---------- recalculo publico ----------
def emparejar(anclas, caps):
    filas = []
    for a in anclas:
        fila = dict(transaccion_id=a['transaccion_id'], dns_id=a['dns_id'])
        for rol, c in caps.items():
            q = [f for f in c['filas'] if f['qr'] == 0 and f['dns_id'] == a['dns_id'] and f['sport'] == a['origen_puerto']
                 and f['src'] == '10.10.20.20' and f['dst'] == '10.10.10.20' and f['sha256_dns'] == a['sha256_consulta']]
            r = [f for f in c['filas'] if f['qr'] == 1 and f['dns_id'] == a['dns_id'] and f['dport'] == a['origen_puerto']
                 and f['src'] == '10.10.10.20' and f['dst'] == '10.10.20.20' and f['sha256_dns'] == a['sha256_respuesta']]
            fila[rol] = dict(consultas=len(q), respuestas=len(r), vlans=sorted({str(f['vlan']) for f in q + r}))
        filas.append(fila)
    return filas


def recalcular():
    import comprobacion_acotada as sup
    import validar_reloj_vips as vip
    import observacion_intervalos as obs
    import revisar_criterios as criterios
    from diagnostico_ntp import auditar
    plan = j(L / 'plan.json'); t0 = plan['t0']; res = j(L / 'resultado.json')
    lecturas = jl(L / 'vigilante-vips-proyeccion.jsonl')
    espera = j(L / 'auditoria-espera.json'); publicada = j(L / 'auditoria.json')
    # 1. Espera de identidad con el codigo real, en los dos momentos registrados.
    pasos = []
    with tempfile.TemporaryDirectory() as td:
        b = Path(td)
        for n in ('ntp_sensor-final.json', 'ntp_dc1-final.json'):
            shutil.copyfile(L / n, b / n)
        for x in (espera['primera'], espera['decision']):
            (b / 'vigilante-vips.jsonl').write_text(''.join(json.dumps(y) + '\n' for y in lecturas[:x['lecturas']]), encoding='utf-8')
            d = sup.decidir_tanda(b, plan, t0 + x['t'])
            pasos.append(dict(t=x['t'], lecturas=x['lecturas'], estado=d['estado'], motivo=d.get('motivo'),
                              coincide_registro=(d['estado'], d.get('motivo')) == (x['estado'], x['motivo']),
                              auditoria_identica=(rt(d['auditoria']) == publicada) if 'auditoria' in d else None))
    ident = vip.validar(lecturas[:espera['decision']['lecturas']], t0 + 48, t0 + 164)
    aud = auditar(j(L / 'ntp_sensor-final.json'), j(L / 'ntp_dc1-final.json'), ident, 'vip_mismo_reloj')
    ts = [x['wall_ns'] / 1e9 - t0 for x in lecturas]
    # 2. Cierre de los vigilantes.
    vig = {}
    for r in ('sensor', 'dc1'):
        o = obs.auditar(jl(L / f'vigilante-{r}.jsonl'), t0 + 8, t0 + 200, exigir_cierre=True)
        filas = [x for x in jl(L / f'vigilante-{r}.jsonl') if 'wall_ns' in x]
        vig[r] = dict(estado=o['estado'], lecturas=o['lecturas'], identico_publicado=rt(o) == j(L / f'cierre-vigilante-{r}.json'),
                      primera_t=round(filas[0]['wall_ns'] / 1e9 - t0, 3), ultima_t=round(filas[-1]['wall_ns'] / 1e9 - t0, 3))
    # 3. C10 con revisar_criterios sobre los intermedios publicados.
    with tempfile.TemporaryDirectory() as td:
        P = Path(td) / ID; shutil.copytree(L / 'ejecucion', P)
        c10 = criterios.c10(P, P, P, P / 'captura')
    c10_pub = j(L / 'ejecucion/c10.json')
    # 4. Capturas, anclas, pfSense, NTP.
    caps = j(L / 'proyeccion-capturas.json'); anclas = jl(L / 'anclas-proyeccion.jsonl'); emp = emparejar(anclas, caps)
    ms = {r: j(L / f'captura_{r}-manifiesto.json') for r in ('sensor', 'dc1')}
    pf = {r: [x for x in (L / f'pfsense-ntp-{r}.txt').read_text().splitlines() if 'NTP' in x] for r in ('sensor', 'dc1')}
    lz = jl(L / 'lanzador.jsonl')
    inv = [x for x in lz if x['evento'] == 'precondiciones_vigentes_invocando_supervisor'][0]
    out = dict(
        t0=t0, invocacion_t0_menos_s=round(inv['t0_menos_ahora'], 3),
        preflight=[x for x in lz if x['evento'] == 'preflight_terminado'][0]['rc'],
        aprobada=res['aprobada'], mediciones_conformes=res.get('mediciones_conformes'), error=res.get('error'),
        parada_ok=res['parada']['ok'], fin_t=round(res['fin_epoch'] - t0, 3),
        duracion_wall_s=round(res['duracion_wall_s'], 3), duracion_monotonic_s=round(res['duracion_monotonic_s'], 3),
        dentro_de_240=res['duracion_wall_s'] <= 240 and res['duracion_monotonic_s'] <= 240,
        espera_identidad=pasos,
        auditoria=dict(estado=aud['estado'], insuficiencias=aud['insuficiencias'], identica_publicada=rt(aud) == publicada,
                       identidad=ident['estado'], lecturas_usadas=ident['lecturas']),
        vips=dict(lecturas=len(lecturas), primera_t=round(ts[0], 3), ultima_t=round(ts[-1], 3),
                  hueco_max_s=round(max(b - a for a, b in zip(ts, ts[1:])), 3),
                  lectura_76_t=round(ts[75], 3), lectura_77_t=round(ts[76], 3)),
        vigilantes=vig,
        c10=dict(ok=c10['ok'], identico_publicado=rt(c10) == c10_pub, falta_evidencia=c10['falta_evidencia'],
                 medianas={x['que']: x['valor'] for x in c10['comprobaciones'] if 'mediano' in x['que']}),
        cierre_publicado=dict(ok=res['cierre']['ok'], anclas=res['cierre']['anclas'], errores_cobertura=res['cierre']['errores_cobertura']),
        ntp_validas={'sensor': j(L / 'ntp_sensor-final.json')['validas'], 'dc1': j(L / 'ntp_dc1-final.json')['validas']},
        pfsense_ntp={r: dict(clientes=sum('Client' in x for x in v), servidor=sum('Server' in x for x in v),
                             origenes=sorted({x.split()[2].rsplit('.', 1)[0] for x in v if 'Client' in x})) for r, v in pf.items()},
        capturas={r: dict(paquetes=m['pcap_inspeccion']['paquetes'], integra=m['pcap_inspeccion']['integra'], parcial=m['parcial'],
                          descartados=m['descartados_kernel'], capturados_log=m['capturados_log'],
                          inicio_t=round(m['inicio'] - t0, 3), fin_t=round(m['fin'] - t0, 3), sha256_pcap=m['pcap_inspeccion']['sha256'],
                          proyeccion_coincide_sha=caps[r]['sha256_pcap'] == m['pcap_inspeccion']['sha256'],
                          tramas_proyectadas=len(caps[r]['filas'])) for r, m in ms.items()},
        anclas=dict(previstas=len(plan['dns_s']), completadas=len(anclas), errores=sum(1 for a in anclas if a.get('clase') != 'ok'),
                    primera_offset=round(anclas[0]['previsto_epoch'] - t0), ultima_offset=round(anclas[-1]['previsto_epoch'] - t0),
                    emparejadas_ambas_referencias=sum(1 for e in emp if e['sensor']['consultas'] == 2 and e['sensor']['respuestas'] == 2
                                                      and e['dc1']['consultas'] == 1 and e['dc1']['respuestas'] == 1)))
    return dict(comprobacion=out, emparejamiento=emp)


def main(argv):
    if '--originales' in argv:
        priv = argv[argv.index('--originales') + 1]
        caps, anclas = generar(priv)
        if '--verificar' in argv:
            proy = (caps == (L / 'proyeccion-capturas.json').read_text(encoding='utf-8') and
                    anclas == (L / 'anclas-proyeccion.jsonl').read_text(encoding='utf-8'))
            cierre = reevaluar_cierre(priv)
            print(json.dumps(dict(proyecciones_identicas=proy, cierre_reevaluado=cierre)))
            return 0 if proy and all(cierre.values()) else 1
        (L / 'proyeccion-capturas.json').write_text(caps, encoding='utf-8', newline='\n')
        (L / 'anclas-proyeccion.jsonl').write_text(anclas, encoding='utf-8', newline='\n')
        return 0
    malos = []
    for linea in (AQUI / 'SHA256SUMS').read_text().splitlines():
        h, n = linea.split(None, 1)
        if sha((AQUI / n.strip().lstrip('*')).read_bytes()) != h:
            malos.append(n)
    texto = json.dumps(recalcular(), indent=2, ensure_ascii=False) + '\n'
    if '--escribir' in argv:
        (AQUI / 'resumen.json').write_text(texto, encoding='utf-8', newline='\n')
    igual = (AQUI / 'resumen.json').read_text(encoding='utf-8') == texto
    print(json.dumps(dict(hashes_ok=not malos, malos=malos, resumen_identico=igual)))
    return 0 if igual and not malos else 1


if __name__ == '__main__':
    sys.exit(main(sys.argv))
