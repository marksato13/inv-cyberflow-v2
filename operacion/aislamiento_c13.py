"""C13. Solo lectura. Un contador sin evidencia nunca equivale a cero."""
import inspect
import json
import shlex
import subprocess
import sys

CAMPOS = {"srvdmz": ("srvdmz_limitados", "srvdmz_bloqueados", "agente_aplicar"),
          "dc1": ("dc1_nft_lineas",)}
HOST = {"srvdmz": "srvdmz", "dc1": "dcadmin@10.10.10.20"}


def remoto(rol, ejecutar):
    """Código enviado sin dependencias del proyecto. No retorna reglas ni direcciones."""
    import json
    import re
    import subprocess
    import time

    def consultar(argv, interpretar):
        d = dict(valor=None, rc=None, inicio=time.time())
        try:
            x = ejecutar(argv, capture_output=True, text=True, timeout=4)
            d["rc"] = x.returncode
            if x.returncode:
                d["error"] = "consulta_fallida"
            elif x.stderr.strip():
                d["error"] = "diagnostico_no_vacio"
            else:
                d["valor"] = interpretar(x.stdout)
        except subprocess.TimeoutExpired:
            d["error"] = "plazo"
        except (OSError, ValueError, TypeError, KeyError, AttributeError):
            d["error"] = "lectura_invalida"
        d["fin"] = time.time()
        return d

    def elementos(raw, nombre):
        items = json.loads(raw)["nftables"]
        if not isinstance(items, list):
            raise ValueError
        objetos = [x for x in items if set(x) != {"metainfo"}]
        if len(objetos) != 1 or set(objetos[0]) != {"set"}:
            raise ValueError
        s = objetos[0]["set"]
        if (s["family"], s["table"], s["name"]) != ("inet", "cyberflow_dmz", nombre):
            raise ValueError
        if not s["type"] or "elements" in s:
            raise ValueError
        # nft -j list set incluye los miembros en elem y omite elem si está vacío.
        valores = s.get("elem", [])
        if not isinstance(valores, list):
            raise ValueError
        return int(bool(valores))

    def agente(raw):
        if not raw.strip().startswith("{ path=/") or "argv[]=" not in raw or "}" not in raw:
            raise ValueError
        return int(bool(re.search(r"(?:^|[\s;])--aplicar(?:$|[=\s;])", raw)))

    if rol == "dc1":
        return {"dc1_nft_lineas": consultar(["sudo","-n","nft","list","ruleset"],
                                           lambda raw: len(raw.splitlines()))}
    if rol != "srvdmz":
        raise ValueError("rol")
    d = {}
    for nombre in ("limitados", "bloqueados"):
        d["srvdmz_" + nombre] = consultar(
            ["sudo","-n","nft","-j","list","set","inet","cyberflow_dmz",nombre],
            lambda raw: elementos(raw, nombre))
    d["agente_aplicar"] = consultar(
        ["systemctl","show","ppi-enforce-agent-v2-dmz.service","--property=ExecStart","--value"], agente)
    return d


def ssh(orden):
    cmd = ["ssh","-n","-o","BatchMode=yes","-o","StrictHostKeyChecking=yes",
           "-o","ConnectTimeout=8", *orden[1:]]
    return subprocess.run(cmd, capture_output=True, text=True, check=True, timeout=20).stdout


def recoger(ejecutor=ssh):
    recibos = {}
    for rol, campos in CAMPOS.items():
        codigo = ("import json,subprocess\n" + inspect.getsource(remoto)
                  + "\nprint(json.dumps(remoto(" + repr(rol) + ",subprocess.run)))")
        try:
            raw = ejecutor(["ssh", HOST[rol], "python3 -IB -c " + shlex.quote(codigo)])
            d = json.loads(raw)
            if not isinstance(d, dict) or set(d) != set(campos):
                raise ValueError
        except (ValueError, TypeError, OSError, RuntimeError, subprocess.SubprocessError) as exc:
            d = {k: dict(valor=None, rc=None, error=type(exc).__name__) for k in campos}
        for k in campos:
            r = d[k]
            if (not isinstance(r, dict) or type(r.get("rc")) is not int or r["rc"] != 0
                    or "error" in r or type(r.get("valor")) is not int or r["valor"] < 0
                    or not isinstance(r.get("inicio"), (float,int)) or not isinstance(r.get("fin"), (float,int))
                    or not 0 < r["inicio"] <= r["fin"]):
                r = r if isinstance(r,dict) else {}
                r = dict(valor=None, rc=r.get("rc"), error=r.get("error","recibo_invalido"),
                         inicio=r.get("inicio"), fin=r.get("fin"))
            recibos[k] = r
    return {k:r["valor"] for k,r in recibos.items()}, recibos


def emitir(modo, datos):
    valores, recibos = datos
    if modo == "preflight":
        fallos = 0
        grupos = {"srvdmz_sets_vacios": CAMPOS["srvdmz"][:2],
                  "agente_v1_sombra": ("agente_aplicar",),
                  "dc1_sin_restricciones": CAMPOS["dc1"]}
        for nombre, campos in grupos.items():
            positivos = any(valores[k] is not None and valores[k] > 0 for k in campos)
            falta = any(valores[k] is None for k in campos)
            estado = "fallo" if positivos else "no_verificado" if falta else "ok"
            fallos += estado != "ok"
            print(json.dumps(dict(comprobacion=nombre, resultado=estado,
                                  detalle={k:recibos[k] for k in campos}), sort_keys=True))
        return 10 + fallos if fallos else 0
    elif modo == "final":
        for k,v in valores.items():
            print(k, v if v is not None else "no_verificado")
        print("recibos_c13", json.dumps(recibos,sort_keys=True))
    else:
        raise ValueError("modo")
    return 1 if any(v is not None and v > 0 for v in valores.values()) else 2 if None in valores.values() else 0


if __name__ == "__main__":
    if sys.argv[1:] not in (["preflight"], ["final"]):
        raise SystemExit(2)
    sys.exit(emitir(sys.argv[1], recoger()))
