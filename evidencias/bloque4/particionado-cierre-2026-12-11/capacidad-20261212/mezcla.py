"""Prueba Linux aislada. No abre sockets ni lee capturas de investigación."""
import argparse
import gzip
import hashlib
import json
import os
from pathlib import Path
import random
import resource
import struct
import subprocess
import sys
import time
from collections import Counter

parser = argparse.ArgumentParser()
parser.add_argument("destino", type=Path)
parser.add_argument("--codigo", type=Path, default=Path.cwd())
args = parser.parse_args()
root = args.codigo.resolve()
out = args.destino.resolve()
out.mkdir(exist_ok=False)
os.chdir(out)
sys.path.insert(0, str(root / "tests"))
from test_comparar_extremo import trama, sensor_de, ip_bytes, CLIENTE, SERVIDOR

def guardar(p, x):
    Path(p).write_text(json.dumps(x, indent=2, sort_keys=True) + "\n")

def sha(p):
    h = hashlib.sha256()
    with p.open("rb") as f:
        for b in iter(lambda: f.read(1048576), b""):
            h.update(b)
    return h.hexdigest()

def abrir(name):
    f = gzip.GzipFile(name, "wb", compresslevel=1, mtime=0)
    f.write(struct.pack("<IHHIIII", 0xa1b2c3d4, 2, 4, 0, 0, 65535, 1))
    return f

def escribir(f, row):
    ts, b = row
    sec, usec = divmod(round(ts * 1000000), 1000000)
    f.write(struct.pack("<IIII", sec, usec, len(b), len(b)) + b)

def udp(i, respuesta, fondo=False):
    src = "10.10.20.100" if fondo else "10.10.20." + str(21 + i % 6)
    dst = "10.10.30.11"
    po, pd = 31000 + i % 30000, 53
    if respuesta:
        src, dst, po, pd = dst, src, pd, po
    dns = struct.pack("!6H", i, 0x8180 if respuesta else 256, 1, int(respuesta), 0, 0)
    dns += b"\x01x\x07invalid\x00\x00\x01\x00\x01"
    if respuesta:
        dns += bytes.fromhex("c00c00010001000000010004c0000201")
    data = struct.pack("!HHHH", po, pd, len(dns) + 8, 0) + dns
    ip = struct.pack("!BBHHHBBH4s4s", 69, 0, len(data)+20, i, 0, 64, 17, 0,
                     ip_bytes(src), ip_bytes(dst))
    return b"\x00"*12 + b"\x08\x00" + ip + data

Path("sensor").mkdir()
rng = random.Random(281)
n = Counter()
e = abrir("extremo.pcap.gz")
s = abrir("sensor/live-19700101000000.pcap.gz")
def emit(row, clase, corte=False):
    global s
    n[clase] += 1
    if clase == "tcp" or clase == "retransmitido":
        escribir(e, row)
        n["extremo"] += 1
    for j, copia in enumerate(sensor_de([row])):
        if j == 1 and corte:
            s.close()
            n["cortes"] += 1
            s = abrir("sensor/live-197001010000%02d.pcap.gz" % n["cortes"])
        escribir(s, copia)
        n["sensor"] += 1

def tcp(ts, server=False, seq=101, ack=901, flags=16, carga=b"", ident=1, corte=False, ret=False):
    a, b, po, pd = CLIENTE, SERVIDOR, 50000, 443
    if server:
        a, b, po, pd = b, a, pd, po
    t, packet = trama(ts, a, b, po, pd, seq, ack, flags, len(carga), ident % 65536)
    if carga:
        packet = packet[:-len(carga)] + carga
    emit((t, packet), "retransmitido" if ret else "tcp", corte)

# Dos testigos de guarda. El flujo central queda entero entre ambos.
emit(trama(990, po=50002, flags=2), "tcp")
tcp(1000, seq=100, ack=0, flags=2)
tcp(1000.001, True, 900, 101, 18)
tcp(1000.002)
for i in range(60000):
    t = 1001 + i * .003
    payload = b"\x17\x03\x03\x04\xab" + rng.randbytes(1195)
    seq = 901 + i * 1200
    tcp(t, True, seq, 101, carga=payload, ident=i, corte=i in (19999,39999))
    tcp(t + .0003, ack=seq+1200, ident=i)
    if i % 100 == 0:
        tcp(t+.0006, True, seq, 101, carga=payload, ident=i+30000, ret=True)
    if i < 24685:
        emit((t+.001, udp(i, False)), "consultas")
        emit((t+.0015, udp(i, True)), "respuestas")
    if i % 6 == 0:
        emit((t+.002, udp(i, False, True)), "fondo")
tcp(1182, ack=72000901, flags=17)
emit(trama(1190, po=50003, flags=2), "tcp")
s.close()
e.close()
ficheros = [Path("extremo.pcap.gz"), *sorted(Path("sensor").glob("*.gz"))]
guardar("entradas.json", dict(conteos=n, archivos={str(f):[f.stat().st_size,sha(f)] for f in ficheros},
    python=sys.version.split()[0], semilla=281, carga_unica=72000000, carga_retransmitida=720000,
    guardas_s=2, alcance="PCAP técnicos sin sumas de verificación. Registros opacos en TCP/443, sin sesión TLS real."))
assert n["extremo"] == 120606 and n["sensor"] == 359952
rows = []
def limites():
    resource.setrlimit(resource.RLIMIT_AS, (4000000 * 1024,)*2)
    resource.setrlimit(resource.RLIMIT_FSIZE, (4125827072,)*2)

def medir(pid, tmp):
    proc = Path("/proc")/str(pid)
    archivos = {}
    mem = {}
    try:
        mem = {l.split(":")[0]:int(l.split()[1]) for l in (proc/"status").read_text().splitlines()
               if l.startswith(("VmRSS:", "VmHWM:", "VmSize:", "VmPeak:"))}
        for f in [*tmp.rglob("*"), *(proc/"fd").iterdir()]:
            try:
                if f.parent == proc/"fd" and not os.readlink(f).startswith(str(tmp)+"/"):
                    continue
                if f.is_file():
                    st = f.stat()
                    archivos[(st.st_dev, st.st_ino)] = (st.st_size, st.st_blocks*512)
            except OSError:
                pass
    except OSError:
        pass
    return dict(logico=sum(x[0] for x in archivos.values()), fisico=sum(x[1] for x in archivos.values()), **mem)

for mod, argv in [("copias_espejo", ["sensor"]),
                  ("comparar_extremo", ["--sensor","sensor","--extremo","extremo.pcap.gz"])]:
    for modo in ["memoria","disco"]:
        name = mod+"-"+modo
        tmp = Path(name).absolute()
        tmp.mkdir()
        dest = Path(name+".json")
        cmd = [sys.executable,"-B",str(root/"captura"/(mod+".py")),*argv,"--salida",str(dest)]
        if modo == "disco":
            cmd.extend(["--temporales", str(tmp)])
        samples = []
        start = time.monotonic()
        with open(name+".log","w") as f:
            p = subprocess.Popen(cmd, env=dict(os.environ, TMPDIR=str(tmp), SQLITE_TMPDIR=str(tmp),
                CF_SQLITE_MAX_BYTES="4125827072"), preexec_fn=limites, stdout=f,stderr=f)
            while p.poll() is None:
                sec = time.monotonic()-start
                samples.append(dict(s=round(sec,4), **medir(p.pid,tmp)))
                if sec > 1800:
                    p.kill()
                    break
                time.sleep(.1)
            rc = p.wait()
        guardar(name+"-muestras.json", samples)
        rows.append(dict(modulo=mod,modo=modo,rc=rc,s=round(time.monotonic()-start,3),
            sha256=sha(dest) if dest.exists() else None,
            maximos={k:max(x.get(k,0) for x in samples) for k in
                     ("logico","fisico","VmRSS","VmHWM","VmSize","VmPeak")}))
        guardar("recursos.json",rows)
        if rc:
            sys.exit(rc)
    if rows[-2]["sha256"] != rows[-1]["sha256"] or rows[-1]["sha256"] is None:
        sys.exit("Diferencia entre representaciones")
print(json.dumps(rows))
