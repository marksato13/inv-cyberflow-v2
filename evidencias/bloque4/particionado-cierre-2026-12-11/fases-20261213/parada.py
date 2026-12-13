"""Casos dirigidos Linux. Directorio siempre nuevo, sin red ni servicios."""
import hashlib
import json
import os
from pathlib import Path
import signal
import subprocess
import sys
import time
from types import SimpleNamespace
from unittest.mock import patch

base = Path(__file__).resolve().parents[4]
sys.path[:0] = [str(base/d) for d in ("captura","operacion")]
import archivar_v2 as ar
import contencion_v2 as cv
import v2ctl as ctl

def huella(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()

def hijo(carpeta, modo):
    signal.signal(signal.SIGTERM,signal.SIG_IGN)
    src = carpeta/"original"
    if modo=="lento":
        origen = ar.shutil.copyfileobj
        def lento(entrada,salida,n):
            salida.write(entrada.read(131072))
            salida.flush()
            (carpeta/"listo").touch()
            time.sleep(120)
            origen(entrada,salida,n)
        ar.shutil.copyfileobj=lento
        ar.comprimir_acotado(src,huella(src),2**20)
    elif modo=="normal":
        (carpeta/"manifiesto.json").write_text(json.dumps(dict(ejecucion=carpeta.name,estado="completa")))
        (carpeta/"listo").touch()
    else:
        with (carpeta/"salida.parcial").open("xb",buffering=0) as f:
            (carpeta/"listo").touch()
            for _ in range(12000):
                f.write(b"z"*4096)
                time.sleep(.01)

def prueba(carpeta,modo):
    carpeta.mkdir()
    src = carpeta/"original"
    src.write_bytes(bytes(range(256))*2048)
    sha = huella(src)
    previo = carpeta/"inventario.jsonl"
    previo.write_bytes(b'{"tramo":1}\n')
    pid = subprocess.Popen([sys.executable,"-B",__file__,str(carpeta),modo])
    try:
        for _ in range(500):
            if (carpeta/"listo").exists():
                break
            time.sleep(.01)
        assert (carpeta/"listo").is_file()
        if modo != "sin_activacion":
            (carpeta/"PERMISO_ARCHIVO").touch()
        if modo in ("lento","persistente"):
            (carpeta/"PARAR").touch()
        inicio = time.time()
        rc = cv.vigilar(carpeta,pid,inicio+.35,inicio+5,canal=.25,gracia=.25,paso=.01)
        r = json.loads((carpeta/"contencion.json").read_text())
        assert huella(src)==sha and previo.read_bytes()==b'{"tramo":1}\n'
        assert pid.poll() is not None and r["confirmado"]
        m = json.loads((carpeta/"manifiesto.json").read_text())
        assert m["ejecucion"]==carpeta.name and m["estado"]==r["estado"]
        salida = list(carpeta.glob("*.parcial"))
        if modo=="normal":
            assert rc==0 and r["rc"]==0 and m["estado"]=="completa"
            return r
        assert rc==1 and r["rc"]==-9 and m["estado"]=="incompleta" and len(salida)==1
        if modo=="sin_canal":
            assert r["motivo"]=="canal_vencido"
        if modo=="sin_activacion":
            assert r["motivo"]=="canal_no_activado"
        tam=salida[0].stat().st_size
        assert tam > 0
        antes=huella(salida[0])
        time.sleep(.08)
        assert antes==huella(salida[0])
        return dict(r,bytes_parcial=tam,sha256_parcial=antes,sha256_fuente=sha,
                    inventario_conservado=True,estable_tras_wait=True)
    finally:
        if pid.poll() is None:
            pid.kill()
            pid.wait()

def clientes(out):
    d=out/"clientes"
    d.mkdir()
    dummy=d/"clientes_lab_v2.py"
    dummy.write_text("import time,signal,pathlib\nsignal.signal(signal.SIGTERM,signal.SIG_IGN)\n"
                     "pathlib.Path(__file__).with_name('listo').touch()\ntime.sleep(60)\n")
    (d/"programa.json").write_text("{}")
    a=SimpleNamespace(ejecucion=d.name,programa=d/"programa.json",contencion_v10=True,
                      requiere_permiso=True,permiso_gracia_s=120,permiso_max_s=90)
    anteriores={s:signal.getsignal(s) for s in (signal.SIGTERM,signal.SIGINT)}
    real=ctl.detener_sin_permiso
    def perder(d,h,inicio,**kwargs):
        if (d/"listo").exists():
            return real(d,h,inicio,ahora=lambda:inicio+121,**kwargs)
        return None
    try:
        with patch.object(ctl,"RAIZ",out),patch.object(ctl,"GEN",d),patch.object(
            ctl.prg,"cargar",return_value={"perfiles":{"P1":{"origen":"tecnico"}}}),patch.object(
            ctl,"entorno",return_value={}),patch.object(ctl,"relojes",return_value={}),patch.object(
            ctl,"detener_sin_permiso",side_effect=perder):
            assert ctl.supervisar(a)==0
    finally:
        for s,h in anteriores.items():
            signal.signal(s,h)
    fin=json.loads((d/"manifiesto-fin.json").read_text())
    assert fin["codigos"]=={"P1":-9} and fin["estado"]=="incompleta"
    assert not ctl.vivo(json.loads((d/"pids.json").read_text())["P1"])
    eventos=[json.loads(l) for l in (d/"supervisor.jsonl").read_text().splitlines()]
    inicio=next(e["monotonic"] for e in eventos if e["tipo"]=="interrupcion")
    return dict(fin,segundos_hasta_fin=eventos[-1]["monotonic"]-inicio)

def limites(out):
    src=out/"tecnica.pcap"
    src.write_bytes(bytes(range(256))*200)
    h=huella(src)
    reg=ar.comprimir_acotado(src,h,65536)
    copia=out/"corta.pcap"
    copia.write_bytes(src.read_bytes())
    try:
        ar.comprimir_acotado(copia,h,80)
    except OSError as e:
        assert str(e)=="presupuesto_gzip_agotado"
    else:
        raise AssertionError("aceptó exceso")
    tmp=out/"corta.pcap.gz.parcial"
    assert huella(copia)==h and huella(src)==h and not (out/"corta.pcap.gz").exists()
    assert 0<tmp.stat().st_size<=80
    return dict(reg,sha256_fuente=h,bytes_parcial=tmp.stat().st_size,exceso_rechazado=True)

def ejecutar(out):
    out.mkdir()
    testigo=subprocess.Popen([sys.executable,"-c","import time;time.sleep(90)"])
    try:
        r={k:prueba(out/k,k) for k in ("normal","lento","persistente","sin_canal","sin_activacion")}
        r["limite"]=limites(out)
        r["clientes"]=clientes(out)
        assert testigo.poll() is None
        r["testigo_intacto"]=True
        r["python"]=sys.version.split()[0]
        print(json.dumps(r,sort_keys=True,indent=2))
    finally:
        testigo.terminate()
        testigo.wait()

if __name__=="__main__":
    if len(sys.argv)>2:
        hijo(Path(sys.argv[1]),sys.argv[2])
    else:
        ejecutar(Path(sys.argv[1]).resolve())
