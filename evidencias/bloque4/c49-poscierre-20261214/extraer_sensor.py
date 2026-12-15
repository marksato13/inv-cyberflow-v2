"""Solo lectura, offline en Sensor1. Proyección agregada sin payload ni identificadores."""
import collections
import datetime
import gzip
import hashlib
import json
import os
from pathlib import Path
import re
import struct
import sys

ID = "V2-C49-20261214T031952Z"
HUELLAS = {
    "contadores-fin.json": "e64f6e4a4e39037958190e63f7ff0730079505f212b6937f4ac3067428331eda",
    "contadores-inicio.json": "8ede0795865675bea235e1b2eb40913e7c8abd15f394a3f34c20b30ab89fe1c4",
    "eve/eve-"+ID+".json": "5681c7dd542cda4d2a2c3fb03aa7fa8fe5c606ae31b760c934da6f900a5b3945",
    "inventario.jsonl": "1234341d1685c141a384e77fad76e3fa4b231448d42390a51e3416441dd60dab"
}

def verificar(p, h):
    assert p.is_file() and not p.is_symlink()
    with p.open("rb") as f:
        assert hashlib.file_digest(f, "sha256").hexdigest() == h, p.name

def epoch(t):
    return datetime.datetime.fromisoformat(t.replace("Z","+00:00")).timestamp()

def cabecera(d):
    if len(d)<14:
        raise ValueError("Ethernet incompleta")
    tipo = int.from_bytes(d[12:14],"big")
    p = 14
    while tipo in (0x8100,0x88a8):
        if len(d)<p+4:
            raise ValueError("VLAN incompleta")
        tipo = int.from_bytes(d[p+2:p+4],"big")
        p += 4
    if tipo<0x600 and p>14 and d[p:p+1]==b"\xaa":
        if d[p:p+6]==b"\xaa\xaa\x03\x00\x00\x0c":
            if d[p+6:p+8]==b"\x01\x0b" and d[:6]==bytes.fromhex("01000ccccccd"):
                return "pvst"
            if d[p+6:p+8]==b"\x20\x00" and d[:6]==bytes.fromhex("01000ccccccc"):
                return "cdp"
        return "otro_snap"
    return "otras"

def contar(p, a, b):
    filas=[collections.Counter() for _ in range(3)]
    with gzip.open(p,"rb") as f:
        cab = f.read(24)
        endian,div={b"\xd4\xc3\xb2\xa1":("<",10**6),b"\xa1\xb2\xc3\xd4":(">",10**6),
                    b"\x4d\x3c\xb2\xa1":("<",10**9),b"\xa1\xb2\x3c\x4d":(">",10**9)}[cab[:4]]
        _,_,_,_,snaplen,link=struct.unpack(endian+"HHIIII",cab[4:])
        assert link==1
        registro=struct.Struct(endian+"IIII").unpack
        primero=ultimo=None
        while True:
            raw=f.read(16)
            if not raw:break
            seg,frac,n,original=registro(raw)
            assert frac<div and n<=snaplen and n==original
            trama=f.read(n)
            assert len(trama)==n
            t=seg+frac/div
            if primero is None: primero=ultimo=t
            primero=min(t,primero)
            ultimo=max(t,ultimo)
            filas[0 if t<a else 1 if t<b else 2][cabecera(trama)]+=1
    return [primero,ultimo,*filas]

def proyectar(base):
    assert __debug__ and base.name==ID and base.resolve()==base
    for n,h in HUELLAS.items():verificar(base/n,h)
    limites=[]
    for k in ("inicio","fin"):
        obj=json.loads((base/("contadores-"+k+".json")).read_bytes())
        cont={x:obj[x] for x in ("utc","monotonic","nic_rx_packets","nic_rx_bytes","nic_rx_dropped",
                               "nic_rx_errors","nic_rx_missed_errors","softnet_dropped_total")}
        cont["journal_tcpdump"]=re.findall(r"(\d+) packets (captured|received by filter|dropped by kernel)",obj["tcpdump_ultima_estadistica"])
        limites.append(cont)
    a,b=[epoch(x["utc"]) for x in limites]
    stats=[]
    with (base/"eve"/("eve-"+ID+".json")).open("rb") as f:
        for raw in f:
            x=json.loads(raw)
            if x["event_type"]!="stats": continue
            s=x["stats"]
            cap=s.get("capture",{})
            stats.append([x["timestamp"],s.get("uptime"),cap.get("kernel_packets"),cap.get("kernel_drops"),cap.get("errors")])
    archivos={}
    for l in (base/"inventario.jsonl").read_bytes().splitlines():
        x=json.loads(l)
        n=x.get("fichero_archivado",x["fichero"])
        assert re.fullmatch(r"live-\d+\.pcap\.gz",n) and n not in archivos
        ruta=base/"pcap"/n
        verificar(ruta,x["sha256_gz"])
        archivos[n]=contar(ruta,a,b)
    assert len(archivos)==5674 and set(archivos)=={p.name for p in (base/"pcap").iterdir()}
    return dict(id=ID,huellas=HUELLAS,contadores=limites,archivos=archivos,stats=stats)

if __name__=="__main__":
    if not __debug__:
        raise SystemExit("Se requieren comprobaciones activas")
    os.nice(10)
    print(json.dumps(proyectar(Path(sys.argv[1]))))
