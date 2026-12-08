"""Simulador offline de un registro de pfSense con newsyslog (pruebas de auditoria_eventos_pf).

Reproduce lo observado en el laboratorio (HORA-INT-20261207): syslog rfc3164 en hora local UTC-5,
~21 650 lineas/h de "sendto: Host is down" mas ~5 100 lineas/h de sshd, rotacion por tamano (500 KB)
comprobada por newsyslog al inicio de cada minuto, 7 ficheros conservados (.0-.6) con o sin compresion.
Permite inyectar eventos CARP/ntpd y fallos (truncar, sustituir, borrar, rotar entre listado y lectura).
"""
import bz2
import datetime as dt
import gzip
import random

DESFASE = -5 * 3600
SPAM = 'pfsense-a syslogd: sendto: Host is down'
SSHD = 'pfsense-a sshd-session[{pid}]: Accepted publickey for admin from 10.10.10.30 port {port} ssh2: ED25519 SHA256:xxxxxxxx'
COMPRESOR = {'': None, '.gz': lambda b: gzip.compress(b, mtime=0), '.bz2': bz2.compress}


def marca(epoch):
    t = dt.datetime.fromtimestamp(epoch, dt.timezone(dt.timedelta(seconds=DESFASE)))
    return f'{t:%b} {t.day:2d} {t:%H:%M:%S}'


class Fs:
    """Ficheros de /var/log de un equipo: nombre -> [inode, bytearray]."""

    def __init__(self, base='/var/log/system.log', limite=500 * 1024, conservar=7, compresion='', semilla=1):
        self.base, self.limite, self.conservar, self.suf = base, limite, conservar, compresion
        self.f, self.inode = {}, 100
        self.rnd = random.Random(semilla)
        self.crear()
        self.rotaciones = 0

    def crear(self):
        self.inode += 1
        self.f[self.base] = [self.inode, bytearray()]

    def escribir(self, epoch, texto):
        self.f[self.base][1] += f'{marca(epoch)} {texto}\n'.encode()

    def rotar(self, epoch):
        """newsyslog: base.(n-1) se borra, base.i -> base.(i+1), base -> base.0 (comprimido si procede)."""
        n = self.conservar
        self.f.pop(f'{self.base}.{n - 1}{self.suf}', None)
        for i in range(n - 2, -1, -1):
            v = self.f.pop(f'{self.base}.{i}{self.suf}', None)
            if v is not None:
                self.f[f'{self.base}.{i + 1}{self.suf}'] = v
        vivo = self.f.pop(self.base)
        vivo[1] += f'{marca(epoch)} pfsense-a newsyslog[1]: logfile turned over due to size>500K\n'.encode()
        if self.suf:
            self.inode += 1
            vivo = [self.inode, bytearray(COMPRESOR[self.suf](bytes(vivo[1])))]
        self.f[f'{self.base}.0{self.suf}'] = vivo
        self.crear()
        self.escribir(epoch, 'pfsense-a newsyslog[1]: logfile turned over due to size>500K')
        self.rotaciones += 1

    def newsyslog(self, epoch):
        if len(self.f[self.base][1]) > self.limite:
            self.rotar(epoch)

    # ---- interfaz del auditor ----
    def listado(self):
        return {n: dict(inode=v[0], size=len(v[1]), mtime=0) for n, v in self.f.items()}

    def leer(self, nombre, inode, desde, hasta):
        v = self.f.get(nombre)
        if v is None or v[0] != inode:
            return None
        return bytes(v[1][desde:hasta])


def trafico(fs, desde, hasta, spam_h=21650, sshd_h=5100, eventos=(), rnd=None, al_minuto=None):
    """Genera lineas entre desde y hasta (epoch) y ejecuta newsyslog al empezar cada minuto.

    eventos: [(epoch, texto)]. al_minuto(epoch) se llama tras newsyslog (p. ej. para consultar).
    """
    rnd = rnd or random.Random(7)
    tasa = (spam_h + sshd_h) / 3600.0
    t = desde
    ev = sorted(eventos)
    k = 0
    minuto = int(desde // 60) * 60 + 60
    while t < hasta:
        t += rnd.expovariate(tasa)
        while minuto <= min(t, hasta):
            while k < len(ev) and ev[k][0] <= minuto:
                fs.escribir(ev[k][0], ev[k][1]); k += 1
            fs.newsyslog(minuto)
            if al_minuto:
                al_minuto(minuto)
            minuto += 60
        if t >= hasta:
            break
        while k < len(ev) and ev[k][0] <= t:
            fs.escribir(ev[k][0], ev[k][1]); k += 1
        if rnd.random() < spam_h / (spam_h + sshd_h):
            fs.escribir(t, SPAM)
        else:
            fs.escribir(t, SSHD.format(pid=rnd.randint(1000, 99999), port=rnd.randint(1024, 65535)))
    while k < len(ev) and ev[k][0] <= hasta:
        fs.escribir(ev[k][0], ev[k][1]); k += 1
