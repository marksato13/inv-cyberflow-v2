"""Revisión técnica de C13. Sin V1, lanzador, permisos de captura ni actuadores."""
import json
import os
from pathlib import Path
import subprocess
import sys
import time

OP = Path(__file__).resolve().parent
sys.path.insert(0, str(OP))
import fuente_sombra_c13 as fuente
import revision_c13 as banco
import revisar_criterios
import vigia_v2


def escribir(p, dato):
    with p.open("x", encoding="utf8") as f:
        json.dump(dato, f, allow_nan=False, sort_keys=True)
        f.write("\n")
        f.flush()
        os.fsync(f.fileno())


def leer_filas(d):
    ruta = d/"supervision.jsonl"
    if not ruta.exists():
        return []
    return [json.loads(l, object_pairs_hook=fuente.unico) for l in ruta.read_bytes().splitlines()]


def extremo(p, serie, fase):
    script = "preflight_lab.sh" if fase == "preflight" else "contadores_lab.sh"
    x = subprocess.run(["bash", str(OP/script), "--revision-c13"], timeout=5, capture_output=True,
                       text=True, input=json.dumps(dict(plan=p, serie=serie)))
    if x.stderr or x.returncode not in (0, 1, 2):
        raise RuntimeError("extremo")
    return dict(rc=x.returncode, decision=json.loads(x.stdout, object_pairs_hook=fuente.unico))


def ejecutar(d, p, obtener=fuente.adquirir, reloj=time.time, dormir=time.sleep):
    d.mkdir(mode=0o700)
    inicio = reloj()
    escribir(d/"plan.json", dict(plan=p, fijado=inicio, sha256=banco.huella(p)))
    serie, controles = [], []
    v = vigia_v2.VigiaRevisionC13(d, reloj=lambda: serie[-1]["datos"]["inicio"])
    cursor = None
    incidencia = None
    try:
        if inicio >= p["citas"][0] or p != banco.plan(p["inicio"]):
            raise ValueError("plan")
        for i, cita in enumerate(p["citas"]):
            dormir(max(0, cita-reloj()))
            if not cita <= reloj() <= cita+2:
                raise TimeoutError("cita")
            datos = obtener(cursor)
            serie.append(banco.recibo(p, i, datos))
            escribir(d/("recibo-%d.json" % i), serie[-1])
            fase = banco.FASES[i]
            if fase == "vigia":
                seguir = v.supervision({}, revision_c13=(p, serie))
                decision = leer_filas(d)[-1]["revision_c13"]["decision"]
                reg = dict(seguir=seguir, detenido=v.detenido, decision=decision)
                conforme = seguir and not v.detenido
            else:
                reg = extremo(p, serie, fase)
                conforme = reg["rc"] == 0
            reg.update(indice=i, fin=reloj())
            controles.append(reg)
            escribir(d/("control-%d.json" % i), reg)
            if not conforme or reg["decision"]["estado"] != "compatible":
                incidencia = "veto_%d" % i
                break
            if reg["fin"] > cita+20:
                incidencia = "plazo_%d" % i
                break
            cursor = datos["srvdmz"]["traza"]["valor"]
    except Exception as exc:
        incidencia = type(exc).__name__
    filas = leer_filas(d)
    cierre = revisar_criterios.c13_revision(p, serie, filas)
    resultado = dict(plan=p, fijado=inicio, sha256=banco.huella(p), serie=serie, controles=controles,
                     supervision=filas, incidencia=incidencia, cierre=cierre, fin=reloj(),
                     compatible=incidencia is None and cierre["fuente"]["estado"] == "compatible")
    escribir(d/"resultado.json", resultado)
    return resultado


if __name__ == "__main__":
    if sys.argv[1:] != ["--solo-lecturas-administrativas"]:
        raise SystemExit(2)
    ruta = OP.parent
    if (ruta.parent != Path("/srv/cf-datos/revisiones") or not ruta.parent.parent.is_mount()
            or (Path.home()/"cyberflow-v2/CAPTURA_EN_CURSO").exists()):
        raise SystemExit("área o estado de laboratorio incompatible")
    os.umask(0o077)
    plan = banco.plan(int(time.time())+40)
    res = ejecutar(ruta/"campo", plan)
    print(json.dumps(dict(id=plan["id"], incidencia=res["incidencia"], compatible=res["compatible"])))
    raise SystemExit(0 if res["compatible"] else 2)
