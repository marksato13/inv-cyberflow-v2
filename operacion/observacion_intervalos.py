"""Protocolo observacional v2. No certifica continuidad física ni modifica C10."""
import json
import math
from pathlib import Path

MODO = "observacion_intervalos_v2"
GAP_NS = 1_200_000_000
BRACKET_NS = 50_000
PPM = 100
ALCANCE = "compatibilidad observacional; no continuidad fisica garantizada ni atribucion causal"


def entero(x):
    return isinstance(x, int) and not isinstance(x, bool)


def triple(d):
    if not isinstance(d, dict):
        raise ValueError("fila_no_objeto")
    a, w, b = (d[k] for k in ("raw_antes_ns", "wall_ns", "raw_despues_ns"))
    if not all(entero(x) for x in (a, w, b)) or a < 0 or b < a:
        raise ValueError("triple_incoherente")
    if not entero(d.get("raw_ns")) or not entero(d.get("lectura_bracket_ns")) or d["raw_ns"] != (a+b)//2 or d["lectura_bracket_ns"] != b-a:
        raise ValueError("bracket_incoherente")
    if not isinstance(d.get("equipo"), str) or not d["equipo"]:
        raise ValueError("equipo_ausente")
    return a, w, b


def comparar(a, b):
    L, U, W = b[0]-a[2], b[2]-a[0], b[1]-a[1]
    r = {"raw_intervalo_ns": [L, U], "delta_wall_ns": W,
         "residual_intervalo_ns": [W-U, W-L], "fallos": [], "insuficiencias": []}
    if L <= 0:
        r["insuficiencias"].append("raw_no_creciente")
    if U > GAP_NS:
        r["insuficiencias"].append("hueco_temporal")
    if L > 0 and W <= 0:
        r["fallos"].append("realtime_no_monotono")
    elif L > 0:
        # Comparación entera: límites inclusivos, sin redondeo para aprobar.
        if W*1_000_000 < L*(1_000_000-PPM) or W*1_000_000 > U*(1_000_000+PPM):
            r["fallos"].append("exceso_operativo_100ppm")
        elif W*1_000_000 < U*(1_000_000-PPM) or W*1_000_000 > L*(1_000_000+PPM):
            r["insuficiencias"].append("comparacion_ambigua")
    r["estado"] = ("fallo" if r["fallos"] else "insuficiente" if r["insuficiencias"]
                   else "compatible_observacional")
    return r


class Maquina:
    """Estado acotado; las filas y relaciones completas se conservan en JSONL."""
    def __init__(self):
        self.n = 0
        self.primera = self.ultima = self.anterior = None
        self.equipo = None
        self.lentas = 0
        self.fallos, self.insuficiencias = set(), set()
        self.pendiente = None

    def observar(self, dato):
        i = self.n
        self.n += 1
        anterior = self.anterior
        previo_pendiente = self.pendiente
        comparacion = None
        calidad = "insuficiente"
        dependencias = []
        try:
            actual = triple(dato)
            self.ultima = actual
            if self.primera is None and i == 0:
                self.primera = actual
                self.equipo = dato["equipo"]
            if dato["equipo"] != self.equipo:
                self.fallos.add("equipo_cambiado")
            lenta = actual[2]-actual[0] > BRACKET_NS
            calidad = "lectura_insuficiente_50us" if lenta else "lectura_valida"
            self.lentas += int(lenta)
            if anterior is not None:
                comparacion = {"indices": [i-1, i], "wall_extremos_ns": [anterior[1], actual[1]],
                               "lecturas_insuficientes": ([i-1] if anterior[2]-anterior[0] > BRACKET_NS else []) + ([i] if lenta else []),
                               **comparar(anterior, actual)}
                self.fallos.update(comparacion["fallos"])
                self.insuficiencias.update(comparacion["insuficiencias"])
            elif i:
                self.insuficiencias.add("adyacencia_ausente")
            if lenta:
                dependencias = [{"lectura": i, "anterior": [i-1, i] if i else None,
                                  "siguiente": [i, i+1]}]
                if i == 0:
                    self.insuficiencias.add("extremo_inicial_insuficiente")
            self.pendiente = i if lenta else None
            self.anterior = actual
        except (KeyError, TypeError, ValueError):
            self.insuficiencias.add("lectura_ilegible")
            self.anterior = None  # nunca enlazar sobre una ausencia
            self.pendiente = None
        return {"protocolo": MODO, "indice": i, "calidad": calidad,
                "comparacion_entrante": comparacion, "dependencias": dependencias,
                "resuelve_siguiente_de": previo_pendiente if comparacion is not None else None,
                "pendiente": self.pendiente, "fallos": sorted(self.fallos),
                "insuficiencias": sorted(self.insuficiencias), "lecturas": self.n,
                "lecturas_lentas": self.lentas, "alcance": ALCANCE}

    def resumen(self, desde=None, hasta=None, final=False):
        faltas = set(self.insuficiencias)
        valido = lambda x: isinstance(x, (int, float)) and not isinstance(x, bool) and math.isfinite(x)
        if any(x is not None and not valido(x) for x in (desde, hasta)) or (
                desde is not None and hasta is not None and valido(desde) and valido(hasta) and hasta < desde):
            faltas.add("periodo_invalido")
            desde = hasta = None
        if self.n < 2:
            faltas.add("comparaciones_ausentes")
        if self.pendiente is not None and final:
            faltas.add("adyacencia_final_pendiente")
        if desde is not None and (self.primera is None or self.primera[1]/1e9 > desde):
            faltas.add("extremo_inicial_ausente")
        if hasta is not None and (self.ultima is None or self.ultima[1]/1e9 < hasta):
            faltas.add("extremo_final_ausente")
        estado = ("fallo" if self.fallos else "insuficiente" if faltas else
                  "pendiente" if self.pendiente is not None else
                  "observacion_completa_con_incidencias" if self.lentas else "observacion_completa")
        return {"protocolo": MODO, "estado": estado,
                "ok": estado in ("observacion_completa", "observacion_completa_con_incidencias"),
                "fallos": sorted(self.fallos), "insuficiencias": sorted(faltas),
                "pendiente": self.pendiente, "equipo": self.equipo, "lecturas": self.n,
                "lecturas_lentas": self.lentas, "alcance": ALCANCE,
                "continuidad_fisica_garantizada": False, "atribucion_causal": "no_evaluada"}


class Auditor:
    def __init__(self):
        self.maquina = Maquina()
        self.cierre = None

    def consumir(self, d):
        if self.cierre is not None:
            self.maquina.insuficiencias.add("datos_despues_de_cierre")
        if isinstance(d, dict) and d.get("tipo") == "cierre_observacion":
            try:
                desde, hasta = d["desde_epoch"], d["hasta_epoch"]
                if not all(isinstance(x, (int, float)) and not isinstance(x, bool) and math.isfinite(x)
                           for x in (desde, hasta)) or hasta <= desde:
                    raise ValueError("periodo")
                esperado = self.maquina.resumen(desde, hasta, final=True)
                if d.get("protocolo") != MODO or json.dumps(d.get("resumen"), sort_keys=True) != json.dumps(esperado, sort_keys=True):
                    raise ValueError("resumen")
                self.cierre = d
            except (KeyError, TypeError, ValueError):
                self.maquina.insuficiencias.add("cierre_ilegible")
            return
        calculado = self.maquina.observar(d)
        if not isinstance(d, dict) or json.dumps(d.get("observacion"), sort_keys=True) != json.dumps(calculado, sort_keys=True):
            self.maquina.insuficiencias.add("estado_no_reproducible")

    def resumen(self, desde=None, hasta=None, final=True, exigir_cierre=False):
        if exigir_cierre and self.cierre is None:
            self.maquina.insuficiencias.add("cierre_ausente")
        return self.maquina.resumen(desde, hasta, final)


def auditar(filas, desde, hasta, exigir_cierre=False):
    a = Auditor()
    for fila in filas:
        a.consumir(fila)
    return a.resumen(desde, hasta, exigir_cierre=exigir_cierre)


class Lector:
    """Replay incremental por consumidor; detecta sustitución/truncado observados."""
    def __init__(self):
        self.auditor = Auditor()
        self.identidad = None
        self.offset = 0
        self.mtime = None
        self.ultima = None

    def actualizar(self, ruta):
        try:
            with Path(ruta).open('rb') as f:
                import os
                st = os.fstat(f.fileno())
                identidad = (st.st_dev, st.st_ino)
                if self.identidad is not None and (identidad != self.identidad or st.st_size < self.offset
                        or st.st_size == self.offset and st.st_mtime_ns != self.mtime):
                    self.auditor.maquina.insuficiencias.add("archivo_sustituido_o_truncado")
                self.identidad = identidad
                f.seek(self.offset)
                while f.tell() < st.st_size:
                    linea = f.readline(min(65537, st.st_size-f.tell()))
                    if not linea:
                        break
                    if len(linea) > 65536:
                        raise ValueError("fila_excesiva")
                    if not linea.endswith(b'\n'):
                        # Escritura en curso: no consumir hasta tener línea completa.
                        break
                    self.offset = f.tell()
                    d = json.loads(linea)
                    self.auditor.consumir(d)
                    self.ultima = d
                self.mtime = st.st_mtime_ns
        except (OSError, ValueError, TypeError):
            self.auditor.maquina.insuficiencias.add("archivo_ilegible")
        return self.auditor.resumen(final=False)


_lectores = {}


def comprobar_archivo(ruta, ahora, solo_preflight=False):
    clave = str(Path(ruta).resolve())
    lector = _lectores.setdefault(clave, Lector())
    r = lector.actualizar(ruta)
    m = lector.auditor.maquina
    ultima = m.ultima
    if ultima is None or not math.isfinite(ahora):
        return {**r, "ok": False, "motivo": "vigilancia_ausente"}
    edad_ns = round(ahora*1e9)-ultima[1]
    if edad_ns < -2_000_000_000 or edad_ns > 3_000_000_000:
        return {**r, "ok": False, "motivo": "vigilante_sin_progreso"}
    # Pendiente no es conformidad: solo se permite observar la siguiente fila.
    if r["estado"] == "pendiente":
        permitido = not solo_preflight and edad_ns <= GAP_NS
        return {**r, "ok": permitido, "motivo": "adyacencia_pendiente",
                "permiso": "solo_observar" if permitido else "detener"}
    return {**r, "motivo": "observacion" if r["ok"] else "vigilancia_no_conforme"}


class ErrorObservacion(RuntimeError):
    def __init__(self, resultados):
        self.resultados = resultados
        super().__init__("observacion_no_conforme: " + json.dumps(resultados, ensure_ascii=False))
