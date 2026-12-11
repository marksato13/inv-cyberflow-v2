"""Compara huellas de una restauración con las huellas de origen (contenido y metadatos).
Uso: comparar_restauracion.py origen.json restaurado.json [--solo-contenido]"""
import json, sys

o = json.load(open(sys.argv[1], encoding='utf-8-sig'))['entradas']
r = json.load(open(sys.argv[2], encoding='utf-8-sig'))['entradas']
solo = '--solo-contenido' in sys.argv
campos = ['tipo', 'sha256', 'bytes', 'destino'] + ([] if solo else ['modo', 'uid', 'gid', 'mtime_ns'])
dif = {}
for k, v in o.items():
    w = r.get(k)
    if w is None:
        dif[k] = 'falta'; continue
    f = [c for c in campos if v.get(c) != w.get(c) and not (c == 'mtime_ns' and v['tipo'] == 'enlace')]
    # mtime de directorios: tar -x lo fija al final; se compara igual
    if f:
        dif[k] = f
sobran = [k for k in r if k not in o]
res = {'entradas_origen': len(o), 'entradas_restauradas': len(r), 'diferencias': len(dif), 'sobran': len(sobran),
       'campos_comparados': campos, 'ejemplos': dict(list(dif.items())[:10])}
print(json.dumps(res, ensure_ascii=False))
