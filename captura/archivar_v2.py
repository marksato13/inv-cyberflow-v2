#!/usr/bin/env python3
"""Archivado continuo de PCAP cerrados y líneas EVE, con huecos explícitos."""
from __future__ import annotations

import argparse
import datetime
import gzip
import hashlib
import json
import os
import re
import shutil
import signal
import struct
import subprocess
import time
from pathlib import Path

ANILLO = Path("/var/lib/ppi-motor-capture")
EVE = Path("/var/log/suricata/eve.json")
STATS = Path("/var/log/suricata/stats.log")
PATRON = re.compile(r"^live-(\d{14})\.pcap$")
ROTACION_S = 5
GRACIA_RETIRADO_S = 30  # tiempo sin crecer antes de cerrar un inodo EVE sustituido
REINTENTO_ROTADA_S = 120  # cuánto se reintenta leer eve.json.1[.gz] mientras logrotate comprime


def ahora_utc() -> str:
    return datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="microseconds").replace("+00:00", "Z")


def sha256(ruta: Path) -> str:
    h = hashlib.sha256()
    with open(ruta, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def comprimir_verificado(ruta: Path, sha_original: str) -> dict:
    """gzip-1 sin pérdida: escribe RUTA.gz, comprueba que al descomprimir da el mismo sha256 y
    solo entonces borra el original. Si la verificación falla, conserva el original y lo dice."""
    gz = ruta.with_name(ruta.name + ".gz")
    with open(ruta, "rb") as src, gzip.GzipFile(gz, "wb", compresslevel=1, mtime=0) as dst:
        shutil.copyfileobj(src, dst, 1 << 20)
    h = hashlib.sha256()
    with gzip.open(gz, "rb") as f:
        for trozo in iter(lambda: f.read(1 << 20), b""):
            h.update(trozo)
    if h.hexdigest() != sha_original:
        gz.unlink()
        return {"comprimido": False, "error_compresion": "sha256 tras descomprimir distinto"}
    ruta.unlink()
    return {"comprimido": True, "fichero_archivado": gz.name, "bytes_gz": gz.stat().st_size, "sha256_gz": sha256(gz)}


LIMITE_COLA = 1 << 30
LIMITE_GZIP = 22837000000
LIMITE_EVE = 2469000000


class SalidaAcotada:
    """Rechaza también la cabecera y el pie si no caben. Conserva el prefijo."""
    def __init__(self, f, disponible):
        self.f = f
        self.disponible = disponible

    def write(self, b):
        if len(b) > self.disponible:
            raise OSError("presupuesto_gzip_agotado")
        n = self.f.write(b)
        self.disponible -= n
        return n

    def flush(self):
        self.f.flush()


def comprimir_acotado(ruta, esperado, disponible):
    gz = ruta.with_name(ruta.name + ".gz")
    tmp = gz.with_name(gz.name + ".parcial")
    with tmp.open("xb") as f, ruta.open("rb") as src:
        with gzip.GzipFile(filename=ruta.name, fileobj=SalidaAcotada(f, disponible),
                           mode="wb", compresslevel=1, mtime=0) as dst:
            shutil.copyfileobj(src, dst, 1 << 20)
        f.flush()
        os.fsync(f.fileno())
    h = hashlib.sha256()
    with gzip.open(tmp, "rb") as entrada:
        for bloque in iter(lambda: entrada.read(1 << 20), b""):
            h.update(bloque)
    if h.hexdigest() != esperado or sha256(ruta) != esperado:
        raise OSError("verificacion_gzip_fallida")
    # Publicación sin sobrescribir. El original del anillo nunca se modifica.
    os.link(tmp, gz)
    tmp.unlink()
    return dict(comprimido=True, fichero_archivado=gz.name,
                bytes_gz=gz.stat().st_size, sha256_gz=sha256(gz))


def nombre_a_epoch(nombre: str) -> float | None:
    m = PATRON.match(nombre)
    if not m:
        return None
    return datetime.datetime.strptime(m.group(1), "%Y%m%d%H%M%S").replace(tzinfo=datetime.timezone.utc).timestamp()


def sh(orden: list[str]) -> str:
    try:
        r = subprocess.run(orden, capture_output=True, text=True, timeout=20)
        return r.stdout.strip() if r.returncode == 0 else "ERROR %s: %s" % (r.returncode, r.stderr.strip())
    except (OSError, subprocess.TimeoutExpired) as e:
        return "ERROR %s" % e


def relojes() -> dict:
    seguimiento = sh(["chronyc", "tracking"]) if shutil.which("chronyc") else sh(["timedatectl", "timesync-status"])
    return {"utc": ahora_utc(), "monotonic": time.monotonic(),
            "timedatectl_show": sh(["timedatectl", "show"]), "seguimiento_ntp": seguimiento}


def muestra_nic(interfaz):
    base=Path("/sys/class/net")/interfaz/"statistics"
    fila={"desde_ns":time.time_ns(),"mono_desde_ns":time.monotonic_ns()}
    for k in ("rx_packets","rx_dropped","rx_errors","rx_missed_errors","rx_nohandler"):
        try:
            fila[k]=int((base/k).read_text())
        except (ValueError,OSError):
            fila[k]=None
    fila.update(hasta_ns=time.time_ns(),mono_hasta_ns=time.monotonic_ns())
    return fila

def contadores(interfaz: str) -> dict:
    c = {"utc": ahora_utc(), "monotonic": time.monotonic()}
    base = Path("/sys/class/net/%s/statistics" % interfaz)
    for k in ("rx_packets", "rx_bytes", "rx_dropped", "rx_missed_errors", "rx_errors"):
        try:
            c["nic_" + k] = int((base / k).read_text())
        except OSError:
            c["nic_" + k] = None
    try:
        c["softnet_dropped_total"] = sum(int(l.split()[1], 16) for l in open("/proc/net/softnet_stat"))
    except OSError:
        c["softnet_dropped_total"] = None
    c["tcpdump_ultima_estadistica"] = sh(["journalctl", "-u", "ppi-motor-capture", "-n", "40", "--no-pager"])
    c["suricata_stats"] = sh(["tail", "-c", "200000", str(STATS)])
    return c


def marcas_pcap(ruta: Path) -> tuple[float | None, float | None]:
    """Lee cabecera libpcap y registros; conserva solo las marcas extrema."""
    with open(ruta, "rb") as f:
        cab = f.read(24)
        magic = cab[:4]
        formatos = {b"\xd4\xc3\xb2\xa1": ("<", 1e6), b"\xa1\xb2\xc3\xd4": (">", 1e6),
                    b"\x4d\x3c\xb2\xa1": ("<", 1e9), b"\xa1\xb2\x3c\x4d": (">", 1e9)}
        if len(cab) != 24 or magic not in formatos:
            raise ValueError("cabecera libpcap inválida: %s" % ruta)
        orden, escala = formatos[magic]
        primero = ultimo = None
        while (reg := f.read(16)):
            if len(reg) != 16:
                raise ValueError("registro libpcap truncado: %s" % ruta)
            seg, frac, incl, _orig = struct.unpack(orden + "IIII", reg)
            if len(f.read(incl)) != incl:
                raise ValueError("paquete libpcap truncado: %s" % ruta)
            marca = seg + frac / escala
            primero = marca if primero is None else primero
            ultimo = marca
        return primero, ultimo


class SeguidorEve:
    def __init__(self, ruta: Path, archivador: Archivador):
        self.ruta, self.arch = ruta, archivador
        self.fd = None
        self.ino = None
        self.off = 0
        self.ancla = b""
        self.ausente = False
        self.retirados: list[list] = []  # [descriptor, offset, último crecimiento]
        self.rotacion_pendiente: list[list] = []  # [offset antes del truncado, instante]
        self.abrir(inicial=True)

    def abrir(self, inicial: bool = False) -> None:
        self.fd = open(self.ruta, "rb")
        self.ino = os.fstat(self.fd.fileno()).st_ino
        self.off = os.fstat(self.fd.fileno()).st_size if inicial else 0
        self.fd.seek(self.off)
        if self.off:
            self.fd.seek(max(0, self.off - 64))
            self.ancla = self.fd.read(self.off - max(0, self.off - 64))
        else:
            self.ancla = b""
        self.ausente = False

    def leer(self) -> bytes:
        """El offset solo avanza hasta la última línea completa."""
        self.fd.seek(self.off)
        datos = self.fd.read()
        corte = datos.rfind(b"\n") + 1
        if not corte:
            return b""
        for linea in datos[:corte].splitlines(keepends=True):
            self.arch.linea_eve(self.ruta, linea)
        self.off += corte
        self.fd.seek(max(0, self.off - 64))
        self.ancla = self.fd.read(self.off - max(0, self.off - 64))
        return datos[:corte]

    def ancla_cambiada(self, tamano: int) -> bool:
        if not self.ancla or tamano < self.off:
            return False
        self.fd.seek(self.off - len(self.ancla))
        return self.fd.read(len(self.ancla)) != self.ancla

    def hueco(self, tipo: str, causa: str, recuperados=b"", perdidos=0) -> None:
        self.arch.hueco_eve(tipo, self.ruta, causa, recuperados, perdidos)

    def _leer_rotada(self, p: Path, previa: int):
        """Lee en flujo desde el byte `previa` (el EVE real rota a cientos de MB; no se carga
        entero). Devuelve (resto, None) o (None, motivo) si aún no se puede leer."""
        try:
            f = gzip.open(p, "rb") if p.suffix == ".gz" else open(p, "rb")
        except FileNotFoundError:
            return None, "ausente"
        try:
            with f:
                saltados = 0
                while saltados < previa:
                    trozo = f.read(min(1 << 20, previa - saltados))
                    if not trozo:
                        return None, "corta:%d" % saltados
                    saltados += len(trozo)
                partes = []
                while (trozo := f.read(1 << 20)):
                    partes.append(trozo)
                return b"".join(partes), None
        except (EOFError, OSError, gzip.BadGzipFile) as e:   # .gz a medio escribir por logrotate
            return None, "ilegible:%s" % e

    def recuperar_rotada(self, previa: int, ultimo_intento: bool) -> bool:
        """True si queda resuelta (recuperada o declarada irrecuperable); False para reintentar."""
        base = Path(self.arch.a.eve_rotada_patron.format(ruta=str(self.ruta)))
        motivos = []
        for p in (base, Path(str(base) + ".gz")):
            resto, motivo = self._leer_rotada(p, previa)
            if resto is None:
                motivos.append("%s %s" % (p.name, motivo))
                continue
            corte = resto.rfind(b"\n") + 1
            for linea in resto[:corte].splitlines(keepends=True):
                self.arch.linea_eve(self.ruta, linea)
            self.hueco("copytruncate_recuperado" if corte == len(resto) else "copytruncate_parcial",
                       str(p), recuperados=resto[:corte], perdidos=len(resto) - corte)
            return True
        if not ultimo_intento:
            return False
        corta = [m for m in motivos if "corta:" in m]
        self.hueco("copytruncate_irrecuperable", "; ".join(motivos) or "copia rotada ausente",
                   perdidos=0 if not corta else 1)
        return True

    def vaciar_retirados(self, cerrar_todo: bool = False) -> None:
        for r in list(self.retirados):
            fd, off, t_crec = r
            fd.seek(off)
            datos = fd.read()
            corte = datos.rfind(b"\n") + 1
            if corte:
                for linea in datos[:corte].splitlines(keepends=True):
                    self.arch.linea_eve(self.ruta, linea)
                r[1] = off + corte
                r[2] = time.time()
                self.hueco("retirado_vaciado", "líneas escritas en el inodo anterior tras el cambio",
                           recuperados=datos[:corte], perdidos=0)
            if cerrar_todo or time.time() - r[2] > GRACIA_RETIRADO_S:
                pendiente = os.fstat(fd.fileno()).st_size - r[1]
                if pendiente > 0:
                    self.hueco("linea_incompleta", "inodo anterior cerrado con línea sin terminar", perdidos=pendiente)
                fd.close()
                self.retirados.remove(r)

    def pasada(self) -> None:
        self.vaciar_retirados()
        try:
            st = self.ruta.stat()
        except FileNotFoundError:
            recuperado = b""
            if self.fd:
                recuperado = self.leer()
            if not self.ausente:
                self.hueco("eve_ausente", "ruta borrada o inaccesible", recuperados=recuperado, perdidos=0)
                self.ausente = True
            return
        if self.fd is None:
            self.abrir()
        elif st.st_ino != self.ino:
            estuvo_ausente = self.ausente
            recuperado = self.leer()  # el descriptor viejo permite vaciar rename+create
            # El escritor (Suricata hasta su SIGHUP) puede seguir escribiendo en el inodo viejo:
            # se retira, no se cierra, y se sigue vaciando hasta que deje de crecer.
            self.retirados.append([self.fd, self.off, time.time()])
            self.fd = None
            self.abrir()
            self.hueco("inodo_cambiado", "rename+create o sustitución; descriptor anterior leído",
                       recuperados=recuperado, perdidos=0)
            if estuvo_ausente:
                self.hueco("eve_reaparecido", "ruta sustituida tras ausencia", perdidos=0)
        elif st.st_size < self.off or self.ancla_cambiada(st.st_size):
            # copytruncate: lo que faltaba por leer está en la copia rotada. Se sigue leyendo el
            # fichero truncado desde 0 y la copia se reintenta hasta REINTENTO_ROTADA_S.
            self.rotacion_pendiente.append([self.off, time.time()])
            self.off = 0
            self.ancla = b""
        for r in list(self.rotacion_pendiente):
            if self.recuperar_rotada(r[0], ultimo_intento=time.time() - r[1] > REINTENTO_ROTADA_S):
                self.rotacion_pendiente.remove(r)
        self.leer()
        self.ausente = False


class Archivador:
    def __init__(self, a):
        self.a = a
        self.dir = Path(a.raiz) / a.ejecucion
        if self.dir.exists() and any(self.dir.iterdir()):
            raise SystemExit("ya existe %s: una ejecución no se reutiliza" % self.dir)
        (self.dir / "pcap").mkdir(parents=True, exist_ok=True)
        (self.dir / "eve").mkdir(exist_ok=True)
        self.inv = open(self.dir / "inventario.jsonl", "a", encoding="utf-8")
        self.ev = open(self.dir / "eventos.jsonl", "a", encoding="utf-8")
        self.eve_out = open(self.dir / "eve" / ("eve-%s.json" % a.ejecucion), "ab")
        self.copiados: set[str] = set()
        self.procesados: set[str] = set()
        self.vistos: set[str] = set()
        self.ultimo_epoch = None
        self.ultima_marca = None
        self.ultimo_pcap = None
        self.parar = False
        self.bytes_pcap = self.eve_bytes = 0
        self.limites = getattr(a, "limites_v10", False)
        self.bytes_gz = 0
        self.eve_huecos = self.pcap_huecos = self.eve_corruptas = 0
        self.vol_pcap = self.vol_eve = 0
        self.vol_minuto = int(time.time() // 60)
        self.seguidores = []
        self.ini = None
        self.hasta_planificado_epoch = a.hasta_epoch
        self.primer_paquete_epoch = None
        self.ultimo_paquete_epoch = None

    def actualizar_hasta(self) -> None:
        ruta = self.dir / "HASTA_EPOCH"
        try:
            nuevo = float(ruta.read_text(encoding="utf-8").strip())
        except FileNotFoundError:
            return
        except ValueError:
            self.evento("hasta_invalido")
            return
        if not (0 < nuevo <= (getattr(self.a, "hasta_max_epoch", 0) or float("inf"))):
            self.evento("hasta_invalido", valor=nuevo)
            return
        anterior = self.a.hasta_epoch
        if nuevo > anterior:
            self.a.hasta_epoch = nuevo
            self.evento("hasta_actualizado", anterior=anterior, nuevo=nuevo)

    def actualizar_tope(self) -> None:
        try:
            nuevo = float((self.dir / "HASTA_MAX_EPOCH").read_text(encoding="utf-8").strip())
        except FileNotFoundError:
            return
        except ValueError:
            self.evento("tope_invalido")
            return
        if nuevo > 0 and nuevo != getattr(self.a, "hasta_max_epoch", 0):
            anterior = getattr(self.a, "hasta_max_epoch", 0)
            self.a.hasta_max_epoch = nuevo
            self.evento("tope_actualizado", anterior=anterior, nuevo=nuevo)

    def jsonl(self, ruta: Path, obj: dict) -> None:
        with open(ruta, "a", encoding="utf-8") as f:
            f.write(json.dumps(obj, sort_keys=True, ensure_ascii=False) + "\n")

    def evento(self, tipo: str, **k) -> None:
        self.ev.write(json.dumps(dict(k, tipo=tipo, utc=ahora_utc()), sort_keys=True) + "\n")
        self.ev.flush()

    def hueco_eve(self, tipo: str, ruta: Path, causa: str, recuperados=b"", perdidos=0) -> None:
        reg = {"tipo": tipo, "ruta": str(ruta), "causa": causa, "utc": ahora_utc(),
               "bytes_recuperados": len(recuperados), "lineas_recuperadas": recuperados.count(b"\n"),
               "bytes_perdidos_estimados": perdidos,
               "lineas_perdidas_estimadas": max(1, perdidos // 200) if perdidos else (1 if "irrecuperable" in tipo else 0)}
        self.jsonl(self.dir / "eve" / "huecos.jsonl", reg)
        if "irrecuperable" in tipo or tipo in ("eve_ausente", "linea_incompleta", "copytruncate_parcial"):
            self.eve_huecos += 1

    def hueco_pcap(self, tipo: str, **k) -> None:
        self.pcap_huecos += 1
        self.jsonl(self.dir / "huecos-pcap.jsonl", dict(k, tipo=tipo, utc=ahora_utc()))

    def linea_eve(self, ruta: Path, linea: bytes) -> None:
        if self.limites and self.eve_out.tell() + len(linea) > LIMITE_EVE:
            raise OSError("presupuesto_eve_agotado")
        try:
            json.loads(linea)
        except (ValueError, UnicodeDecodeError) as e:
            self.eve_corruptas += 1
            if self.limites:
                raise ValueError("eve_corrupta_fuente_conservada") from e
            self.jsonl(self.dir / "eve" / "corruptas.jsonl",
                       {"ruta": str(ruta), "utc": ahora_utc(), "error": str(e), "linea_hex": linea.hex()})
            return
        self.eve_out.write(linea)
        self.eve_out.flush()
        self.eve_bytes += len(linea)
        self.vol_eve += len(linea)

    def senal(self, signum, _f) -> None:
        self.parar = True
        self.evento("senal", nombre=signal.Signals(signum).name)

    def pasada_pcap(self) -> None:
        nombres = sorted(n for n in os.listdir(self.a.anillo) if PATRON.match(n))
        presentes = set(nombres)
        for n in sorted(self.vistos - presentes - self.procesados):
            # Se vio (abierto o cerrado) y desapareció sin copiarse: pérdida segura.
            ep = nombre_a_epoch(n)
            if ep is not None and ep >= self.desde - ROTACION_S:
                self.hueco_pcap("borrado_antes_de_copiar", fichero=n)
            self.procesados.add(n)
        self.vistos |= presentes
        if self.limites:
            pendientes = [n for n in nombres if n not in self.procesados
                          and nombre_a_epoch(n) >= self.desde - ROTACION_S]
            if sum((Path(self.a.anillo)/n).stat().st_size for n in pendientes) > LIMITE_COLA:
                raise OSError("cola_anillo_excedida")
        for n in nombres[:-1]:  # cerrado solo si hay uno posterior
            if n in self.procesados:
                continue
            ep = nombre_a_epoch(n)
            if ep is None or ep < self.desde - ROTACION_S:
                continue
            src, dst = Path(self.a.anillo) / n, self.dir / "pcap" / n
            try:
                if self.limites:
                    with src.open("rb") as entrada, dst.open("xb") as salida:
                        restante = os.fstat(entrada.fileno()).st_size
                        if restante > LIMITE_COLA:
                            raise OSError("rotacion_excedida")
                        while restante:
                            bloque = entrada.read(min(restante, 1 << 20))
                            if not bloque:
                                raise OSError("rotacion_truncada")
                            salida.write(bloque)
                            restante -= len(bloque)
                        if entrada.read(1):
                            raise OSError("rotacion_aun_activa")
                        salida.flush()
                        os.fsync(salida.fileno())
                else:
                    shutil.copy2(src, dst)
            except FileNotFoundError:
                self.hueco_pcap("borrado_antes_de_copiar", fichero=n)
                self.procesados.add(n)
                continue
            primero, ultimo = marcas_pcap(dst)
            # Con el ruido de fondo del espejo siempre hay paquetes: falta un fichero si el
            # siguiente nombre llega a 2 rotaciones (antes se exigía más de 2 y uno solo pasaba).
            if self.ultimo_epoch is not None and ep - self.ultimo_epoch >= 2 * ROTACION_S:
                self.hueco_pcap("salto_nombres", anterior_epoch=self.ultimo_epoch, siguiente=n,
                                segundos=ep - self.ultimo_epoch)
            if self.ultima_marca is not None and primero is not None and primero - self.ultima_marca > 2 * ROTACION_S:
                self.hueco_pcap("salto_paquetes", anterior_epoch=self.ultima_marca,
                                siguiente_epoch=primero, segundos=primero - self.ultima_marca)
            if ultimo is not None:
                self.ultima_marca = ultimo
                self.ultimo_paquete_epoch = ultimo if self.ultimo_paquete_epoch is None else max(self.ultimo_paquete_epoch, ultimo)
            if primero is not None:
                self.primer_paquete_epoch = primero if self.primer_paquete_epoch is None else min(self.primer_paquete_epoch, primero)
            reg = {"fichero": n, "inicio_nombre_epoch": ep, "primer_paquete_epoch": primero,
                   "ultimo_paquete_epoch": ultimo, "bytes": dst.stat().st_size,
                   "sha256": sha256(dst), "copiado_utc": ahora_utc()}
            if self.limites:
                reg.update(comprimir_acotado(dst, reg["sha256"], LIMITE_GZIP-self.bytes_gz))
                self.bytes_gz += reg["bytes_gz"]
            elif getattr(self.a, "comprimir", False):
                reg.update(comprimir_verificado(dst, reg["sha256"]))
            self.jsonl(self.dir / "inventario.jsonl", reg)
            if self.limites:
                # Solo la copia intermedia ya verificada e inventariada.
                with (self.dir / "inventario.jsonl").open("rb") as inventario:
                    os.fsync(inventario.fileno())
                fd = os.open(dst.parent, os.O_DIRECTORY)
                try:
                    os.fsync(fd)
                finally:
                    os.close(fd)
                dst.unlink()
            self.copiados.add(n)
            self.procesados.add(n)
            self.ultimo_epoch = ep
            self.ultimo_pcap = n
            self.bytes_pcap += reg["bytes"]
            self.vol_pcap += reg["bytes"]

    def pasada_eve(self) -> None:
        for seguidor in self.seguidores:
            seguidor.pasada()

    def libre_gb(self) -> float:
        # Prueba controlada de la parada por espacio sin llenar el disco del sensor: si existe
        # <dir>/SIMULAR_LIBRE_GB se usa su valor y queda registrado como simulado.
        sim = self.dir / "SIMULAR_LIBRE_GB"
        if sim.exists():
            try:
                v = float(sim.read_text().strip())
                if not getattr(self, "_sim_avisado", False):
                    self.evento("libre_simulado", valor_gb=v)
                    self._sim_avisado = True
                return v
            except ValueError:
                pass
        st = os.statvfs(self.dir)
        return st.f_bavail * st.f_frsize / 1e9

    def estado(self, estado: str, motivo: str = "") -> None:
        reg = {"estado": estado, "motivo": motivo, "libre_gb": self.libre_gb(),
               "ultimo_pcap_copiado": self.ultimo_pcap, "eve_huecos": self.eve_huecos,
               "pcap_huecos": self.pcap_huecos, "utc": ahora_utc()}
        temporal = self.dir / "estado.json.tmp"
        temporal.write_text(json.dumps(reg, sort_keys=True), encoding="utf-8")
        temporal.replace(self.dir / "estado.json")

    def volumen(self, forzar=False) -> None:
        if getattr(self.a,"limites_v10",False):
            ahora=time.monotonic()
            if forzar or ahora>=getattr(self,"proxima_nic",0):
                self.jsonl(self.dir/"nic.jsonl",muestra_nic(self.a.interfaz))
                self.proxima_nic=ahora+5
        minuto = int(time.time() // 60)
        if forzar or minuto != self.vol_minuto:
            self.jsonl(self.dir / "volumen.jsonl", {"minuto_epoch": self.vol_minuto * 60,
                       "pcap_bytes": self.vol_pcap, "eve_bytes": self.vol_eve, "utc": ahora_utc()})
            self.vol_minuto, self.vol_pcap, self.vol_eve = minuto, 0, 0

    def fin_copiado(self) -> bool:
        hasta = self.a.hasta_epoch
        if not hasta:
            return True
        nombres = sorted((nombre_a_epoch(n), n) for n in os.listdir(self.a.anillo) if nombre_a_epoch(n) is not None)
        return any(ep <= hasta < siguiente and siguiente - ep <= 2 * ROTACION_S and n in self.copiados
                   for (ep, n), (siguiente, _) in zip(nombres, nombres[1:]))

    def cerrar(self, motivo: str, incompleta: bool) -> None:
        try:
            self.pasada_eve()
            for s in self.seguidores:
                for r in list(s.rotacion_pendiente):
                    s.recuperar_rotada(r[0], ultimo_intento=True)
                s.rotacion_pendiente.clear()
                s.vaciar_retirados(cerrar_todo=True)
                if s.fd:
                    pendiente = os.fstat(s.fd.fileno()).st_size - s.off
                    if pendiente > 0:
                        s.hueco("linea_incompleta", "cierre de sesión", perdidos=pendiente)
        except Exception as e:
            incompleta = True
            motivo = "cierre_eve: %s" % e
        # La última pasada puede añadir líneas EVE; incluirlas en la suma por minuto que C12
        # reconcilia con el manifiesto. Una escritura anterior dejaba esos bytes sin registrar.
        self.volumen(forzar=True)
        for s in self.seguidores:
            if s.fd:
                s.fd.close()
        fin = contadores(self.a.interfaz)
        (self.dir / "contadores-fin.json").write_text(json.dumps(fin, indent=1, sort_keys=True))
        (self.dir / "relojes-fin.json").write_text(json.dumps(relojes(), indent=1, sort_keys=True))
        self.eve_out.close()
        self.inv.close()
        man = {"ejecucion": self.a.ejecucion, "estado": "incompleta" if incompleta or self.eve_huecos or self.pcap_huecos or self.eve_corruptas else "completa",
               "motivo": motivo, "pcap_ficheros": len(self.copiados), "pcap_bytes": self.bytes_pcap,
               "pcap_completo": self.pcap_huecos == 0, "pcap_huecos": self.pcap_huecos,
               "eve_bytes": self.eve_bytes, "eve_sha256": sha256(self.dir / "eve" / ("eve-%s.json" % self.a.ejecucion)),
               "eve_completo": self.eve_huecos == 0 and self.eve_corruptas == 0,
               "eve_huecos": self.eve_huecos, "eve_corruptas": self.eve_corruptas,
               "inventario_sha256": sha256(self.dir / "inventario.jsonl"),
               "inicio": self.ini["utc"] if self.ini else None, "fin": fin["utc"],
               "hasta_planificado_epoch": self.hasta_planificado_epoch,
               "hasta_efectivo_epoch": self.a.hasta_epoch or None,
               "primer_paquete_epoch": self.primer_paquete_epoch,
               "ultimo_paquete_epoch": self.ultimo_paquete_epoch,
               "delta_nic_rx_dropped": (fin["nic_rx_dropped"] - self.ini["nic_rx_dropped"])
               if self.ini and None not in (fin.get("nic_rx_dropped"), self.ini.get("nic_rx_dropped")) else None,
               "delta_nic_rx_packets": (fin["nic_rx_packets"] - self.ini["nic_rx_packets"])
               if self.ini and None not in (fin.get("nic_rx_packets"), self.ini.get("nic_rx_packets")) else None,
               "ubicacion": str(self.dir)}
        (self.dir / "manifiesto.json").write_text(json.dumps(man, indent=1, sort_keys=True))
        self.evento("fin", estado=man["estado"], motivo=motivo)
        self.ev.close()
        self.estado("fallo" if man["estado"] == "incompleta" else "terminado", motivo)

    def correr(self) -> int:
        self.desde = time.time() - self.a.margen_previo
        incompleta = False
        motivo = "fin_programado"
        try:
            ini = contadores(self.a.interfaz)
            self.ini = ini
            (self.dir / "contadores-inicio.json").write_text(json.dumps(ini, indent=1, sort_keys=True))
            (self.dir / "relojes-inicio.json").write_text(json.dumps(relojes(), indent=1, sort_keys=True))
            self.seguidores = [SeguidorEve(Path(p), self) for p in self.a.eve]
            self.evento("inicio", ejecucion=self.a.ejecucion, pid=os.getpid(), desde_epoch=self.desde,
                        hasta_epoch=self.a.hasta_epoch, version_script_sha256=sha256(Path(__file__)))
            self.estado("ok")
            while True:
                self.actualizar_tope()
                self.actualizar_hasta()
                self.pasada_pcap()
                self.pasada_eve()
                self.volumen()
                if self.libre_gb() < self.a.libre_minimo_gb:
                    incompleta, motivo = True, "espacio"
                    break
                self.estado("ok")
                if self.parar or (self.dir / "PARAR").exists():
                    incompleta, motivo = True, "parada"
                    self.a.hasta_epoch = time.time()
                    limite = self.a.hasta_epoch + self.a.margen_final_s
                    while time.time() < limite and not self.fin_copiado():
                        self.pasada_pcap()
                        self.pasada_eve()
                        self.volumen()
                        if self.libre_gb() < self.a.libre_minimo_gb:
                            motivo = "espacio"
                            break
                        self.estado("ok")
                        time.sleep(min(self.a.cada, 5.0))
                    if not self.fin_copiado():
                        self.hueco_pcap("final_no_copiado", hasta_epoch=self.a.hasta_epoch)
                    break
                if self.a.hasta_epoch and time.time() >= self.a.hasta_epoch + self.a.margen_final_s:
                    if self.fin_copiado():
                        break
                    incompleta, motivo = True, "pcap_final_no_cerrado"
                    self.hueco_pcap("final_no_copiado", hasta_epoch=self.a.hasta_epoch)
                    break
                if getattr(self.a, "hasta_max_epoch", 0) and time.time() >= self.a.hasta_max_epoch:
                    incompleta, motivo = True, "tope_sin_fin_generador"
                    break
                time.sleep(min(self.a.cada, 5.0))
        except Exception as e:
            incompleta, motivo = True, "%s: %s" % (type(e).__name__, e)
            self.evento("excepcion", motivo=motivo)
            self.estado("fallo", motivo)
        self.cerrar(motivo, incompleta)
        return 1 if incompleta or self.eve_huecos or self.pcap_huecos or self.eve_corruptas else 0


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--ejecucion", required=True)
    p.add_argument("--limites-v10", action="store_true")
    p.add_argument("--raiz", default="/home/m4rk/cyberflow-v2/capturas")
    p.add_argument("--anillo", default=str(ANILLO))
    p.add_argument("--eve", action="append", default=None, help="ruta EVE (repetible)")
    p.add_argument("--eve-rotada-patron", default="{ruta}.1")
    p.add_argument("--interfaz", default="ens37")
    p.add_argument("--cada", type=float, default=5.0)
    p.add_argument("--margen-previo", type=float, default=30.0)
    p.add_argument("--hasta-epoch", type=float, default=0.0)
    p.add_argument("--hasta-max-epoch", type=float, default=0.0)
    p.add_argument("--margen-final-s", type=float, default=60.0)
    p.add_argument("--libre-minimo-gb", type=float, default=4.0)
    p.add_argument("--comprimir", action=argparse.BooleanOptionalAction, default=True,
                   help="gzip-1 sin pérdida de cada PCAP, verificado por sha256 antes de borrar la copia sin comprimir")
    a = p.parse_args()
    if a.limites_v10 and not a.comprimir:
        p.error("la provisión v10 exige compresión")
    a.eve = a.eve or [str(EVE)]
    arch = Archivador(a)
    signal.signal(signal.SIGTERM, arch.senal)
    signal.signal(signal.SIGINT, arch.senal)
    try:
        return arch.correr()
    except Exception as e:
        motivo = "%s: %s" % (type(e).__name__, e)
        try:
            arch.estado("fallo", motivo)
            (arch.dir / "manifiesto.json").write_text(json.dumps(
                {"ejecucion": a.ejecucion, "estado": "incompleta", "motivo": motivo,
                 "eve_completo": False, "pcap_completo": False,
                 "eve_huecos": arch.eve_huecos, "pcap_huecos": arch.pcap_huecos}, indent=1))
        except OSError:
            pass  # un disco lleno puede impedir incluso el registro de fallo
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
