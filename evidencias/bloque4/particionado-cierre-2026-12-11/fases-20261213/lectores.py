"""Linux, PCAP sintético determinista. No toca interfaces ni datos del laboratorio."""
from pathlib import Path
import gzip
import hashlib
import json
import os
import random
import resource
import sqlite3
import struct
import sys
import time

base = Path(__file__).resolve().parents[4]
sys.path[:0] = [str(base/k) for k in ("tests","captura","extraccion")]
import cobertura_v2
import contraste_dns
import copias_espejo
import lector_pcap
import extraer_v2 as ex
import verificar_v2 as ver
from test_comparar_extremo import trama, sensor_de, CLIENTE

def ejecutar(out):
    out = out.resolve()
    out.mkdir()
    os.chdir(out)
    pcap = out/"pcap"
    pcap.mkdir()
    (out/"eve").mkdir()
    aux = out/"auxiliares"
    aux.mkdir()
    n = 4096
    rng = random.Random(20261213)
    info = {"python":sys.version.split()[0],"sqlite":sqlite3.sqlite_version,"ficheros":[],
            "lectores":{}, "bloqueos":[], "max_lectura":0}
    for j in range(4):
        path = pcap/("live-197001010000%02d.pcap.gz" % (j*5))
        bruto = 0
        with gzip.GzipFile(path,"wb",mtime=0,compresslevel=1) as f:
            f.write(struct.pack("<IHHIIII",0xa1b2c3d4,2,4,0,0,65535,1))
            bruto += 24
            for i in range(n):
                seq = i+j*n
                t,data = trama(1000+seq*.02,seq=101+seq*1200,ipid=seq,carga=1200,po=40000+seq%97)
                for ts,b in sensor_de([(t,data[:-1200]+rng.randbytes(1200))]):
                    sec, us = divmod(round(ts*1e6),1000000)
                    f.write(struct.pack("<IIII",sec,us,len(b),len(b))+b)
                    bruto += len(b)+16
        info["ficheros"].append(dict(nombre=path.name,bruto=bruto,gz=path.stat().st_size,
                                      sha256=hashlib.sha256(path.read_bytes()).hexdigest()))
    fase = "lectura"
    def audit(event,args):
        if event == "open":
            ruta, _, flags = args
            if flags & (os.O_WRONLY|os.O_RDWR|os.O_CREAT|os.O_TRUNC):
                if fase == "lectura" or str(ruta).endswith((".pcap",".pcapng")):
                    info["bloqueos"].append(str(ruta))
                    raise RuntimeError("escritura_inesperada")
    sys.addaudithook(audit)
    original = gzip.GzipFile.read
    def leer(f,size=-1):
        if size < 0:
            raise RuntimeError("lectura_sin_cota")
        info["max_lectura"] = max(info["max_lectura"],size)
        return original(f,size)
    gzip.GzipFile.read = leer
    def io():
        return {k:int(v) for k,v in (l.split(":") for l in Path("/proc/self/io").read_text().splitlines())}
    for key, lector in [("cobertura",cobertura_v2.paquetes),("extraccion",ex.iter_tramas),
                        ("copias",copias_espejo.tramas),("dns",contraste_dns.pcap),
                        ("extremo",lector_pcap.tramas),("indice_verificacion",None)]:
        t = time.monotonic()
        antes = io()
        if lector:
            cantidad = sum(1 for p in sorted(pcap.glob("*.gz")) for _ in lector(p))
            assert cantidad == n*8
        else:
            indice = ver.indexar_pcap(out)
            cantidad = len(indice)
            assert cantidad == 4
        delta = {k:v-antes[k] for k,v in io().items() if k in ("wchar","write_bytes","syscw")}
        assert not any(delta.values()), delta
        info["lectores"][key] = dict(registros_o_ficheros=cantidad,segundos=time.monotonic()-t,**delta)
    fase = "extraccion"
    info["pico_auxiliares"] = {}
    def medir():
        for p in aux.iterdir():
            if p.is_file():
                k = "eve_ventana" if p.name.startswith("tmp") else p.name
                m = info["pico_auxiliares"]
                m[k] = max(m.get(k,0),p.stat().st_blocks*512)
    class Medida(sqlite3.Connection):
        def close(self):
            medir()
            info["sqlite_por_paginas"] = self.execute("pragma page_count").fetchone()[0]*self.execute("pragma page_size").fetchone()[0]
            super().close()
    conectar = sqlite3.connect
    sqlite3.connect = lambda *a,**k: conectar(*a,factory=Medida,**k)
    quitar = Path.unlink
    def antes_de_retirar(p,*a,**k):
        medir()
        return quitar(p,*a,**k)
    Path.unlink = antes_de_retirar
    t = time.monotonic()
    r = ex.procesar(out,aux,{CLIENTE},[])
    ver.referencia(out,CLIENTE,1320,{CLIENTE},[],temp_dir=aux,indice_pcap=indice)
    info.update(segundos_extraccion_y_prefijo=time.monotonic()-t,
                filas=r["filas"],rss_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)
    assert not info["bloqueos"] and info["max_lectura"] == 1258 and r["filas"]>0
    assert not list(out.rglob("*.pcap"))
    print(json.dumps(info,sort_keys=True,indent=2))

if __name__ == "__main__":
    ejecutar(Path(sys.argv[1]))
