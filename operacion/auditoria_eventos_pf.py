"""Auditoria incremental de eventos CARP/ntpd en los registros de los pfSense (auditoria_eventos_v2).

Sustituye, para ejecuciones nuevas, a ejecutar_tres_tandas_ntp.leer_eventos (que solo admitia UNA
rotacion y fallo en HORA-INT-20261207). Aqui un vigilante consulta cada `periodo` segundos y sigue la
cadena completa de newsyslog (base, base.0, base.1, ... con o sin compresion .gz/.bz2/.xz):

- identidad del fichero por inode y, cuando la rotacion comprime (inode nuevo), por contenido:
  SHA-256 de la cabeza (primeros bytes) y de la cola ya leida (bytes previos al desplazamiento);
- cada tramo leido se conserva (gzip, un miembro por tramo) con su SHA-256, fichero, inode y rango, de
  modo que la continuidad se puede volver a demostrar sin el laboratorio;
- truncamiento, sustitucion (contenido ya leido cambiado), perdida (fichero salido de la retencion o
  borrado), desorden entre ficheros, lineas ilegibles y consultas fallidas quedan registrados.

Regla de dictamen: solo hay "sin_eventos" si la cobertura de la ventana esta DEMOSTRADA (cadena
continua desde antes de `desde` hasta una consulta posterior a `hasta`). Cualquier hueco da
"indeterminado" con eventos=None; los eventos observados se informan aparte. Una ausencia nunca es cero.
Memoria acotada: el estado es O(1) y cada consulta lee como mucho lo escrito desde la anterior.
"""
from contextlib import nullcontext
import bz2
import datetime as dt
import functools
import gzip
import hashlib
import json
import lzma
import os
import re
import shlex
import subprocess
import sys
import time
from pathlib import Path

REGLA = 'auditoria_eventos_v2'
PATRON = re.compile(r'carp|ntpd|clock.*step', re.I)   # identica a ejecutar_tres_tandas_ntp.verificar_eventos
DESCOMPRIMIR = {'.gz': gzip.decompress, '.bz2': bz2.decompress, '.xz': lzma.decompress}
CABEZA = 4096
COLA = 4096
MAX_PARCIAL = 65536
TOLERANCIA_S = 2          # resolucion de syslog (segundos enteros) + margen
FATALES = ('truncado', 'sustituido', 'perdida', 'desorden_entre_ficheros', 'linea_excesiva',
           'cadena_incoherente', 'lectura_incoherente')
MESES = {m: i for i, m in enumerate(('Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep',
                                     'Oct', 'Nov', 'Dec'), 1)}
TS = re.compile(rb'^(?:<\d+>)?([A-Z][a-z]{2}) +(\d{1,2}) (\d\d):(\d\d):(\d\d) ')


def sha(b):
    return hashlib.sha256(b).hexdigest()


def epoch_linea(linea, ref_epoch, desfase_s):
    """Epoch de una linea rfc3164 (sin anio): se elige el anio que deja la fecha mas cerca de ref."""
    m = TS.match(linea)
    if not m or m.group(1).decode() not in MESES:
        return None
    # La eleccion del anio solo depende del dia de referencia: cache por (fecha de la linea, dia de ref).
    return _epoch_cache(m.group(1), m.group(2), m.group(3), m.group(4), m.group(5),
                        int(ref_epoch // 86400) * 86400 + 43200, desfase_s)


@functools.lru_cache(maxsize=8192)
def _epoch_cache(mes_b, dia_b, hh_b, mm_b, ss_b, ref_epoch, desfase_s):
    mes, dia = MESES[mes_b.decode()], int(dia_b)
    hh, mm, ss = int(hh_b), int(mm_b), int(ss_b)
    ref = dt.datetime.fromtimestamp(ref_epoch, dt.timezone(dt.timedelta(seconds=desfase_s)))
    mejor = None
    for anio in (ref.year - 1, ref.year, ref.year + 1):
        try:
            t = dt.datetime(anio, mes, dia, hh, mm, ss, tzinfo=ref.tzinfo).timestamp()
        except ValueError:
            continue
        if mejor is None or abs(t - ref_epoch) < abs(mejor - ref_epoch):
            mejor = t
    return mejor


def cadena(listado, base):
    """Ficheros de la cadena de `base` en orden de antiguedad creciente: [(indice, nombre, info)].

    indice -1 = fichero vivo; 0, 1, ... = rotados (base.N o base.N.<compresion>).
    """
    out = []
    for nombre, info in listado.items():
        if nombre == base:
            out.append((-1, nombre, info))
            continue
        m = re.fullmatch(re.escape(base) + r'\.(\d+)(\.gz|\.bz2|\.xz)?', nombre)
        if m:
            out.append((int(m.group(1)), nombre, info))
    return sorted(out, key=lambda x: x[0])


class Almacen:
    """Evidencia incremental de un registro: tramos gzip + indice jsonl + estado json (escritura atomica)."""

    def __init__(self, directorio):
        self.dir = Path(directorio)
        self.dir.mkdir(parents=True, exist_ok=True)
        self.bruto, self.indice, self.estado = self.dir / 'tramos.gz', self.dir / 'tramos.jsonl', self.dir / 'estado.json'

    def guardar_tramo(self, meta, datos):
        miembro = gzip.compress(datos, mtime=0)
        with self.bruto.open('ab') as f:
            desde = f.tell()
            f.write(miembro)
            f.flush()
            os.fsync(f.fileno())
        meta = dict(meta, gz_desde=desde, gz_bytes=len(miembro))
        with self.indice.open('a', encoding='utf-8', newline='\n') as f:
            f.write(json.dumps(meta, sort_keys=True) + '\n')
            f.flush()
            os.fsync(f.fileno())

    def guardar_estado(self, estado):
        tmp = self.estado.with_suffix('.tmp')
        tmp.write_text(json.dumps(estado, sort_keys=True), encoding='utf-8')
        os.replace(tmp, self.estado)

    def leer_estado(self):
        return json.loads(self.estado.read_text(encoding='utf-8')) if self.estado.exists() else None


class Reintentar(Exception):
    """La lectura no fue coherente con el listado (carrera con una rotacion): se repite la consulta."""


class Registro:
    """Seguimiento incremental de un fichero de registro con rotaciones (logica pura, sin red).

    Cada consulta es transaccional: si alguna lectura no coincide con el listado (inode distinto antes o
    despues de leer, longitud distinta), el estado y la evidencia no cambian y se reintenta en la
    siguiente consulta. Solo los hechos comprobados (truncamiento, sustitucion, perdida...) rompen la
    continuidad.
    """

    def __init__(self, base, almacen, estado=None):
        self.base, self.alm = base, almacen
        self.e = estado or almacen.leer_estado()
        self._pend = []

    # ---- utilidades ----
    def _anota(self, tipo, **datos):
        self.e['incidencias'].append(dict(tipo=tipo, poll=self.e['polls'], **datos))
        self.e['incidencias'] = self.e['incidencias'][-500:]
        if tipo in FATALES:
            self.e['continuidad'] = False
            self.e['fatales'] = self.e.get('fatales', 0) + 1

    def _leer(self, leer, nombre, inode, desde, hasta):
        d = leer(nombre, inode, desde, hasta)
        if d is None or (hasta is not None and len(d) != hasta - desde):
            raise Reintentar(nombre)
        return d

    def _visto(self, inode):
        if inode not in self.e['ficheros_vistos']:
            self.e['ficheros_vistos'] = (self.e['ficheros_vistos'] + [inode])[-64:]

    def _fijar(self, inode, offset, bloque_fin, cabeza=None):
        """Estado tras leer hasta `offset`; bloque_fin = ultimos bytes leidos (para la cola)."""
        e = self.e
        cola = bloque_fin[-COLA:]
        e['inode'], e['offset'], e['cola_len'], e['cola'] = inode, offset, len(cola), sha(cola)
        if cabeza is not None:
            e['cabeza_len'], e['cabeza'] = len(cabeza[:CABEZA]), sha(cabeza[:CABEZA])

    # ---- arranque ----
    def iniciar(self, listado, leer, ahora, desfase_s):
        vivo = listado.get(self.base)
        if vivo is None:
            raise RuntimeError('registro_ausente:' + self.base)
        tam = vivo['size']
        ini = max(0, tam - COLA)
        datos = self._leer(leer, self.base, vivo['inode'], ini, tam)
        cab = datos if ini == 0 else self._leer(leer, self.base, vivo['inode'], 0, min(CABEZA, tam))
        partes = datos.split(b'\n')
        parcial = partes.pop()            # b'' si termina en salto de linea
        completas = [x for x in (partes[1:] if ini else partes) if x]
        self.e = dict(regla=REGLA, base=self.base, parcial=parcial.decode('latin-1'),
                      inicio_epoch=ahora, inicio_offset=tam, desfase_s=desfase_s,
                      limite_inicial_ts=epoch_linea(completas[-1], ahora, desfase_s) if completas else None,
                      primer_poll_epoch=ahora, ultimo_poll_epoch=ahora, polls=0, polls_fallidos=0,
                      reintentos=0, continuidad=True, fatales=0, incidencias=[], eventos=[], lineas=0,
                      ilegibles=0, desorden=0, bytes=0, ultima_ts=None, ficheros_vistos=[vivo['inode']],
                      tramos=0, rotaciones=0, hueco_max_poll_s=0.0)
        self._fijar(vivo['inode'], tam, datos, cabeza=cab)
        self.alm.guardar_estado(self.e)
        return self.e

    # ---- lineas y tramos ----
    def _lineas(self, datos, fichero, inode, ref, cierre):
        e = self.e
        buf = e['parcial'].encode('latin-1') + datos
        partes = buf.split(b'\n')
        resto = partes.pop()
        if cierre and resto:
            partes.append(resto)
            resto = b''
        if len(resto) > MAX_PARCIAL:
            self._anota('linea_excesiva', fichero=fichero, bytes=len(resto))
            resto = b''
        e['parcial'] = resto.decode('latin-1')
        primera = ultima = None
        n = 0
        for ln in partes:
            if not ln:
                continue
            n += 1
            e['lineas'] += 1
            t = epoch_linea(ln, ref, e['desfase_s'])
            if t is None:
                e['ilegibles'] += 1
            else:
                if e['ultima_ts'] is not None and t < e['ultima_ts'] - 60:
                    e['desorden'] += 1
                e['ultima_ts'] = t if e['ultima_ts'] is None else max(t, e['ultima_ts'])
                primera = t if primera is None else primera
                ultima = t
            texto = ln.decode('latin-1')
            if PATRON.search(texto):
                e['eventos'].append(dict(ts=t, fichero=fichero, inode=inode, texto=texto[:300]))
        return primera, ultima, n

    def _consumir(self, fichero, inode, desde, datos, ref, cierre, origen):
        if not datos and not cierre:
            return None
        previa = self.e['ultima_ts']
        primera, ultima, n = self._lineas(datos, fichero, inode, ref, cierre)
        if origen != 'seguido' and previa is not None and primera is not None and primera < previa - 60:
            self._anota('desorden_entre_ficheros', fichero=fichero, primera=primera, anterior=previa)
        self.e['bytes'] += len(datos)
        self.e['tramos'] += 1
        self._pend.append((dict(n=self.e['tramos'], poll=self.e['polls'], fichero=fichero, inode=inode,
                                desde=desde, hasta=desde + len(datos), sha256=sha(datos), fin_fichero=cierre,
                                lineas=n, primera_ts=primera, ultima_ts=ultima, origen=origen), datos))

    # ---- consulta ----
    def avanzar(self, listado, leer, ahora, desfase_s=None):
        copia = json.loads(json.dumps(self.e))
        self._pend = []
        try:
            self._avanzar(listado, leer, ahora, desfase_s)
        except Reintentar as exc:
            self.e, self._pend = copia, []
            self.e['reintentos'] += 1
            self.e['incidencias'] = (self.e['incidencias'] + [dict(tipo='consulta_reintentada', poll=self.e['polls'] + 1,
                                                                   fichero=str(exc))])[-500:]
            self.alm.guardar_estado(self.e)
            return self.e
        for meta, datos in self._pend:
            self.alm.guardar_tramo(meta, datos)
        self._pend = []
        self.alm.guardar_estado(self.e)
        return self.e

    def _avanzar(self, listado, leer, ahora, desfase_s):
        e = self.e
        e['polls'] += 1
        e['hueco_max_poll_s'] = max(e['hueco_max_poll_s'], ahora - e['ultimo_poll_epoch'])
        e['ultimo_poll_epoch'] = ahora
        if desfase_s is not None and desfase_s != e['desfase_s']:
            self._anota('desfase_horario_cambiado', antes=e['desfase_s'], despues=desfase_s)
        ch = cadena(listado, self.base)
        vivo = next((x for x in ch if x[0] == -1), None)
        if vivo is None:
            raise Reintentar('vivo_ausente')
        if vivo[2]['inode'] == e['inode']:
            self._seguir(vivo[1], vivo[2], leer, ahora, cierre=False)
        else:
            self._rotacion(ch, vivo, leer, ahora)

    def _seguir(self, nombre, info, leer, ahora, cierre, datos_completos=None):
        """Lee el fichero seguido desde offset hasta su final; verifica la cola ya leida."""
        e = self.e
        tam = len(datos_completos) if datos_completos is not None else info['size']
        if tam < e['offset']:
            self._anota('truncado', fichero=nombre, inode=info['inode'], tam=tam, offset=e['offset'])
            return False
        a = e['offset'] - e['cola_len']
        bloque = datos_completos[a:tam] if datos_completos is not None else self._leer(leer, nombre, info['inode'], a, tam)
        if sha(bloque[:e['cola_len']]) != e['cola']:
            self._anota('sustituido', fichero=nombre, inode=info['inode'])
            return False
        # Un rotado comprimido tiene inode nuevo: el tramo conserva la identidad seguida (inode original).
        ident = e['inode'] if datos_completos is not None else info['inode']
        self._consumir(nombre, ident, e['offset'], bloque[e['cola_len']:], ahora, cierre, 'seguido')
        self._fijar(ident, tam, bloque, cabeza=bloque if a == 0 else None)
        return True

    def _rotacion(self, ch, vivo, leer, ahora):
        e = self.e
        rotados = [x for x in ch if x[0] >= 0]
        comp = lambda n: next((s for s in DESCOMPRIMIR if n.endswith(s)), None)  # noqa: E731
        pos, datos_viejo = None, None
        for i, (_, nombre, info) in enumerate(rotados):
            if info['inode'] == e['inode'] and not comp(nombre):
                pos = i
                break
        if pos is None and e['cabeza_len'] > 0:
            for i, (_, nombre, info) in enumerate(rotados):
                if not comp(nombre) or info['inode'] in e['ficheros_vistos']:
                    continue
                try:
                    d = DESCOMPRIMIR[comp(nombre)](self._leer(leer, nombre, info['inode'], 0, None))
                except Reintentar:
                    raise
                except Exception:   # noqa: BLE001 - comprimido ilegible: no identifica nada
                    continue
                if len(d) >= e['offset'] and sha(d[:e['cabeza_len']]) == e['cabeza'] and \
                        sha(d[e['offset'] - e['cola_len']:e['offset']]) == e['cola']:
                    pos, datos_viejo = i, d
                    break
        if pos is None:
            self._anota('perdida', inode=e['inode'], offset=e['offset'], ultima_ts=e['ultima_ts'],
                        disponibles=[[n, x['inode']] for _, n, x in rotados])
            self._reabrir(vivo, leer, ahora)
            return
        indices = [x[0] for x in rotados[:pos + 1]]
        if indices != list(range(pos + 1)):
            self._anota('cadena_incoherente', indices=indices)
        _, nombre, info = rotados[pos]
        if not self._seguir(nombre, info, leer, ahora, cierre=True, datos_completos=datos_viejo):
            self._reabrir(vivo, leer, ahora)
            return
        e['rotaciones'] += 1
        for _, nombre2, info2 in reversed(rotados[:pos]):
            if info2['inode'] in e['ficheros_vistos'] and not comp(nombre2):
                self._anota('cadena_incoherente', fichero=nombre2, inode=info2['inode'])
            if comp(nombre2):
                try:
                    d = DESCOMPRIMIR[comp(nombre2)](self._leer(leer, nombre2, info2['inode'], 0, None))
                except Reintentar:
                    raise
                except Exception:   # noqa: BLE001
                    self._anota('perdida', fichero=nombre2, motivo='comprimido_ilegible')
                    continue
            else:
                d = self._leer(leer, nombre2, info2['inode'], 0, info2['size'])
            self._visto(info2['inode'])
            self._consumir(nombre2, info2['inode'], 0, d, ahora, True, 'intermedio')
            e['rotaciones'] += 1
        self._reabrir(vivo, leer, ahora)

    def _reabrir(self, vivo, leer, ahora):
        e = self.e
        _, nombre, info = vivo
        datos = self._leer(leer, nombre, info['inode'], 0, info['size'])
        e['parcial'] = ''
        self._visto(info['inode'])
        self._consumir(nombre, info['inode'], 0, datos, ahora, False, 'vivo_desde_0')
        self._fijar(info['inode'], len(datos), datos, cabeza=datos)


def dictamen(estado, desde, hasta):
    """Dictamen de la ventana [desde, hasta] (epoch) para un registro."""
    motivos = []
    if not estado['continuidad']:
        motivos += sorted({i['tipo'] for i in estado['incidencias'] if i['tipo'] in FATALES})
    if estado['inicio_epoch'] > desde - TOLERANCIA_S:
        motivos.append('vigilancia_iniciada_despues_de_desde')
    if estado['ultimo_poll_epoch'] < hasta + TOLERANCIA_S:
        motivos.append('sin_consulta_posterior_a_hasta')
    lim = estado.get('limite_inicial_ts')
    if lim is not None and lim > desde + TOLERANCIA_S:
        motivos.append('limite_inicial_posterior_a_desde')
    dentro = [x for x in estado['eventos']
              if x['ts'] is None or desde - TOLERANCIA_S <= x['ts'] <= hasta + TOLERANCIA_S]
    base = dict(regla=REGLA, base=estado['base'], desde=desde, hasta=hasta, polls=estado['polls'],
                rotaciones=estado['rotaciones'], tramos=estado['tramos'], lineas=estado['lineas'],
                ilegibles=estado['ilegibles'], hueco_max_poll_s=round(estado['hueco_max_poll_s'], 3),
                eventos_observados=dentro)
    if motivos:
        return dict(base, estado='indeterminado', motivos=motivos, eventos=None)
    return dict(base, estado='con_eventos' if dentro else 'sin_eventos', motivos=[], eventos=dentro)


def verificar_almacen(directorio, ref_desfase_s=None):
    """Recomprueba sin laboratorio la evidencia conservada: SHA-256 de cada tramo y continuidad.

    Continuidad: dentro de un inode, cada tramo empieza donde acabo el anterior; al cambiar de inode, el
    anterior estaba cerrado (fin_fichero) y el nuevo empieza en 0.
    """
    d = Path(directorio)
    archivo, indice = d / 'tramos.gz', d / 'tramos.jsonl'
    bytes_almacen = archivo.stat().st_size if archivo.exists() else 0
    problemas, prev, eventos, lineas = [], None, 0, 0
    cursor_gz = 0
    with (archivo.open('rb') if archivo.exists() else nullcontext(None)) as bruto, (
            indice.open(encoding='utf-8') if indice.exists() else nullcontext(())) as entradas:
        for linea in entradas:
            m = json.loads(linea)
            if m['gz_desde'] != cursor_gz or m['gz_bytes'] <= 0 or m['n'] != (prev['n'] + 1 if prev else 1):
                problemas.append(('indice_gzip_discontinuo', m['n']))
            cursor_gz = m['gz_desde'] + m['gz_bytes']
            if bruto is not None:
                bruto.seek(m['gz_desde'])
            datos = gzip.decompress(bruto.read(m['gz_bytes']) if bruto is not None else b'')
            if sha(datos) != m['sha256'] or len(datos) != m['hasta'] - m['desde']:
                problemas.append(('sha', m['n']))
            eventos += sum(1 for x in datos.split(b'\n') if PATRON.search(x.decode('latin-1')))
            if prev is not None:
                if m['inode'] == prev['inode'] and not prev['fin_fichero']:
                    if m['desde'] != prev['hasta']:
                        problemas.append(('hueco_en_fichero', m['n']))
                elif not prev['fin_fichero']:
                    problemas.append(('fichero_previo_sin_cerrar', m['n']))
                elif m['desde'] != 0:
                    problemas.append(('fichero_nuevo_no_desde_0', m['n']))
            prev = m
            lineas += m['lineas']
    if cursor_gz != bytes_almacen:
        problemas.append(('tamaño_gzip_distinto', cursor_gz))
    return dict(tramos=0 if prev is None else prev['n'], problemas=problemas, lineas=lineas,
                eventos_en_tramos=eventos, bytes_almacen=bytes_almacen)


# ---------------- acceso remoto (pfSense, FreeBSD) ----------------
EQUIPOS = {'a': 'admin@10.10.10.2', 'b': 'admin@10.10.10.3'}
REGISTROS = ('/var/log/system.log', '/var/log/ntpd.log')


def ssh(host, orden, timeout=20):
    r = subprocess.run(['ssh', '-n', '-o', 'BatchMode=yes', '-o', 'ConnectTimeout=8', host, orden],
                       capture_output=True, timeout=timeout)
    return r.returncode, r.stdout, r.stderr


def listar(host, run=ssh):
    """Listado de las cadenas + reloj del equipo: ({nombre: {inode,size,mtime}}, epoch, desfase_s)."""
    globs = ' '.join(f'{b} {b}.*' for b in REGISTROS)
    rc, out, err = run(host, f"date +'%s %z'; stat -f '%N %i %z %m' {globs} 2>/dev/null; true")
    if rc:
        raise RuntimeError('listado_fallido:' + err.decode(errors='replace')[-200:])
    filas = out.decode().splitlines()
    epoch_s, z = filas[0].split()
    desfase = (1 if z[0] == '+' else -1) * (int(z[1:3]) * 3600 + int(z[3:5]) * 60)
    listado = {}
    for f in filas[1:]:
        n, i, s, m = f.rsplit(' ', 3)
        listado[n] = dict(inode=int(i), size=int(s), mtime=int(m))
    return listado, int(epoch_s), desfase


def lector(host, run=ssh):
    """leer(nombre, inode, desde, hasta) con comprobacion de inode antes y despues de leer."""
    def leer(nombre, inode, desde, hasta):
        q = shlex.quote(nombre)
        rango = f'tail -c +{desde + 1} {q}' + ('' if hasta is None else f' | head -c {hasta - desde}')
        rc, out, _ = run(host, f"i1=$(stat -f %i {q}); {rango}; i2=$(stat -f %i {q}); "
                               f"printf '\\n#%s %s' \"$i1\" \"$i2\"", timeout=60)
        cuerpo, _, pie = out.rpartition(b'\n#')
        try:
            i1, i2 = (int(x) for x in pie.split())
        except ValueError:
            return None
        if rc or i1 != inode or i2 != inode:
            return None
        return cuerpo
    return leer


SOLICITUD = 'consultar'


def vigilar(directorio, hasta, periodo=60, run=ssh, reloj=time.time, dormir=time.sleep, equipos=EQUIPOS):
    """Bucle del vigilante: consulta cada `periodo` s hasta pasar `hasta`; una consulta extra final.

    Entre consultas mira cada segundo el fichero `consultar` del directorio: si existe, lo borra y
    consulta en el acto (el supervisor lo usa para cerrar una ventana sin esperar el periodo). La
    consulta final empieza en cuanto pasa `hasta`, no al cumplirse el periodo."""
    solicitud = Path(directorio) / SOLICITUD
    regs = {}
    for n, host in equipos.items():
        listado, ep, dz = listar(host, run)
        for b in REGISTROS:
            r = Registro(b, Almacen(Path(directorio) / n / Path(b).name))
            r.iniciar(listado, lector(host, run), reloj(), dz)
            regs[(n, b)] = (r, host)
    print(json.dumps(dict(evento='inicio', regla=REGLA, epoch=reloj())), flush=True)
    while True:
        objetivo = reloj() + periodo
        ultimo = reloj() > hasta + TOLERANCIA_S   # la consulta final debe valer para dictamen(..., hasta)
        for n, host in equipos.items():
            try:
                listado, ep, dz = listar(host, run)
            except Exception as exc:   # noqa: BLE001 - consulta fallida: se registra y se reintenta
                for b in REGISTROS:
                    r = regs[(n, b)][0]
                    r.e['polls_fallidos'] += 1
                    r.e['incidencias'] = (r.e['incidencias'] + [dict(tipo='consulta_fallida', epoch=reloj(),
                                                                     detalle=str(exc)[:200])])[-500:]
                    r.alm.guardar_estado(r.e)
                continue
            for b in REGISTROS:
                regs[(n, b)][0].avanzar(listado, lector(host, run), reloj(), dz)
        print(json.dumps(dict(evento='poll', epoch=reloj(),
                              continuidad={f'{n}{b}': r.e['continuidad'] for (n, b), (r, _) in regs.items()})), flush=True)
        if ultimo:
            break
        while True:
            ahora = reloj()
            if ahora >= objetivo or (ahora > hasta + TOLERANCIA_S) or solicitud.exists():
                break
            dormir(max(0.05, min(1.0, objetivo - ahora, hasta + TOLERANCIA_S + 0.5 - ahora)))
        try:
            solicitud.unlink()
        except FileNotFoundError:
            pass
    return {f'{n}:{b}': r.e for (n, b), (r, _) in regs.items()}


def esperar_consulta(directorio, despues_de, plazo_s=120, reloj=time.time, dormir=time.sleep, esperados=4):
    """Pide una consulta inmediata y espera a que TODOS los registros tengan una posterior a `despues_de`.
    Devuelve True si llego a tiempo; False si no (el dictamen sera entonces indeterminado)."""
    limite = reloj() + plazo_s
    (Path(directorio) / SOLICITUD).write_text(str(despues_de))
    while reloj() < limite:
        estados = list(Path(directorio).glob('*/*/estado.json'))
        try:
            ultimos = [json.loads(p.read_text(encoding='utf-8')).get('ultimo_poll_epoch') or 0 for p in estados]
        except (ValueError, OSError):
            ultimos = []   # escritura atomica en curso: se vuelve a mirar
        if len(ultimos) >= esperados and min(ultimos) > despues_de + TOLERANCIA_S:
            return True
        dormir(0.5)
    return False


def preparado(directorio, esperados=4):
    """El vigilante ya fijo el limite inicial de todos los registros."""
    return len(list(Path(directorio).glob('*/*/estado.json'))) >= esperados


def dictamen_dir(directorio, desde, hasta, esperados=4):
    """Dictamen conjunto de todos los registros conservados en `directorio` (equipo/registro).
    Si falta alguno de los `esperados` registros el dictamen es indeterminado (ausencia != cero)."""
    out = {}
    for est in sorted(Path(directorio).glob('*/*/estado.json')):
        e = json.loads(est.read_text(encoding='utf-8'))
        out[f'{est.parent.parent.name}:{e["base"]}'] = dict(dictamen(e, desde, hasta),
                                                            almacen=verificar_almacen(est.parent))
    estados = {v['estado'] for v in out.values()}
    if (len(out) < esperados or 'indeterminado' in estados
            or any(v['almacen']['problemas'] for v in out.values())):
        glob = 'indeterminado'
    elif 'con_eventos' in estados:
        glob = 'con_eventos'
    else:
        glob = 'sin_eventos'
    return dict(regla=REGLA, estado=glob, desde=desde, hasta=hasta, registros=out)


if __name__ == '__main__':
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument('--dir', required=True)
    ap.add_argument('--hasta-epoch', type=float, required=True)
    ap.add_argument('--periodo', type=float, default=60)
    a = ap.parse_args()
    vigilar(a.dir, a.hasta_epoch, a.periodo)
    sys.exit(0)
