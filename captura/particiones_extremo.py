"""Almacén temporal del contraste, particionado por tupla TCP completa."""
from collections.abc import Mapping
import json
import marshal
from functools import lru_cache
import zlib
import os
from pathlib import Path
import sqlite3
import statistics
from tempfile import mkdtemp

if __package__:
    from .lector_pcap import Paquete
else:
    from lector_pcap import Paquete

ParticionesError = sqlite3.Error

@lru_cache(maxsize=8192)
def base_texto(base):
    return json.dumps(base)



class Conexiones(Mapping):
    def __init__(self, db, lado, tipo_evento):
        self.db, self.lado, self.tipo_evento = db, lado, tipo_evento
        self.cantidades = {}

    def __getitem__(self, clave):
        if clave not in self.cantidades:
            raise KeyError(clave)
        (serie,) = self.db.execute('SELECT serie FROM conexiones WHERE lado=? AND clave=?',
                                   (self.lado, json.dumps(clave))).fetchone()
        return [(self.tipo_evento(Paquete(*p), copias, set(vlans)), sentido)
                for p, copias, vlans, sentido in marshal.loads(zlib.decompress(serie))]

    def guardar(self, clave, filas):
        self.cantidades[clave] = len(filas)
        serie = marshal.dumps([(tuple(vars(e.p).values()), e.copias, list(e.vlan), sentido) for e, sentido in filas])
        self.db.execute('INSERT INTO conexiones VALUES (?, ?, ?)', (self.lado, json.dumps(clave), zlib.compress(serie, 1)))

    def __len__(self):
        return len(self.cantidades)

    def __iter__(self):
        return iter(self.cantidades)

    def keys(self):
        return self.cantidades.keys()


class Particiones:
    def __init__(self, directorio):
        self.directorio = Path(directorio).resolve(strict=True)

    def __enter__(self):
        self.temporal = Path(mkdtemp(prefix='extremo-', dir=self.directorio))
        try:
            self.db = sqlite3.connect(self.temporal / 'particiones.sqlite')
            # El runner fija cuota de DB/fichero y la raiz exclusiva; sin runner se
            # conserva la interfaz tecnica previa, no una garantia de cuota.
            limite = os.environ.get('CF_SQLITE_MAX_BYTES')
            if limite is not None:
                limite = int(limite)
                pagina = self.db.execute('PRAGMA page_size').fetchone()[0]
                if limite < 16 * pagina:
                    raise ValueError('cuota SQLite insuficiente')
                self.db.execute('PRAGMA max_page_count=' + str(limite // pagina))
                self.db.execute('PRAGMA temp_store=MEMORY')
                self.db.execute('PRAGMA journal_mode=DELETE')
            self.db.executescript('''
                PRAGMA cache_size=-8192;
                CREATE TABLE paquetes (lado INTEGER, base TEXT, orden INTEGER, ts REAL, trama TEXT,
                                       PRIMARY KEY (lado, base, orden)) WITHOUT ROWID;
                CREATE TABLE conexiones (lado INTEGER, clave TEXT, serie TEXT,
                                         PRIMARY KEY (lado, clave)) WITHOUT ROWID;
                CREATE TABLE pares (extremo REAL, sensor REAL, desfase REAL, residual REAL);
            ''')
        except BaseException:
            if hasattr(self, 'db'):
                self.db.close()
            raise
        return self

    def __exit__(self, tipo, *_):
        self.db.close()
        if tipo is None:
            for nombre in ('particiones.sqlite', 'particiones.sqlite-journal',
                           'particiones.sqlite-wal', 'particiones.sqlite-shm'):
                (self.temporal / nombre).unlink(missing_ok=True)
            self.temporal.rmdir()

    def registrar(self, lado, base, orden, paquete):
        self.db.execute('INSERT INTO paquetes VALUES (?, ?, ?, ?, ?)',
                        (lado, base_texto(tuple(base)), orden, paquete.ts,
                         zlib.compress(marshal.dumps(tuple(vars(paquete).values())), 1)))

    def grupos(self, lado):
        # Extremo: orden de lectura. Sensor: primer timestamp, con desempate por
        # orden de captura, igual que un sort estable de todos los paquetes.
        criterio = 'ts, orden' if lado else 'orden'
        bases = self.db.execute(f'''
            SELECT base FROM (
                SELECT base, ts, orden, row_number() OVER (PARTITION BY base ORDER BY {criterio}) AS n
                FROM paquetes WHERE lado=?
            ) WHERE n=1 ORDER BY {criterio}
        ''', (lado,))
        for (base,) in bases:
            yield (Paquete(*marshal.loads(zlib.decompress(trama))) for (trama,) in self.db.execute(
                'SELECT trama FROM paquetes WHERE lado=? AND base=? ORDER BY orden', (lado, base)))

    def conexiones(self, lado, tipo_evento):
        return Conexiones(self.db, lado, tipo_evento)


class Pares:
    def __init__(self, db, estimado):
        self.db, self.estimado = db, estimado
        self.cantidad = self.tamanos_distintos = 0

    def extend(self, pares):
        for e, s, _ in pares:
            diferencia = s.ts - e.ts
            self.db.execute('INSERT INTO pares VALUES (?, ?, ?, ?)',
                            (e.ts, s.ts, diferencia, abs(diferencia - self.estimado)))
            self.cantidad += 1
            self.tamanos_distintos += s.p.longitud_ip != e.p.longitud_ip

    def resumen(self):
        def percentil(columna, q):
            if not self.cantidad:
                return None
            posicion = (self.cantidad - 1) * q
            i = int(posicion)
            filas = list(self.db.execute(f'SELECT {columna} FROM pares ORDER BY {columna} LIMIT 2 OFFSET ?', (i,)))
            a, b = filas[0][0], filas[-1][0]
            return a + (b - a) * (posicion - i)

        primero = ultimo = previo = None
        ordenado = True

        def cronologia():
            nonlocal primero, ultimo, previo, ordenado
            for sensor, diferencia in self.db.execute('SELECT sensor, desfase FROM pares ORDER BY extremo, rowid'):
                if primero is None:
                    primero = diferencia
                ultimo = diferencia
                ordenado &= previo is None or previo <= sensor
                previo = sensor
                yield diferencia

        medio = statistics.mean(cronologia()) if self.cantidad else None
        return {'pares': self.cantidad, 'estimado_s': self.estimado, 'medio_s': medio,
                'p50_s': percentil('desfase', .5), 'p99_s': percentil('desfase', .99),
                'max_abs_s': self.db.execute('SELECT max(abs(desfase)) FROM pares').fetchone()[0],
                'residual_p99_s': percentil('residual', .99),
                'deriva_s': ultimo - primero if self.cantidad > 1 else 0.0,
                'orden_conservado': ordenado}
