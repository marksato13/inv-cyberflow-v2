"""Cotejo y reproducción del bloqueo de C49. Sin conexiones al laboratorio."""
import contextlib
import hashlib
import io
import json
from pathlib import Path
import sys

if not __debug__:
    sys.exit("Requiere aserciones")
D = Path(__file__).resolve().parent
R = D.parents[3]
sys.path.insert(0, str(R / "operacion"))
import aislamiento_c13 as c13
import criterios_prolongados as cp


def leer(n):
    return json.loads((D / (n+".json")).read_bytes())


def h(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def verificar():
    lineas = (D / "SHA256SUMS").read_text().splitlines()
    archivos = set()
    for linea in lineas:
        sha, n = linea.split("  ",1)
        p = (R/n).resolve()
        assert p.is_relative_to(R) and p not in archivos and h(p) == sha, n
        archivos.add(p)
    r = leer("resolucion")
    assert r["autorizaciones_usadas"] == 0 and not r["alternativa_adoptada"]
    core = r["core"]
    assert all(core[k] for k in ("instalado","coincide","version_ok","mismo_modo_uid_gid",
                               "respaldo_igual","instalado_igual"))
    assert core["lineas_cambiadas"] == 1 and core["rc_prueba"] == 0
    assert set(core["span"]) == {"sesion","velocidad","mtu"}
    assert all(x["rc"] == 0 and x["coincide"] for x in core["span"].values())
    parada = r["parada"]
    assert parada["hash"] == h(R/"operacion/comprobar_parado.sh")
    assert parada["unica_vm"] and parada["clientes_encendida"]
    assert parada["rc_inventario"] == parada["rc"] == 0
    assert parada["resumen"] == dict(parado="si",fallos=0,no_verificados=0)
    assert len(parada["controles"]) == 11 and set(parada["controles"].values()) == {"ok"}
    v = r["v1"]
    assert v["script"] == h(R/"operacion/exclusion_v1.py")
    assert v["sin_cambio_en_v1"] and v["temporal_retirado"]
    uno,dos = v["resultados"]
    assert uno["respaldo_igual"] and uno["modifico_copia"] and not dos["modifico_copia"]
    assert all(x["rc"] == 0 and x["cubierto"] and x["previas_intactas"] for x in (uno,dos))
    assert r["guardia"]["acuse_sha256_coincidente"] and not r["guardia"]["aviso_automatico"]
    lin = leer("linux")
    assert lin["rc"] == 0 and "Ran 48 tests" in lin["pruebas"] and lin["pruebas"].rstrip().endswith("OK")
    assert lin["pruebas"].count(" ... ok") == 48
    assert len(lin["intentos_previos"])==2 and all(x["rc"]==1 for x in lin["intentos_previos"])
    ins = leer("despliegue")
    assert ins["ok"] and ins["sin_candado"] and ins["prueba_instalada_rc"] == 0
    assert len(ins["todos"]) == 21 and len(ins["instalados"]) == 4
    for grupo in (lin["huellas"],ins["todos"]):
        for n,sha in grupo.items():
            assert R/n in archivos and h(R/n) == sha, n
    for n,meta in ins["instalados"].items():
        assert meta["sha256"] == lin["huellas"][n] == ins["todos"][n]
        if ins["antes"][n] is None:
            assert n=="operacion/aislamiento_c13.py"
        else:
            antes=ins["antes"][n]
            assert ins["respaldos"][n] == antes and dict(antes,sha256=meta["sha256"]) == meta
    for paso in ("c13-candidato","c13-instalado"):
        caso = leer(paso)
        if paso=="c13-instalado":
            assert caso["respaldo"] and caso["candado_rc"] == 0 and caso["versiones"] == 21
        originales = {k:v for f in caso["filas"] for k,v in f["detalle"].items()}
        def doble(cmd):
            rol = next(rol for rol,host in c13.HOST.items() if host == cmd[1])
            return json.dumps({k:originales[k] for k in c13.CAMPOS[rol]})
        datos = c13.recoger(doble)
        assert datos[0] == dict(srvdmz_limitados=None,srvdmz_bloqueados=None,agente_aplicar=0,dc1_nft_lineas=0)
        assert [datos[1][k]["rc"] for k in datos[0]] == [1,1,0,0]
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            rc = c13.emitir("preflight",datos)
        assert rc == caso["rc"] == 11 and list(map(json.loads,buf.getvalue().splitlines())) == caso["filas"]
        # Caso de contrato de un punto. No es evidencia de cobertura longitudinal.
        _,falta=cp.aislamiento({"inicio":0,"fin":1},[dict(hasta_epoch=1,aislamiento_v1=datos[0])])
        assert len(falta) == 2 and all("srvdmz_" in f for f in falta)
    alt = leer("alternativa")
    f,m = alt["fotografia"],alt["marcas"]
    assert not f["aplicada"] and m["misma_serie"] and m["misma_instancia"]
    for x in ("tables","ruleset"):
        t=f[x]
        assert not t["advertencia"] and t["rc"] == t["tablas"] == t["reglas"] == t["objetos"] == 0
        assert t["metadatos"] == 1
    assert f["proceso_agente"]==dict(identificado=True,aplica=False,pid_estable=True)
    assert f["unidades"]["agente_v2"]["aplicar"] is False
    assert f["traza"]["rc"]==0 and f["traza"]["invalidas"]==0
    assert f["traza"]["lineas"] == m["lineas"] == m["t"]["validas"] == 88606
    assert m["t"]["desde_arranque"] == 11621
    for n in ("aplicado_en","t_aplicacion"):
        assert m[n]["validas"] == m["aplicacion"] == f["traza"]["aplicacion"] == 152
        assert m[n]["maximo"] < m["inicio_agente"] and not m[n]["desde_arranque"]
    print(len(archivos),"SHA-256 | SPAN 3/3 | parada 11/11 | exclusión solo en copia")
    print("C13 estricto RC 11 | dos valores sin verificar | alternativa fuera del criterio")
    print("BLOQUEADO | 0 capturas iniciadas")

if __name__=="__main__":
    verificar()
