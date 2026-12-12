"""Bloque analitico REAL de cerrar_v2, fixture nueva, ssh simulado local."""
import importlib.util
import json
import os
from pathlib import Path
import shlex
import shutil
import subprocess
import sys
import tempfile
import time
ROOT = Path(__file__).resolve().parents[4]
def ejecutar(codigo=ROOT):
    spec = importlib.util.spec_from_file_location("arnes", codigo/"evidencias/bloque4/particionado-cierre-2026-12-11/cierre_tecnico.py")
    arnes=importlib.util.module_from_spec(spec); spec.loader.exec_module(arnes)
    with tempfile.TemporaryDirectory(prefix="cf-integracion-") as td:
        d=Path(td); raw=d/"fixture"; raw.mkdir(); arnes.preparar(raw,32)
        sensor=d/"sensor"; sensor.mkdir()
        (sensor/"codigo").symlink_to(codigo)
        (sensor/"capturas").mkdir(); shutil.move(str(raw/"capturas"),sensor/"capturas"/"TECNICA")
        p=sensor/"pruebas"/"TECNICA"; (p/"registros").mkdir(parents=True); (p/"generador").mkdir()
        shutil.move(str(raw/"generador"),p/"generador"/"TECNICA")
        for orig,dest in [("dns.jsonl","dns-TECNICA.jsonl"),("dc.pcap","dns-TECNICA.pcap"),("extremo.pcap","extremo-TECNICA.pcap")]:
            shutil.copyfile(raw/orig,p/"registros"/dest)
        for n in ["servidor-http-80.jsonl","servidor-https-443.jsonl"]: (p/"registros"/n).write_text("")
        bin=d/"bin"; bin.mkdir()
        ssh=bin/"ssh"; ssh.write_text("#!/bin/sh\nexec bash -s\n"); ssh.chmod(0o700)
        texto=(codigo/"operacion/cerrar_v2.sh").read_text()
        inicio=texto.index('ssh -o BatchMode=yes sensor1 "CF_FALLO_PASO=')
        fin=texto.index("\nEOF",inicio)+4
        bloque=texto[inicio:fin]
        # Se conserva el bloque completo original y la expansion real del heredoc.
        cab="S1="+shlex.quote(str(sensor))+"\nP="+shlex.quote(str(p))+"\nID=TECNICA\nE="+shlex.quote(str(d))+"\n"
        t=time.monotonic()
        r=subprocess.run(["bash","-c",cab+bloque],env=dict(os.environ,PATH=str(bin)+":"+os.environ["PATH"],CF_FALLO_PASO=""),capture_output=True,text=True,timeout=240)
        pasos=[json.loads(l) for l in (p/"registros/pasos-analisis.jsonl").read_text().splitlines()] if (p/"registros/pasos-analisis.jsonl").exists() else []
        cuotas=[json.loads(l) for l in (p/"registros/temporales-cierre.jsonl").read_text().splitlines()] if (p/"registros/temporales-cierre.jsonl").exists() else []
        return dict(rc_bloque=r.returncode,pasos=pasos,cuotas=cuotas,duracion_s=time.monotonic()-t,
                    salida_analisis=(d/"analisis-salida.txt").read_text(),stderr=r.stderr,
                    ordenes_laboratorio=False,conexiones_tecnicas=32)
if __name__=="__main__":
    r=ejecutar(); out=Path(sys.argv[1]);out.write_text(json.dumps(r,indent=2))
    print(json.dumps({k:v for k,v in r.items() if k not in ["salida_analisis","stderr"]},indent=2))
    raise SystemExit(0 if r["rc_bloque"]==0 and len(r["pasos"])==10 and all(p["rc"]==0 for p in r["pasos"]) and len(r["cuotas"])==2 else 1)
