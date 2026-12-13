"""Prueba de ambas identidades y rutas de fallo con systemd simulado."""
from pathlib import Path
import sys
import hashlib
import json
from unittest.mock import patch,Mock
import tempfile

sys.path.insert(0,str(Path(__file__).resolve().parents[4]/"operacion"))
import retener_unidad_v10 as aux
import recibo_unidad_v10 as cli

def prueba():
    for host,(rol,senal,limite) in aux.ROLES.items():
        unidad="cf-v2-"+rol+"-tecnica-20261213-b1"
        n=unidad+".service"
        pid=2500000
        inst="a"*32
        inicio=dict(Id=n,LoadState="loaded",ActiveState="active",MainPID=str(pid),
              InvocationID=inst,ControlGroup="/system.slice/"+n,KillSignal=str(senal),KillMode="control-group",
              LimitFSIZE=str(limite),Transient="yes",User="1000")
        final=dict(LoadState="loaded",ActiveState="inactive",Result="success",MainPID="0",
                ExecMainPID=str(pid),ExecMainCode="1",ExecMainStatus="0")
        aux.validar(host,"cf-v2-"+rol+"-v2-adq-20261213t030023z",pid,inst)
        for error in ("otra","nombre",".service","/ruta"):
            try:
                aux.validar(host,unidad+error if error.startswith((".","/")) else error,pid,inst)
            except ValueError:pass
            else:raise AssertionError("unidad libre")
        for modo in ("normal","denegado","pid","instancia","grupo","senal","rc","descargada","sin_grupo_vacio"):
            x=dict(inicio)
            y=dict(inicio)
            f=dict(final)
            if modo=="pid":y["MainPID"]="25"
            if modo=="instancia":y["InvocationID"]="b"*32
            if modo=="grupo":x["ControlGroup"]="/system.slice/otro"
            if modo=="senal":x["KillSignal"]="9"
            if modo=="rc":f["ExecMainStatus"]="1"
            if modo=="descargada":f["LoadState"]="not-found"
            lib=Mock()
            lib.sd_bus_default_system.return_value=1
            lib.sd_bus_call_method.return_value=-13 if modo=="denegado" else 1
            def propiedades(nombre,campos):
                assert nombre==n
                if campos==aux.FINAL:return f
                return x if prop.call_count==1 else y
            with tempfile.TemporaryDirectory(dir=Path.cwd()) as tmp, patch.object(aux,"RAIZ",Path(tmp)), \
                patch.object(aux,"propiedades",side_effect=propiedades) as prop, \
                patch.object(aux.ctypes,"CDLL",return_value=lib), \
                patch.object(aux.subprocess,"run",return_value=Mock(returncode=0)) as stop, \
                patch.object(aux,"grupo_vacio",return_value=modo!="sin_grupo_vacio"):
                def cierre(bus):
                    if modo=="normal":assert (Path(tmp)/(inst+".fin.json")).is_file()
                lib.sd_bus_flush_close_unref.side_effect=cierre
                try:r=aux.ejecutar(host,unidad,pid,inst)
                except ValueError:
                    assert modo in ("grupo","senal") and stop.call_count==0
                    continue
                assert r["ok"]==(modo=="normal")
                assert stop.call_count==int(modo not in ("pid","instancia"))
                assert lib.sd_bus_flush_close_unref.call_count==1
                if modo=="normal":
                    assert r["fin_sha256"]==hashlib.sha256((Path(tmp)/(inst+".fin.json")).read_bytes()).hexdigest()
                    stop.return_value.stdout=json.dumps(r)
                    with patch.object(cli,"propiedades",return_value={k:x[k] for k in ("MainPID","ControlGroup","InvocationID","ActiveState")}):
                        assert cli.administrado(unidad,pid,inst)==r
                        stop.return_value.stdout=json.dumps(dict(r,fin={}))
                        try:cli.administrado(unidad,pid,inst)
                        except ValueError:pass
                        else:raise AssertionError("recibo alterado")
    return "retencion y rechazo de identidades, cambios, RC y grupos verificados"

if __name__=="__main__":
    if not __debug__:raise SystemExit(2)
    print(prueba())
