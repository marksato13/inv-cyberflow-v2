"""Inspección estructural PCAP y manifiesto; no sustituye emparejamiento DNS/C10."""
import hashlib,struct,re
from pathlib import Path

def inspeccionar(path):
    raw=Path(path).read_bytes();r=dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest(),paquetes=0,integra=False)
    try:
        formatos={b'\xd4\xc3\xb2\xa1':('<',1e6),b'\xa1\xb2\xc3\xd4':('>',1e6),b'\x4d\x3c\xb2\xa1':('<',1e9),b'\xa1\xb2\x3c\x4d':('>',1e9)}
        endian,escala=formatos[raw[:4]]
        if len(raw)<24:raise ValueError('cabecera_incompleta')
        version=struct.unpack(endian+'HH',raw[4:8])
        if version!=(2,4):raise ValueError('version_pcap')
        snap,link=struct.unpack(endian+'II',raw[16:24]);r['enlace']=link
        pos=24
        while pos<len(raw):
            if len(raw)-pos<16:raise ValueError('registro_incompleto')
            sec,frac,cap,total=struct.unpack(endian+'IIII',raw[pos:pos+16]);pos+=16
            if not 0<cap<=total or cap>snap or frac>=escala or cap>len(raw)-pos:raise ValueError('paquete_incompleto')
            if cap!=total:raise ValueError('paquete_truncado')
            stamp=sec+frac/escala
            r.setdefault('primero_epoch',stamp);r['ultimo_epoch']=stamp
            r['paquetes']+=1;pos+=cap
        r['integra']=True
        if not r['paquetes']:r['motivo']='sin_paquetes'
    except (ValueError,KeyError,struct.error) as exc:r['motivo']=str(exc)
    return r

def manifiesto_valido(m,path):
    try:
        p=inspeccionar(path)
        return (m['ok'] is True and m['parcial'] is False and m['terminado'] is True
                and m['fin']>=m['inicio'] and p['integra'] and p['paquetes']>0
                and m['pcap_inspeccion']==p and m['descartados_kernel']==0)
    except (KeyError,TypeError,OSError):return False

def cerrar_manifiesto(path,log,inicio,fin,rc,abortado,terminado,error=None):
    p=inspeccionar(path) if Path(path).exists() else dict(integra=False,paquetes=0,motivo='ausente')
    text=Path(log).read_text() if Path(log).exists() else ''
    drop=re.findall(r'^(\d+) packets dropped by kernel\s*$',text,re.M)
    captured=re.findall(r'^(\d+) packets captured\s*$',text,re.M)
    d=int(drop[0]) if len(drop)==1 else None
    n=int(captured[0]) if len(captured)==1 else None
    ok=bool(not abortado and not error and terminado and rc in (0,124) and d==0 and p['integra'] and p['paquetes']>0 and n==p['paquetes'])
    return dict(ok=ok,parcial=bool(abortado or error or not terminado),inicio=inicio,fin=fin,rc=rc,
                terminado=terminado,error=error,pcap_inspeccion=p,descartados_kernel=d,capturados_log=n)
