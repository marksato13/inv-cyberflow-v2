"""Reproduce las ocho simulaciones públicas sin acceso al laboratorio."""
import argparse
import json
from pathlib import Path
import subprocess
import sys

base=Path(__file__).resolve().parent
raiz=base.parents[2]
p=argparse.ArgumentParser(description=__doc__)
p.add_argument("salida",type=Path,help="directorio nuevo; reservar al menos 1,2 GB")
a=p.parse_args()
a.salida.mkdir(parents=True,exist_ok=False)
esperado=json.loads((base/"resultados-sinteticos.json").read_text(encoding="utf-8"))["resultados"]
for duracion in (3600,176400):
    for caso in ("limpio","lentas","hueco","fallo"):
        nombre=("1h" if duracion==3600 else "49h")+"-"+caso
        destino=a.salida/nombre
        cmd=[sys.executable,str(raiz/"tests/medir_observacion_intervalos.py"),str(destino),"--duracion",str(duracion),"--caso",caso]
        with (a.salida/(nombre+".log")).open("w",encoding="utf-8") as log:
            r=subprocess.run(cmd,stdout=log,stderr=subprocess.STDOUT)
        if r.returncode:raise SystemExit("fallo conservado: "+nombre)
        observado=json.loads((destino/"resultado.json").read_text(encoding="utf-8"))["resultados"]
        for x in observado:
            ref=next(e for e in esperado if e["secuencia"]==nombre and e["host"]==x["host"])
            for campo in ("sha256","bytes","lecturas","resultado"):
                if x[campo]!=ref[campo]:raise SystemExit("diferencia: "+nombre+"/"+x["host"]+"/"+campo)
        print(nombre+": hashes y dictámenes coinciden",flush=True)
print("Simulaciones técnicas; no acreditan ejecución real ni C10.")
