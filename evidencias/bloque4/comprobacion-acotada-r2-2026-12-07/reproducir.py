"""Reproduccion offline de ACOTADA-R2-20261207 (lanzamientos 1 y 2).

Modo publico (sin laboratorio ni originales privados), desde la raiz de un clon:
  python evidencias/bloque4/comprobacion-acotada-r2-2026-12-07/reproducir.py
Recalcula desde lo publicado y compara con resumen.json: hashes, rechazo del lanzamiento 1,
auditoria NTP del lanzamiento 2 (diagnostico_ntp.auditar real), identidad de las VIP
(validar_reloj_vips.validar real), conteos, intervalos y emparejamiento de anclas.

Modo originales (requiere los PCAP y anclas privados):
  python reproducir.py --originales <privado/lanzamiento-2> --verificar
regenera proyeccion-capturas.json y anclas-proyeccion.jsonl y comprueba que coinciden.
"""
import hashlib
import json
import struct
import sys
from pathlib import Path

AQUI = Path(__file__).resolve().parent
REPO = AQUI.parents[2]
sys.path.insert(0, str(REPO / 'operacion'))
L1, L2 = AQUI / 'lanzamiento-1', AQUI / 'lanzamiento-2'


def j(p):
    return json.loads(Path(p).read_text(encoding='utf-8'))


def jl(p):
    return [json.loads(x) for x in Path(p).read_text(encoding='utf-8').splitlines() if x.strip()]


def sha(b):
    return hashlib.sha256(b).hexdigest()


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
        p = priv / host / 'ACOTADA-R2-20261207' / f'captura_{rol}.pcap'
        caps[rol] = dict(sha256_pcap=sha(p.read_bytes()), filas=[proyectar_trama(t, r) for t, r in tramas(p)])
    anclas = []
    for a in jl(priv / 'clientes' / 'ACOTADA-R2-20261207' / 'anclas.jsonl'):
        x = {k: v for k, v in a.items() if not k.endswith('_hex')}
        x['sha256_consulta'] = sha(bytes.fromhex(a['consulta_hex']))
        x['sha256_respuesta'] = sha(bytes.fromhex(a['respuesta_hex']))
        anclas.append(x)
    return (json.dumps(caps, indent=1) + '\n',
            ''.join(json.dumps(x, ensure_ascii=False) + '\n' for x in anclas))


# ---------- recalculo publico ----------
def emparejar(anclas, caps):
    filas = []
    for a in anclas:
        fila = dict(transaccion_id=a['transaccion_id'], dns_id=a['dns_id'], previsto=a['previsto_epoch'])
        for rol, c in caps.items():
            q = [f for f in c['filas'] if f['qr'] == 0 and f['dns_id'] == a['dns_id'] and f['sport'] == a['origen_puerto']
                 and f['src'] == '10.10.20.20' and f['dst'] == '10.10.10.20' and f['sha256_dns'] == a['sha256_consulta']]
            r = [f for f in c['filas'] if f['qr'] == 1 and f['dns_id'] == a['dns_id'] and f['dport'] == a['origen_puerto']
                 and f['src'] == '10.10.10.20' and f['dst'] == '10.10.20.20' and f['sha256_dns'] == a['sha256_respuesta']]
            fila[rol] = dict(consultas=len(q), respuestas=len(r), vlans=sorted({str(f['vlan']) for f in q + r}),
                             primera_consulta_menos_despacho_ms=round((min(f['ts'] for f in q) - a['despacho_epoch']) * 1e3, 3) if q else None)
        filas.append(fila)
    return filas


def recalcular():
    import comprobacion_acotada as sup
    import validar_reloj_vips as vip
    from diagnostico_ntp import auditar
    out = {}
    # Lanzamiento 1: preflight conforme pero supervisor invocado fuera de [t0-60, t0-5].
    p1 = j(L1 / 'plan.json'); pre1 = j(L1 / 'precondiciones.json'); err1 = j(L1 / 'error-orquestador.json')
    out['lanzamiento_1'] = dict(t0=p1['t0'], preflight_epoch=pre1['epoch'], invocacion_epoch=err1['epoch'],
                                t0_menos_invocacion_s=round(p1['t0'] - err1['epoch'], 3),
                                fuera_de_ventana_supervisor=not (err1['epoch'] + 5 <= p1['t0'] <= err1['epoch'] + 60),
                                error=err1['error'], intento_abierto=(L1 / 'intento.lock').exists(),
                                pfsense_paquetes_ntp=[sum(1 for l in (L1 / f'pfsense-ntp-{r}.txt').read_text().splitlines() if 'NTP' in l) for r in ('sensor', 'dc1')])
    # Lanzamiento 2
    plan = j(L2 / 'plan.json'); t0 = plan['t0']; res = j(L2 / 'resultado.json')
    lz = jl(L2 / 'lanzador.jsonl')
    inv = [x for x in lz if x['evento'] == 'precondiciones_vigentes_invocando_supervisor'][0]
    lecturas = jl(L2 / 'vigilante-vips-proyeccion.jsonl')
    ident = vip.validar(lecturas, t0 + 48, t0 + 164)
    ts = [x['wall_ns'] / 1e9 - t0 for x in lecturas]
    fs, fd = j(L2 / 'ntp_sensor-final.json'), j(L2 / 'ntp_dc1-final.json')
    aud = auditar(fs, fd, ident, 'vip_mismo_reloj')
    publicado = j(L2 / 'auditoria.json')
    caps = j(L2 / 'proyeccion-capturas.json'); anclas = jl(L2 / 'anclas-proyeccion.jsonl')
    emp = emparejar(anclas, caps)
    ms = {r: j(L2 / f'captura_{r}-manifiesto.json') for r in ('sensor', 'dc1')}
    pf = {r: [l for l in (L2 / f'pfsense-ntp-{r}.txt').read_text().splitlines() if 'NTP' in l] for r in ('sensor', 'dc1')}
    out['lanzamiento_2'] = dict(
        t0=t0, invocacion_t0_menos_s=round(inv['t0_menos_ahora'], 3),
        inicio_t=round(res['inicio_epoch'] - t0, 6), fin_t=round(res['fin_epoch'] - t0, 3),
        duracion_wall_s=round(res['duracion_wall_s'], 3), duracion_monotonic_s=round(res['duracion_monotonic_s'], 3),
        dentro_de_240=res['duracion_wall_s'] <= 240 and res['duracion_monotonic_s'] <= 240,
        fallo=j(L2 / 'fallo.json')['motivo'], fallo_t=round(j(L2 / 'fallo.json')['epoch'] - t0, 3),
        aprobada=res['aprobada'], parada_ok=res['parada']['ok'],
        ntp_validas={'sensor': fs['validas'], 'dc1': fd['validas']},
        auditoria_recalculada_identica=json.loads(json.dumps(aud)) == publicado, auditoria_estado=aud['estado'],
        auditoria_fallos=aud['fallos'], auditoria_insuficiencias=aud['insuficiencias'],
        vips=dict(lecturas=len(lecturas), primera_t=round(ts[0], 3), ultima_t=round(ts[-1], 3),
                  hueco_max_s=round(max(b - a for a, b in zip(ts, ts[1:])), 3),
                  hasta_exigido_t=164, auditoria_lanzada_t=round(j(L2 / 'fallo.json')['epoch'] - t0, 3),
                  validacion_hasta_164=ident['estado'], insuficiencias=ident['insuficiencias'],
                  validacion_hasta_ultima_lectura=vip.validar(lecturas, t0 + 48, lecturas[-1]['wall_ns'] / 1e9)['estado']),
        pfsense_ntp={r: dict(clientes=sum('Client' in l for l in v), servidor=sum('Server' in l for l in v),
                             origenes=sorted({l.split()[2].rsplit('.', 1)[0] for l in v if 'Client' in l})) for r, v in pf.items()},
        capturas={r: dict(paquetes=m['pcap_inspeccion']['paquetes'], integra=m['pcap_inspeccion']['integra'],
                          descartados=m['descartados_kernel'], capturados_log=m['capturados_log'], parcial=m['parcial'],
                          inicio_t=round(m['inicio'] - t0, 3), fin_t=round(m['fin'] - t0, 3),
                          sha256_pcap=m['pcap_inspeccion']['sha256'],
                          proyeccion_coincide_sha=caps[r]['sha256_pcap'] == m['pcap_inspeccion']['sha256'],
                          tramas_proyectadas=len(caps[r]['filas'])) for r, m in ms.items()},
        anclas=dict(previstas=len(plan['dns_s']), completadas=len(anclas), errores=sum(1 for a in anclas if a.get('clase') != 'ok'),
                    ultima_offset=round(anclas[-1]['previsto_epoch'] - t0) if anclas else None,
                    emparejadas_ambas_referencias=sum(1 for e in emp if e['sensor']['consultas'] == 2 and e['sensor']['respuestas'] == 2
                                                      and e['dc1']['consultas'] == 1 and e['dc1']['respuestas'] == 1)),
        c10=dict(calculado=False, motivo='cierre no alcanzado (fallo de auditoria en t0+164); el cierre operativo exige 32 anclas y captura completa [8,200]: hay 30 y captura parcial'))
    out['emparejamiento'] = emp
    return out


def main(argv):
    if '--originales' in argv:
        caps, anclas = generar(argv[argv.index('--originales') + 1])
        if '--verificar' in argv:
            ok = (caps == (L2 / 'proyeccion-capturas.json').read_text(encoding='utf-8') and
                  anclas == (L2 / 'anclas-proyeccion.jsonl').read_text(encoding='utf-8'))
            print('PROYECCIONES_IDENTICAS' if ok else 'PROYECCIONES_DISTINTAS')
            return 0 if ok else 1
        (L2 / 'proyeccion-capturas.json').write_text(caps, encoding='utf-8', newline='\n')
        (L2 / 'anclas-proyeccion.jsonl').write_text(anclas, encoding='utf-8', newline='\n')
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
