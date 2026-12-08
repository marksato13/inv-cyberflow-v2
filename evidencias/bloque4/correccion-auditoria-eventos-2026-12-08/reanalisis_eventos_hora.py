"""Reanalisis complementario (posterior, no dictaminal) de los eventos CARP/ntpd de HORA-INT-20261207
con el procedimiento corregido (auditoria_eventos_pf), sobre los ficheros brutos de los pfSense copiados
en solo lectura el 2026-12-08T01:54Z, cuando la cadena de la hora seguia dentro de la retencion.

Estado inicial = marcadores historicos del supervisor (inode y tamano; la auditoria historica no
guardaba hash de cola ni de cabeza). Por eso la identidad del fichero inicial se demuestra por inode,
tamano >= marcador y fin de linea exacto en el desplazamiento, no por contenido. Desde ahi el auditor
sigue la cadena completa (todas las rotaciones) hasta la copia, conserva cada tramo con su SHA-256 y
dictamina las ventanas [P, H+156] y [D, H+156]. El dictamen historico (no_aprobada) no cambia.

Uso: python reanalisis_eventos_hora.py <salida_dir>
"""
import hashlib
import json
import re
import sys
from pathlib import Path

REPO = Path(r'C:\Users\markp\Desktop\PY-MEGATRON\PY - PERSONAL\TESIS\CYBERFLOW\cyberflow-v2')
sys.path.insert(0, str(REPO / 'operacion'))
import auditoria_eventos_pf as A  # noqa: E402

DOC = Path(__file__).resolve().parent
BRUTOS = DOC / 'privado' / 'originales' / 'pfsense-brutos-20261208'
L = REPO / 'evidencias' / 'bloque4' / 'hora-integrada-2026-12-07' / 'lanzamiento'
P, D, H = 1796685600, 1796686680, 1796690280
DZ = -5 * 3600
REG = {e['tipo']: e['epoch'] for e in map(json.loads, (L / 'registro.jsonl').read_text().splitlines()) if 'tipo' in e}
MARCAS = {'inicio': (REG['inicio'], json.loads((L / 'eventos-inicio-marcadores.json').read_text())),
          'hora-inicio': (REG['preflight_aprobado'], json.loads((L / 'eventos-hora-inicio-marcadores.json').read_text()))}
FIN = json.loads((L / 'eventos-hora-fin-marcadores.json').read_text())


def listado(equipo):
    texto = (BRUTOS / equipo / 'listado-despues.txt').read_text()
    epoch = int(texto.split()[0])
    out = {}
    for f in re.findall(r'^(/var/log/\S+) (\d+) (\d+)$', texto, re.M):
        # Tamano = el de la copia (tar entre los listados antes/despues, con inodes identicos en ambos):
        # el fichero vivo siguio creciendo despues de copiarse; los rotados no cambian.
        copia = (BRUTOS / equipo / 'f' / Path(f[0]).name).stat().st_size
        assert copia <= int(f[2])
        out[f[0]] = dict(inode=int(f[1]), size=copia, mtime=0)
    return out, epoch


def lector(equipo, lst):
    def leer(nombre, inode, desde, hasta):
        if lst.get(nombre, {}).get('inode') != inode:
            return None
        d = (BRUTOS / equipo / 'f' / Path(nombre).name).read_bytes()
        return d[desde:hasta]
    return leer


def analizar(salida, marca):
    t_marca, marcadores = MARCAS[marca]
    res = {}
    for equipo in ('a', 'b'):
        lst, snap = listado(equipo)
        leer = lector(equipo, lst)
        for tipo in ('system', 'ntpd'):
            base = f'/var/log/{tipo}.log'
            m = marcadores[equipo][tipo]
            ch = {x[1]: x for x in A.cadena(lst, base)}
            ini = next((n for n, x in ch.items() if x[2]['inode'] == m['inode']), None)
            comprob = dict(inode_inicial_en_cadena=ini)
            alm = A.Almacen(Path(salida) / marca / equipo / tipo)
            r = A.Registro(base, alm, estado={})
            if ini is None:
                res[f'{equipo}:{tipo}'] = dict(estado='indeterminado', motivos=['inode_inicial_fuera_de_retencion'], eventos=None)
                continue
            datos = (BRUTOS / equipo / 'f' / Path(ini).name).read_bytes()
            off = m['size']
            comprob.update(tam_actual=len(datos), tam_marcador=off, tam_suficiente=len(datos) >= off,
                           fin_de_linea_en_desplazamiento=off == 0 or datos[off - 1:off] == b'\n')
            previas = [x for x in datos[:off].split(b'\n') if x]
            sig = [x for x in datos[off:].split(b'\n') if x]
            comprob.update(ultima_linea_previa_ts=A.epoch_linea(previas[-1], t_marca, DZ) if previas else None,
                           primera_linea_posterior_ts=A.epoch_linea(sig[0], t_marca, DZ) if sig else None)
            # Estado equivalente al marcador historico (sin hash de cola/cabeza: no se registraba).
            r.e = dict(regla=A.REGLA, base=base, parcial='', inicio_epoch=t_marca, inicio_offset=off, desfase_s=DZ,
                       limite_inicial_ts=comprob['ultima_linea_previa_ts'], primer_poll_epoch=t_marca,
                       ultimo_poll_epoch=t_marca, polls=0, polls_fallidos=0, reintentos=0, continuidad=True, fatales=0,
                       incidencias=[], eventos=[], lineas=0, ilegibles=0, desorden=0, bytes=0, ultima_ts=None,
                       ficheros_vistos=[m['inode']], tramos=0, rotaciones=0, hueco_max_poll_s=0.0,
                       inode=m['inode'], offset=off, cola_len=0, cola=A.sha(b''), cabeza_len=0, cabeza=A.sha(b''),
                       identidad_inicial='inode+tamano+fin_de_linea (sin hash historico)')
            if not (comprob['tam_suficiente'] and comprob['fin_de_linea_en_desplazamiento']):
                r.e['continuidad'] = False
                r.e['incidencias'].append(dict(tipo='identidad_inicial_no_demostrada', poll=0))
            r.avanzar(lst, leer, snap, DZ)
            f = FIN[equipo][tipo]
            fin_ok = any(x[2]['inode'] == f['inode'] and x[2]['size'] >= f['size'] for x in ch.values())
            ventanas = {}
            for nombre, (a, b) in (('P_a_H+156', (P, H + 156)), ('D_a_H+156', (D, H + 156))):
                if a < t_marca + A.TOLERANCIA_S:
                    continue
                dd = A.dictamen(r.e, a, b)
                if not fin_ok:
                    dd = dict(dd, estado='indeterminado', motivos=dd['motivos'] + ['marcador_final_incoherente'], eventos=None)
                ventanas[nombre] = {k: dd[k] for k in ('estado', 'motivos', 'eventos', 'eventos_observados', 'rotaciones', 'lineas', 'ilegibles')}
            res[f'{equipo}:{tipo}'] = dict(comprobaciones=comprob, rotaciones_seguidas=r.e['rotaciones'], tramos=r.e['tramos'],
                                           bytes_leidos=r.e['bytes'], incidencias=r.e['incidencias'],
                                           marcador_final_coherente=fin_ok, ventanas=ventanas,
                                           almacen=A.verificar_almacen(alm.dir), copia_epoch=snap,
                                           tramos_indice=[json.loads(x) for x in (alm.dir / 'tramos.jsonl').read_text().splitlines()]
                                           if (alm.dir / 'tramos.jsonl').exists() else [])
    return res


def ventana_guardada(equipo):
    """La ventana filtrada que se guardo a las 20:14 locales debe salir igual de la copia de las 20:54."""
    lst, _ = listado(equipo)
    orden = [x[1] for x in reversed(A.cadena(lst, '/var/log/system.log'))]
    lineas = b''.join((BRUTOS / equipo / 'f' / Path(n).name).read_bytes() for n in orden).split(b'\n')
    sel = [x for x in lineas if len(x) > 15 and x[:3] == b'Dec' and x[4:6] == b' 7' and b'18:20:00' <= x[7:15] <= b'19:40:36']
    nuevo = hashlib.sha256(b''.join(x + b'\n' for x in sel)).hexdigest()
    guardada = (DOC / 'privado' / 'originales' / 'pfsense-ventana' / f'system-{equipo}-ventana.log').read_bytes()
    return dict(sha256_recalculada=nuevo, sha256_guardada_20h14=hashlib.sha256(guardada).hexdigest(),
                coincide=nuevo == hashlib.sha256(guardada).hexdigest(), lineas=len(sel))


if __name__ == '__main__':
    salida = Path(sys.argv[1])
    out = dict(regla=A.REGLA, dictaminal=False, nota=__doc__.split('\n\n')[1].replace('\n', ' '),
               ventana_guardada={e: ventana_guardada(e) for e in ('a', 'b')},
               desde_marcador={m: analizar(salida, m) for m in MARCAS})
    (salida / 'reanalisis.json').write_text(json.dumps(out, indent=1, ensure_ascii=False) + '\n', encoding='utf-8')
    for m, rr in out['desde_marcador'].items():
        for k, v in rr.items():
            print(m, k, v.get('rotaciones_seguidas'), {n: (w['estado'], w['motivos'], None if w['eventos'] is None else len(w['eventos']))
                                                     for n, w in v.get('ventanas', {}).items()}, v.get('almacen', {}).get('problemas'),
                  v.get('comprobaciones', {}).get('fin_de_linea_en_desplazamiento'))
    print(out['ventana_guardada'])
