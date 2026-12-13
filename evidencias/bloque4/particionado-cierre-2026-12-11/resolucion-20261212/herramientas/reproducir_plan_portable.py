from pathlib import Path
import sys,json,hashlib,subprocess
import argparse
ap=argparse.ArgumentParser();ap.add_argument("--codigo",type=Path,required=True);ap.add_argument("--salida",type=Path,required=True);a=ap.parse_args()
p=a.codigo.resolve();d=a.salida.resolve();d.mkdir(parents=True,exist_ok=False)
sys.path[:0]=[str(p/"generador")]
import clientes_lab_v2 as g
prog=json.loads((p/"programas/captura-49h.json").read_text());res={}
original=g.tx.clasificar
try:
 g.tx.clasificar=lambda accion,reg,destinos:reg.update(clase="ok")
 for perfil,spec in prog["perfiles"].items():
  reloj=[0.0];counts={"dns":0,"acciones":0,"bytes_solicitados":0,"max_bytes_solicitados":0,"conexiones":set()}
  def ejecutar(accion,reg):
   if accion=="dns":
    reg["dns_respuestas"]=[prog["destinos"]["servidor"]];counts["dns"]+=1
   else:
    counts["acciones"]+=1
    n=reg.get("bytes_solicitados") or 0
    counts["bytes_solicitados"]+=n;counts["max_bytes_solicitados"]=max(n,counts["max_bytes_solicitados"])
    counts["conexiones"].add(reg.get("conexion_n"))
  destino=d/("programa-tecnico-"+perfil)
  gen=g.Generador(prog,hashlib.sha256((p/"programas/captura-49h.json").read_bytes()).hexdigest(),perfil,spec["origen"],"CALENDARIO-SIN-RED",destino,reloj=lambda:reloj[0],dormir=lambda s:reloj.__setitem__(0,reloj[0]+s),ejecutar=ejecutar)
  # Bloquear cualquier creacion de sockets: este ensayo solo planifica acciones.
  import socket
  from unittest.mock import patch
  with patch.object(socket,"socket",side_effect=AssertionError("socket prohibido en planificacion")):estado=gen.correr()
  counts["conexiones"]=len(counts["conexiones"]);counts["estado"]=estado;res[perfil]=counts
finally:g.tx.clasificar=original
out={"supuestos":["Reloj virtual, latencia de servicio cero y todas las acciones exitosas; no predice retransmisiones ni errores.","Se usa el generador real, semillas, pausas, jornadas, niveles y distribuciones; clasificacion de respuestas inyectada.","bytes solicitados no son bytes PCAP. Paquetes requieren segmentacion, ACK, DNS, TLS y copias de SPAN; no equiparar conexiones con paquetes."],"perfiles":res,"duracion_virtual_s":prog["duracion_s"]}
(d/"planificacion-49h-sin-red.json").write_text(json.dumps(out,indent=2));print(json.dumps(out,indent=2))
