"""Lecturas administrativas para revisión. Solo se serializan proyecciones en origen."""
import inspect
import json
import shlex
import time

import aislamiento_c13 as estricto


def unico(pares):
    pares = list(pares)
    d = dict(pares)
    if len(d) != len(pares):
        raise ValueError("clave duplicada")
    return d


def inventario(raw, tipo):
    import hashlib
    import json
    doc = json.loads(raw, object_pairs_hook=unico)
    if set(doc) != {"nftables"} or not isinstance(doc["nftables"], list):
        raise ValueError
    meta, *objetos = doc["nftables"]
    if set(meta) != {"metainfo"}:
        raise ValueError
    m = meta["metainfo"]
    if (type(m["json_schema_version"]) is not int or m["json_schema_version"] != 1
            or not all(isinstance(m[k], str) and m[k].strip() for k in ("version", "release_name"))):
        raise ValueError
    tablas = []
    for obj in objetos:
        if not isinstance(obj, dict) or len(obj) != 1:
            raise ValueError
        clave, val = next(iter(obj.items()))
        if not isinstance(val, dict):
            raise ValueError
        if clave == "table":
            tablas.append((val["family"], val["name"]))
        elif (tipo != "ruleset" or clave not in ("chain", "rule", "set", "map", "counter")
              or (val["family"], val["table"]) != ("inet", "cyberflow_dmz")):
            raise ValueError
    if not objetos:
        fuente = "ausencia"
    elif tablas == [("inet", "cyberflow_dmz")]:
        fuente = "directa"
    else:
        raise ValueError
    return dict(fuente=fuente, objetos=len(objetos),
                meta=hashlib.sha256(json.dumps(m, sort_keys=True).encode()).hexdigest())


def resumir(lineas, previo, arranque, ahora):
    """Lectura secuencial en srv-dmz. Ni líneas ni identificadores de procesos en la salida."""
    import hashlib
    import json
    import math
    def fecha(x):
        if type(x) not in (int, float) or not math.isfinite(x) or not 0 < x <= hasta:
            raise ValueError
        return x
    h = hashlib.sha256()
    corte = previo["bytes"] if previo else 0
    n = total = antiguas = actividad = invalidas = nuevas = 0
    prefijo = h.hexdigest() if not corte else None
    anterior = None
    salto = 0
    for raw in lineas:
        # El escritor puede añadir la línea durante el recorrido. Acotar después
        # de recibir sus bytes completos. Nunca anticipar el extremo ni omitirla.
        hasta = ahora() if callable(ahora) else ahora
        if total + len(raw) > 64 * 1024**2:
            raise ValueError("limite")
        es_nueva = total >= corte and previo is not None
        h.update(raw)
        total += len(raw)
        n += 1
        if total == corte:
            prefijo = h.hexdigest()
        try:
            if not raw.endswith(b"\n"):
                raise ValueError
            e = json.loads(raw, object_pairs_hook=unico)
            t = fecha(e["t"])
            if not isinstance(e["evento"], str) or not e["evento"].strip():
                raise ValueError
            if e["evento"] == "aplicacion":
                marca = fecha(e["aplicado_en"])
                if es_nueva or max(t, marca) >= arranque:
                    actividad += 1
                else:
                    antiguas += 1
            elif "aplicado_en" in e:
                raise ValueError
            if es_nueva:
                nuevas += 1
                if anterior is not None:
                    salto = max(salto, t - anterior)
            if anterior is not None and t < anterior:
                raise ValueError
            anterior = t
        except (KeyError, TypeError, ValueError, OverflowError):
            invalidas += 1
    return dict(bytes=total, lineas=n, historicas=antiguas, aplicaciones=actividad,
                invalidas=invalidas, nuevas=nuevas, salto=salto, ultima=anterior,
                prefijo=prefijo, sha256=h.hexdigest())


def observar(previo, ejecutar):
    import hashlib
    import os
    import re
    import subprocess
    import time
    from pathlib import Path

    def huella(x):
        return hashlib.sha256(x.encode()).hexdigest()

    def orden(*args):
        p = ejecutar(args, capture_output=True, timeout=4)
        if p.returncode or p.stderr:
            raise subprocess.CalledProcessError(p.returncode, args)
        return p.stdout.decode().strip()

    def medir(f):
        r = dict(inicio=time.time(), rc=None, valor=None)
        try:
            r["valor"] = f()
            r["rc"] = 0
        except Exception as exc:
            r.update(rc=getattr(exc, "returncode", None), error=type(exc).__name__)
        r["fin"] = time.time()
        return r

    def unidad(u, campos):
        return unico(linea.split("=", 1) for linea in orden(
            "systemctl", "show", u, "--property=" + campos).splitlines())

    def estado():
        u = unidad("ppi-enforce-agent-v2-dmz.service",
                   "LoadState,ActiveState,ExecStart,MainPID,InvocationID,ExecMainStartTimestamp")
        timer = unidad("ppi-enforce-agent.timer", "LoadState,ActiveState,UnitFileState")
        viejo = unidad("ppi-enforce-agent.service", "LoadState,ActiveState")
        pid = u["MainPID"]
        if (not re.fullmatch("[0-9a-f]{32}", u["InvocationID"]) or int(pid) < 2
                or not u["ExecStart"].startswith("{ path=/") or "argv[]=" not in u["ExecStart"]
                or "agente_enforce_v2.py" not in u["ExecStart"] or "}" not in u["ExecStart"]):
            raise ValueError
        argv = Path("/proc", pid, "cmdline").read_bytes().decode().rstrip("\0").split("\0")
        script = argv[0]
        if Path(script).name.startswith("python"):
            script = next(x for x in argv[1:] if not x.startswith("-"))
        if Path(script).name != "agente_enforce_v2.py":
            raise ValueError
        ns = os.readlink("/proc/self/ns/net")
        iguales = [orden("sudo", "-n", "readlink", "/proc/" + p + "/ns/net") == ns for p in ("1", pid)]
        return dict(instancia=huella(u["InvocationID"] + ":" + pid), espacio=huella(ns),
                    arranque=int(orden("date", "-d", u["ExecMainStartTimestamp"], "+%s")),
                    mismo_espacio=all(iguales),
                    activo=u["LoadState"] == "loaded" and u["ActiveState"] == "active",
                    aplica_unidad=bool(re.search(r"(?:^|[\s;])--aplicar(?:$|[=\s;])", u["ExecStart"])),
                    aplica_proceso=any(a.split("=")[0] == "--aplicar" for a in argv),
                    anterior_inactivo=viejo == dict(LoadState="loaded", ActiveState="inactive"),
                    timer_inactivo=timer == dict(LoadState="loaded", ActiveState="inactive", UnitFileState="disabled"))

    def traza():
        p = "/var/lib/cyberflow/agente/traza.jsonl"
        def stat():
            identidad, n = orden("sudo", "-n", "stat", "-c", "%d:%i:%s", p).rsplit(":", 1)
            if not 0 < int(n) <= 64 * 1024**2:
                raise ValueError
            return huella(identidad), int(n)
        ident, n = stat()
        # El pipe termina aquí, dentro de srv-dmz. La única salida SSH es el resumen.
        with subprocess.Popen(["sudo", "-n", "cat", p], stdout=subprocess.PIPE,
                              stderr=subprocess.PIPE, stdin=subprocess.DEVNULL) as proc:
            try:
                r = resumir(proc.stdout, previo, d["antes"]["valor"]["arranque"], time.time)
                rc = proc.wait(timeout=2)
                if rc or proc.stderr.read():
                    raise subprocess.CalledProcessError(rc, "traza")
            finally:
                if proc.poll() is None:
                    proc.kill()
        fin, m = stat()
        r.update(archivo=ident, estable=ident == fin and n <= r["bytes"] <= m)
        return r

    d = {"antes": medir(estado)}
    for k in ("tables", "ruleset"):
        d[k] = medir(lambda: inventario(orden("sudo", "-n", "nft", "-j", "list", k), k))
    if any((d[k]["valor"] or {}).get("fuente") == "directa" for k in ("tables", "ruleset")):
        d["directos"] = remoto("srvdmz", ejecutar)
    d["traza"] = medir(traza)
    d["despues"] = medir(estado)
    return d


def adquirir(previo, ejecutar=estricto.ssh):
    """En fallo conservar la otra referencia y el tipo de error, nunca stdout privado."""
    inicio = time.time()
    r = {}
    cursor = {"bytes": previo["bytes"]} if previo else None
    for rol, destino in estricto.HOST.items():
        funciones = [estricto.remoto]
        if rol == "srvdmz":
            funciones += [unico, inventario, resumir, observar]
        cuerpo = "import json,subprocess\n" + "\n".join(inspect.getsource(f) for f in funciones)
        llamada = ("observar(%r,subprocess.run)" % cursor if rol == "srvdmz"
                   else "remoto('dc1',subprocess.run)")
        try:
            programa = cuerpo + "\nprint(json.dumps(" + llamada + ",allow_nan=False))"
            s = ejecutar(["ssh", destino, "python3 -IB -c " + shlex.quote(programa)])
            r[rol] = json.loads(s, object_pairs_hook=unico)
        except Exception as exc:
            r[rol] = {"error": type(exc).__name__}
    return dict(inicio=inicio, fin=time.time(), **r)
