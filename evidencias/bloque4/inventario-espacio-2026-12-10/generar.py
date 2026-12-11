"""Genera los anexos del inventario de espacio (10-dic) a partir de los datos de trabajo.
Uso: python generar.py ARCHIVO_USB SCRATCH
  ARCHIVO_USB: raíz del archivo (D:\\CYBERFLOW-ARCHIVO-20261208)
  SCRATCH: carpeta con huellas/listados de trabajo (no publicados en bruto)
Escribe en la carpeta de este script: manifiesto-consolidado.csv, exclusiones-y-errores.csv,
duplicados-verificacion.json, codigo-informe.json, indice-archivo.json, restauracion-*.json,
presupuesto-49h-v2.json, lista-eliminacion-propuesta.tsv."""
import csv, glob, json, os, shutil, sys

ARC, SCR = sys.argv[1], sys.argv[2]
AQUI = os.path.dirname(os.path.abspath(__file__))
o = lambda n: os.path.join(AQUI, n)

# 1. índice del archivo y manifiesto consolidado (solo conjuntos verificados)
indice = json.load(open(os.path.join(ARC, 'INDICE.json'), encoding='utf-8'))
json.dump(indice, open(o('indice-archivo.json'), 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
n = 0
with open(o('manifiesto-consolidado.csv'), 'w', newline='', encoding='utf-8') as fo:
    w = None
    for k, v in indice.items():
        man = os.path.join(ARC, v['tar'][:-4] + '.manifiesto.csv')
        for fila in csv.DictReader(open(man, encoding='utf-8')):
            fila['destino_tar'] = 'D:\\CYBERFLOW-ARCHIVO-20261208\\' + fila['destino_tar']
            if w is None:
                w = csv.DictWriter(fo, fieldnames=list(fila)); w.writeheader()
            w.writerow(fila); n += 1
print('manifiesto filas', n)

# 2. exclusiones y errores explícitos
EXC = [
    ('sensor1:/home/m4rk/cyberflow-v2/{reanalisis,extractos-*,publicacion*,paquetes-r4,bloque1}', 'no_archivado',
     'copia detenida por decisión de Mark el 10-dic; parcial 2,94 GB conservado como intento fallido; se conserva en el laboratorio'),
    ('sensor1:/home/m4rk/cyberflow-v2/codigo-{antes-v3-20261125,a5c70ab}', 'no_archivado', 'copia detenida; se conserva en el laboratorio'),
    ('bastion:/home/gadmin/cyberflow-v2/codigo-{antes-v3-20261125,desconocida,a5c70ab}', 'no_archivado', 'copia detenida; se conserva'),
    ('sensor1:/home/m4rk/cf-vivo-20261112/{bateria,fb-complementaria,suricata-et,dns-episodios,dns-piloto,piloto}', 'no_archivado', 'copia detenida; se conserva'),
    ('sensor1:/home/m4rk/cf-e4', 'no_archivado', 'copia detenida; se conserva; 3 corridas canceladas tienen duplicado verificado en el bastión'),
    ('bastion:/home/gadmin/{cf-vivo-20261112/piloto,relay-v2,archivo_tmp,cf-stage}', 'no_archivado', 'copia detenida; se conserva'),
    ('sensor1:/tmp/{cf-piloto-v4a-extracto.tgz,cf-piloto-v4a-extracto-v2.tgz,cf-piloto-stats-relectura.jsonl,cf-verificador-tecnico-piloto}',
     'perdido_por_reinicio', 'los reinicios del 09/10-dic vaciaron /tmp antes de archivarlos; los .tgz eran idénticos (SHA-256) a los del bastión, también vaciados'),
    ('bastion:/tmp/{cf-piloto-v4a-extracto*.tgz,cf-piloto-stats-ventana.jsonl,cf-piloto-resumen,codigo-*.tar.gz}', 'perdido_por_reinicio',
     'vaciado por el reinicio; los codigo-*.tar.gz eran reconstruibles desde git'),
    ('D:\\CYBERFLOW-ARCHIVO-20261208\\sensor1\\home__m4rk\\cf-e4.tar.intento1-detenido-sin-datos-desde-1967MB', 'intento_fallido',
     'primer copiador: tar pax no determinista, se estancó; conservado, no usable para reanudar'),
    ('D:\\CYBERFLOW-ARCHIVO-20261208\\sensor1\\home__m4rk__cyberflow-v2\\v2-antiguos.tar.intento-detenido-por-decision-20261210.parcial',
     'intento_fallido', 'detenido por decisión; incompleto, no verificado'),
    ('todos los conjuntos', 'exclusion_metadatos', 'no se guardan xattr ni ACL (tar sin --xattrs/--acls); atime/ctime excluidos a propósito para un tar determinista'),
]
with open(o('exclusiones-y-errores.csv'), 'w', newline='', encoding='utf-8') as f:
    w = csv.writer(f); w.writerow(['ruta', 'tipo', 'detalle']); w.writerows(EXC)

# 3. duplicados verificados (bastión frente a Sensor1 y .tar internos de Sensor1)
b = json.load(open(os.path.join(SCR, 'h-bas-e4.json')))
s = json.load(open(os.path.join(SCR, 'h-s1-e4.json')))
pares = [('/home/gadmin/cf-e4/archivo-sensor1/' + x, '/home/m4rk/cf-e4/' + x, 'cf-e4/archivo-sensor1/' + x, x)
         for x in ('4c-cancelada-20261109T1058Z', '4c-x3-cancelada-20261109T1350Z', '4c-x3b-cancelada-20261109T1625Z')]
pares.append(('/home/gadmin/cf-b4/pcap', '/home/m4rk/cf-e4/4c-B4-completa-19ep-20261111T1740Z/archivo-pcap', 'cf-b4/pcap',
              '4c-B4-completa-19ep-20261111T1740Z/archivo-pcap'))
dup = []
for rb, rs, kb, ks in pares:
    fb, fs = b[kb]['ficheros'], s[ks]['ficheros']
    dup.append({'copia_bastion': rb, 'original_sensor1': rs, 'ficheros_bastion': len(fb),
                'iguales_sha256': sum(1 for p in fb if p in fs and fs[p][0] == fb[p][0]),
                'solo_en_bastion': sum(1 for p in fb if p not in fs), 'bytes_bastion': sum(x[1] for x in fb.values())})
dup += [
    {'copia_bastion': '/home/gadmin/cf-vivo-20261112/bateria/bateria-vivo.tar', 'original_sensor1': '/home/m4rk/cf-vivo-20261112/bateria-vivo.tar',
     'sha256': 'b3f5eb42e44d5b6226646f71316973b965da3b0cea2fddd2e6d97d9bb3759e94', 'bytes_bastion': 1418045440, 'iguales': True},
    {'copia_bastion': '/home/gadmin/cf-vivo-20261112/fb-complementaria/fb-complementaria.tar', 'original_sensor1': '/home/m4rk/cf-vivo-20261112/fb-complementaria.tar',
     'sha256': '5281c7621775b6f7c3942bf9191746196dc1c36b6445c6c58cb39382a6629309', 'bytes_bastion': 562964480, 'iguales': True},
    {'interno_sensor1': '/home/m4rk/cf-vivo-20261112/bateria-vivo.tar', 'contenido_en': '/home/m4rk/cf-vivo-20261112/bateria/',
     'miembros_tar': 2295, 'iguales_sha256': 2295, 'bytes': 1418045440},
    {'interno_sensor1': '/home/m4rk/cf-vivo-20261112/fb-complementaria.tar', 'contenido_en': '/home/m4rk/cf-vivo-20261112/fb-complementaria/',
     'miembros_tar': 673, 'iguales_sha256': 673, 'bytes': 562964480},
]
json.dump(dup, open(o('duplicados-verificacion.json'), 'w', encoding='utf-8'), indent=1, ensure_ascii=False)

# 4. copias de resultados ya calculados
for src, dst in ((os.path.join(SCR, 'codigo-informe.json'), 'codigo-informe.json'),
                 (os.path.join(ARC, 'prueba-restauracion-linux-20261208.json'), 'restauracion-linux.json'),
                 (os.path.join(ARC, 'prueba-restauracion-windows-20261208.json'), 'restauracion-windows-exfat.json'),
                 (os.path.join(SCR, 'presupuesto-49h-v2.json'), 'presupuesto-49h-v2.json'),
                 (os.path.join(SCR, 'presupuesto_v2.py'), 'presupuesto_v2.py'),
                 (os.path.join(SCR, 'libre.json'), 'libre-20261210.json'),
                 (os.path.join(ARC, 'codigo-reconstruible', 'versiones-bas.tsv'), 'versiones-bastion.tsv'),
                 (os.path.join(ARC, 'codigo-reconstruible', 'versiones-s1.tsv'), 'versiones-sensor1.tsv')):
    shutil.copyfile(src, o(dst))

# 5. lista de eliminación propuesta (para aprobación; nada se ha borrado)
ci = json.load(open(o('codigo-informe.json'), encoding='utf-8'))
filas = []
for k, v in sorted(ci.items()):
    if v['clase'] == 'reconstruible':
        base = '/home/gadmin/cyberflow-v2/' if v['host'] == 'bastion' else '/home/m4rk/cyberflow-v2/'
        filas.append(('A', v['host'], base + v['dir'], v['bytes'], 'codigo_reconstruible', f"git archive {v['commit']} (en GitHub) + VERSION guardado"))
for d in dup:
    if 'copia_bastion' in d:
        filas.append(('B', 'bastion', d['copia_bastion'], d['bytes_bastion'], 'duplicado', 'original verificado en Sensor1: ' + d['original_sensor1']))
    else:
        filas.append(('A', 'sensor1', d['interno_sensor1'], d['bytes'], 'duplicado_interno', 'contenido íntegro en ' + d['contenido_en']))
filas += [('A', 'bastion', '/home/gadmin/pruebas-aep-20261208', 208000, 'temporal_propio', 'pruebas del auditor del 08-dic'),
          ('A', 'sensor1', '/home/m4rk/pruebas-aep-20261208', 159188, 'temporal_propio', 'pruebas del auditor del 08-dic'),
          ('A', 'bastion', '/home/gadmin/ampliar-disco-bastion-20261210.sh', 1222, 'temporal_propio', 'ya ejecutado; copia en este paquete'),
          ('A', 'sensor1', '/home/m4rk/ampliar-disco-sensor1-20261210.sh', 572, 'temporal_propio', 'ya ejecutado; copia en este paquete')]
with open(o('lista-eliminacion-propuesta.tsv'), 'w', newline='', encoding='utf-8') as f:
    w = csv.writer(f, delimiter='\t'); w.writerow(['grupo', 'host', 'ruta_absoluta', 'bytes', 'clase', 'garantia'])
    w.writerows(filas)
tot = {}
for g, h, *_r in filas:
    tot[(g, h)] = tot.get((g, h), 0) + _r[1]
print({f'{g}/{h}': round(v / 1e9, 3) for (g, h), v in tot.items()})
