"""Lee solo eventos stats de la ventana C49. No reinicia ni rota servicios."""
import datetime
import hashlib
import json
import os
from pathlib import Path
import sys

def ventana(p):
    if not __debug__:
        raise SystemExit("Se requieren comprobaciones activas")
    inicio,fin=1797218426.221488,1797246937.048643
    assert p.is_file() and not p.is_symlink()
    muestras=[]
    with p.open("rb") as f:
        st=os.fstat(f.fileno())
        assert st.st_ino==1966371 and st.st_dev==64512
        f.seek(2440637062)
        ancla=hashlib.sha256(f.read(4096)).hexdigest()
        assert ancla=="4c876b8b1abfe66bb826b0b8e3615209161052d99c66d1e135b9e53ae999dc78"
        # Retroceder para incluir el registro que pudiera cruzar el ancla.
        f.seek(2440637062-1048576)
        f.readline()
        primero=f.tell()
        h=hashlib.sha256()
        while f.tell()<st.st_size:
            raw=f.readline(st.st_size-f.tell())
            if not raw:raise ValueError("fuente acortada")
            h.update(raw)
            if not raw.endswith(b"\n") or b'"stats"' not in raw:continue
            x=json.loads(raw)
            if x.get("event_type")!="stats":continue
            t=datetime.datetime.fromisoformat(x["timestamp"]).timestamp()
            if inicio-30<=t<=fin+30:
                s=x["stats"]
                c=s.get("capture",{})
                muestras.append([x["timestamp"],s.get("uptime"),c.get("kernel_packets"),c.get("kernel_drops"),c.get("errors")])
        assert f.tell()==st.st_size and p.stat().st_ino==st.st_ino and p.stat().st_size>=st.st_size
    return dict(desde=inicio-30,hasta=fin+30,ancla=ancla,desde_byte=primero,hasta_byte_excluido=st.st_size,
                sha256_tramo=h.hexdigest(),stats=muestras)

if __name__=="__main__":
    os.nice(10)
    print(json.dumps(ventana(Path(sys.argv[1]))))
