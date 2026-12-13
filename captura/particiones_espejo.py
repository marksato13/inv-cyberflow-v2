"""Almacén exclusivo de trabajo para cotejo por identidad y orden temporal."""
import marshal
import zlib


def clave_binaria(identidad):
    # Versión sin referencias compartidas: iguales claves tienen iguales bytes.
    return zlib.compress(marshal.dumps(identidad, 2), 1)


class CopiasDisco:
    def __init__(self, db):
        self.db = db
        self.db.executescript('''
            CREATE TABLE copias (identidad BLOB, valor BLOB);
            CREATE INDEX copias_identidad ON copias(identidad);
            CREATE TABLE eventos_espejo (ts REAL, valor BLOB);
            CREATE INDEX eventos_espejo_ts ON eventos_espejo(ts);
            CREATE TABLE marcas_espejo (identidad BLOB, ts REAL);
            CREATE INDEX marcas_espejo_identidad ON marcas_espejo(identidad, ts);
            CREATE TABLE ref_espejo (identidad BLOB, ts REAL);
            CREATE INDEX ref_espejo_identidad ON ref_espejo(identidad, ts);
        ''')

    def agregar(self, identidad, copia):
        self.db.execute('INSERT INTO copias VALUES (?, ?)', (clave_binaria(identidad), zlib.compress(marshal.dumps(copia), 1)))

    def grupos(self):
        # El dict histórico recorría identidades por orden de primera aparición.
        for (clave,) in self.db.execute('SELECT identidad FROM copias GROUP BY identidad ORDER BY min(rowid)'):
            filas = self.db.execute('SELECT valor FROM copias WHERE identidad=? ORDER BY rowid', (clave,))
            yield marshal.loads(zlib.decompress(clave)), [marshal.loads(zlib.decompress(fila)) for (fila,) in filas]

    def evento(self, clave, grupo, ambiguo):
        self.db.execute('INSERT INTO eventos_espejo VALUES (?, ?)',
                        (grupo[0][0], zlib.compress(marshal.dumps((clave, grupo, ambiguo)), 1)))

    def eventos(self):
        for (valor,) in self.db.execute('SELECT valor FROM eventos_espejo ORDER BY ts, rowid'):
            yield marshal.loads(zlib.decompress(valor))

    def marca(self, clave, ts):
        self.db.execute('INSERT INTO marcas_espejo VALUES (?, ?)', (clave_binaria(clave), ts))

    def referencia(self, clave, ts):
        self.db.execute('INSERT INTO ref_espejo VALUES (?, ?)', (clave_binaria(clave), ts))

    def referencias(self):
        for (clave,) in self.db.execute('SELECT identidad FROM ref_espejo GROUP BY identidad ORDER BY min(rowid)'):
            yield marshal.loads(zlib.decompress(clave)), [ts for (ts,) in self.db.execute(
                'SELECT ts FROM ref_espejo WHERE identidad=? ORDER BY ts, rowid', (clave,))]

    def marcas(self, clave):
        return [ts for (ts,) in self.db.execute('SELECT ts FROM marcas_espejo WHERE identidad=? ORDER BY ts',
                                               (clave_binaria(clave),))]
