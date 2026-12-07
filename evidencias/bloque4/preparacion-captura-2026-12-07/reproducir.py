"""Reproduce la proyección publicada de la preparación de captura EJEC-20261207T185521Z.

Uso:
  python reproducir.py <carpeta_originales>            # imprime la proyección recalculada
  python reproducir.py <carpeta_originales> --verificar # compara con proyeccion.json publicado

<carpeta_originales> contiene sensor.pcap, dc1.pcap y consultas.jsonl (privados: las respuestas DNS
llevan la SOA de la zona interna). Solo se usa la biblioteca estándar. La proyección no contiene bytes
de la carga DNS más allá de la cabecera, el nombre consultado (portal.cf-v2.lab, publicado en el arnés)
y el sha256 de cada trama.
"""
import hashlib
import json
import struct
import sys
from pathlib import Path

AQUI = Path(__file__).resolve().parent
CLIENTE, SERVIDOR = '10.10.20.20', '10.10.10.20'
IDS = (48000, 48001, 48002)


def tramas(ruta):
    d = Path(ruta).read_bytes()
    mag = d[:4]
    end = '<' if mag in (b'\xd4\xc3\xb2\xa1', b'\x4d\x3c\xb2\xa1') else '>'
    nano = mag in (b'\x4d\x3c\xb2\xa1', b'\xa1\xb2\x3c\x4d')
    enlace = struct.unpack(end + 'I', d[20:24])[0]
    assert enlace == 1, 'enlace_no_ethernet'
    i = 24
    while i < len(d):
        s, us, incl, orig = struct.unpack(end + 'IIII', d[i:i + 16])
        raw = d[i + 16:i + 16 + incl]
        assert len(raw) == incl == orig, 'trama_truncada'
        yield s + us / (1e9 if nano else 1e6), raw
        i += 16 + incl


def nombre(dns, o):
    partes = []
    while dns[o]:
        n = dns[o]
        partes.append(dns[o + 1:o + 1 + n].decode('ascii'))
        o += 1 + n
    return '.'.join(partes), o + 1


def proyectar(ts, raw):
    o, vlan = 14, None
    tipo = struct.unpack('!H', raw[12:14])[0]
    if tipo == 0x8100:
        vlan = struct.unpack('!H', raw[14:16])[0] & 0xFFF
        tipo = struct.unpack('!H', raw[16:18])[0]
        o = 18
    assert tipo == 0x0800, 'no_ipv4'
    ihl = (raw[o] & 15) * 4
    ip = raw[o:o + struct.unpack('!H', raw[o + 2:o + 4])[0]]
    assert ip[9] == 17, 'no_udp'
    src = '.'.join(map(str, ip[12:16]))
    dst = '.'.join(map(str, ip[16:20]))
    sport, dport, ulen = struct.unpack('!HHH', ip[ihl:ihl + 6])
    dns = ip[ihl + 8:ihl + ulen]
    did, fl, qd, an, ns, ar = struct.unpack('!HHHHHH', dns[:12])
    qn, p = nombre(dns, 12)
    qtype, qclass = struct.unpack('!HH', dns[p:p + 4])
    return dict(ts=round(ts, 6), vlan=vlan, src=src, sport=sport, dst=dst, dport=dport,
                ip_id=struct.unpack('!H', ip[4:6])[0], ttl=ip[8], ip_len=len(ip),
                dns_id=did, qr=fl >> 15, opcode=(fl >> 11) & 15, rcode=fl & 15,
                qd=qd, an=an, ns=ns, ar=ar, qname=qn, qtype=qtype, qclass=qclass,
                sha256_trama=hashlib.sha256(raw).hexdigest(),
                sha256_ip=hashlib.sha256(ip).hexdigest(),
                sha256_dns=hashlib.sha256(dns).hexdigest())


def referencia(ruta, consultas):
    filas = [proyectar(t, r) for t, r in tramas(ruta)]
    grupos = {}
    for f in filas:
        grupos.setdefault(f['sha256_ip'], []).append(f)
    duplicados = [dict(sha256_ip=k, copias=len(v),
                       separacion_us=round((v[-1]['ts'] - v[0]['ts']) * 1e6, 1),
                       tramas_l2_distintas=len({x['sha256_trama'] for x in v}),
                       vlans=sorted({str(x['vlan']) for x in v}))
                  for k, v in grupos.items()]
    pares = []
    for c in consultas:
        q = [f for f in filas if f['qr'] == 0 and f['dns_id'] == c['id'] and f['src'] == CLIENTE
             and f['sport'] == c['puerto'] and f['dst'] == SERVIDOR and f['dport'] == 53
             and f['sha256_dns'] == c['sha256_consulta']]
        r = [f for f in filas if f['qr'] == 1 and f['dns_id'] == c['id'] and f['src'] == SERVIDOR
             and f['sport'] == 53 and f['dst'] == CLIENTE and f['dport'] == c['puerto']
             and f['sha256_dns'] == c['sha256_respuesta']]
        pares.append(dict(id=c['id'], puerto_cliente=c['puerto'],
                          consultas_vistas=len(q), respuestas_vistas=len(r),
                          consultas_ip_distintas=len({f['sha256_ip'] for f in q}),
                          respuestas_ip_distintas=len({f['sha256_ip'] for f in r}),
                          rcode=sorted({f['rcode'] for f in r}),
                          tramos=sorted([dict(vlan=f['vlan'], qr=f['qr'], ttl=f['ttl'], ts=f['ts']) for f in q + r],
                                        key=lambda x: (x['qr'], x['ts'])),
                          primera_consulta=min((f['ts'] for f in q), default=None),
                          primera_respuesta=min((f['ts'] for f in r), default=None),
                          rtt_ms=round((min(f['ts'] for f in r) - min(f['ts'] for f in q)) * 1e3, 3) if q and r else None))
    ajenas = [f for f in filas if f['dns_id'] not in IDS]
    return dict(sha256_pcap=hashlib.sha256(Path(ruta).read_bytes()).hexdigest(), tramas=len(filas),
                paquetes_ip_unicos=len(grupos), duplicados=duplicados, emparejamiento=pares,
                tramas_ajenas_a_los_tres_ids=len(ajenas), filas=filas)


def calcular(base):
    base = Path(base)
    consultas = []
    for linea in (base / 'consultas.jsonl').read_text().splitlines():
        x = json.loads(linea)
        consultas.append(dict(id=x['id'], previsto=x['previsto'], puerto=x['puerto'],
                              inicio=x['inicio'], fin=x['fin'],
                              desvio_envio_ms=round((x['inicio'] - x['previsto']) * 1e3, 3),
                              rtt_cliente_ms=round((x['fin'] - x['inicio']) * 1e3, 3),
                              sha256_consulta=hashlib.sha256(bytes.fromhex(x['consulta_hex'])).hexdigest(),
                              sha256_respuesta=hashlib.sha256(bytes.fromhex(x['respuesta_hex'])).hexdigest(),
                              error=x.get('error')))
    refs = {k: referencia(base / f'{k}.pcap', consultas) for k in ('sensor', 'dc1')}
    ok = all(len(consultas) == 3 and not c['error'] for c in consultas)
    for k, r in refs.items():
        # El espejo de Sensor1 ve cada paquete en dos tramos (VLAN 20 antes y VLAN 10 después del
        # enrutado, TTL distinto): no son duplicados. Duplicado = mismos bytes IP repetidos.
        vlans = sorted({str(f['vlan']) for f in r['filas']})
        r['tramos_vlan'] = vlans
        r['duplicados_exactos'] = sum(d['copias'] - 1 for d in r['duplicados'])
        r['ok'] = (r['tramas_ajenas_a_los_tres_ids'] == 0 and r['duplicados_exactos'] == 0 and all(
            p['rcode'] == [0] and all(
                sum(1 for x in p['tramos'] if str(x['vlan']) == v and x['qr'] == qr) == 1
                for v in vlans for qr in (0, 1))
            for p in r['emparejamiento']))
        ok = ok and r['ok']
    return dict(ejecucion='EJEC-20261207T185521Z', cliente=CLIENTE, servidor=SERVIDOR,
                consultas=consultas, referencias=refs, tres_intercambios_unicos_en_ambas=ok)


def main(argv):
    p = calcular(argv[1])
    texto = json.dumps(p, indent=2, ensure_ascii=False) + '\n'
    if '--verificar' in argv:
        pub = (AQUI / 'proyeccion.json').read_text(encoding='utf-8')
        igual = pub == texto
        print('PROYECCION_IDENTICA' if igual else 'PROYECCION_DISTINTA')
        return 0 if igual else 1
    sys.stdout.write(texto)
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv))
