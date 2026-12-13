"""Pruebas de las dos incidencias observadas. Todo transporte y /proc se simulan."""
import ast
import importlib.util
import json
from pathlib import Path
import sys
from unittest.mock import patch,Mock
import time

d=Path(__file__).resolve().parent
r=d.parents[3]
sys.path.insert(0,str(r/'operacion'))
import recibo_unidad_v10 as unidad

def probar():
    ident="cf-v2-ext-tecnica-20261213-a1"
    p=dict(MainPID="20",ActiveState="active",ControlGroup="/system.slice/"+ident+".service",InvocationID="prueba")
    lib=Mock()
    lib.sd_bus_default_system.return_value=1
    lib.sd_bus_call_method.return_value=-13
    for segundo,n in [(p,1),(dict(p,MainPID="21"),0),(dict(p,InvocationID="otro"),0)]:
        with patch.object(unidad.ctypes,"CDLL",return_value=lib),patch.object(unidad,"propiedades",side_effect=[p,segundo]),patch.object(unidad.subprocess,"run") as run:
            try:unidad.recoger(ident,20)
            except PermissionError:pass
            else:raise AssertionError("falso recibo")
            assert run.call_count==n
            if n:assert run.call_args.args[0]==["sudo","-n","systemctl","stop",ident]
    # Función exacta del observador, doble de /proc que deniega una lectura.
    arbol=ast.parse((d/"campo_procesos.py").read_bytes())
    fn=next(x for x in arbol.body if isinstance(x,ast.FunctionDef) and x.name=="medir")
    entorno=dict(hora=lambda:1,Path=Path,os=Mock())
    v=entorno["os"].statvfs.return_value
    v.f_bavail=1
    v.f_frsize=4096
    entorno["os"].access.return_value=False
    exec(compile(ast.Module(body=[fn],type_ignores=[]),"<medir>","exec"),entorno)
    with patch.object(Path,"exists",lambda p:p.name=="listo"),patch.object(Path,"stat",return_value=Mock(st_size=2)),patch.object(Path,"is_dir",return_value=True),patch.object(Path,"read_text",return_value="20"),patch.object(Path,"iterdir",side_effect=PermissionError):
        muestra=entorno["medir"](d,"clientes",0)
        assert muestra["fd"] is None and muestra["vivo"] is True
    return dict(fd_ilegibles_conservados=True,rechazo_sin_recibo=True,stop_solo_misma_identidad=True)

if __name__=="__main__":
    print(json.dumps(probar(),sort_keys=True))
