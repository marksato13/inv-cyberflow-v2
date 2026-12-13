"""Lee paquetes de releases sin extraer ni ejecutar su contenido."""
import gzip
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys
import tarfile
import tempfile

def sha(data):
    return hashlib.sha256(data).hexdigest()

def verificar(base, descargar=False):
    filas=json.loads(Path(__file__).with_name("retiros.json").read_bytes())
    repo="marksato13/inv-cyberflow-v2"
    for x in filas:
        nombre=Path(x["ruta"]).name
        tag=x["tag"]
        assert re.fullmatch(r"[A-Za-z0-9.-]+",nombre) and nombre.endswith(".tgz")
        assert tag in ("bloque1-cierre-2026-11-26","bloque1-r4-2026-11-26")
        assert x["url"]==f"https://github.com/{repo}/releases/download/{tag}/{nombre}"
        if descargar:
            subprocess.run(["gh","release","download",tag,"--repo",repo,"--pattern",nombre,
                            "--dir",str(base)],check=True)
        p,=base.rglob(nombre)
        assert p.stat().st_size==x["tamano"]==x["bytes"]
        with p.open("rb") as f:
            assert hashlib.file_digest(f,"sha256").hexdigest()==x["sha256"]
        with gzip.open(p,"rb") as f:
            assert hashlib.file_digest(f,"sha256").hexdigest()==x["bruto"]
        files=[]
        with tarfile.open(p,"r:gz") as t:
            for y in t:
                if y.isfile():
                    with t.extractfile(y) as f:
                        h=hashlib.file_digest(f,"sha256").hexdigest()
                    files.append([y.name,y.mode,y.size,y.mtime,y.uid,y.gid,h])
        assert len(files)==x["archivos"]
        assert sha(json.dumps(files,separators=(',',':')).encode())==x["metadatos_contenido_sha256"]
        print(nombre,len(files),x["sha256"])

if __name__=="__main__":
    if not __debug__:raise SystemExit("Se requieren aserciones")
    if sys.argv[1:]==["--descargar"]:
        with tempfile.TemporaryDirectory() as tmp:
            verificar(Path(tmp),True)
    elif len(sys.argv)==2 and Path(sys.argv[1]).is_dir():
        verificar(Path(sys.argv[1]))
    else:
        raise SystemExit("Indicar directorio de descargas o --descargar")
