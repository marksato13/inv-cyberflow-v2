import json,sys,subprocess,time
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
import unittest
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/"tests"),str(ROOT/"operacion")]
import test_archivado as ta
import vigia_v2 as vg
import v2ctl as ctl
import presupuesto_vivo as pv

class IntegracionPresupuesto(unittest.TestCase):
 def caso(self,tipo):
  fixture=ta.TestArchivado("runTest");fixture.setUp();self.addCleanup(fixture.doCleanups)
  ar=fixture.arch
  original=ar.pasada_eve
  escrito=[False]
  def llegada():
   if not escrito[0]:
    with fixture.eve.open("ab") as out:out.write(b'{"dato":1}\nparcial')
    escrito[0]=True
   return original()
  ar.pasada_eve=llegada
  ar.a.margen_final_s=0
  gen=fixture.base/"generador";gd=gen/"TECNICA";gd.mkdir(parents=True)
  proc=subprocess.Popen([sys.executable,"-c","import time;time.sleep(30)"])
  self.addCleanup(lambda: proc.poll() is None and proc.kill())
  (gd/"pids.json").write_text(json.dumps({"supervisor":99999999,"P1":proc.pid}))
  plan={"version":1,"max_hueco_s":30,"montajes":[{"id":"sensor","host":"sensor1","ruta":"/","dispositivo":1,"libre_inicial":500000,"restante":100000,"temporales":100000,"drenaje":100000,"max_consumo_bytes_s":100}]}
  pf=fixture.base/"plan.json";pf.write_text(json.dumps(plan))
  a=SimpleNamespace(presupuesto_plan=str(pf),ejecucion="TECNICA",estado_remoto=str(ar.dir/"estado.json"),v2ctl_remoto="v2ctl.py",registro=str(fixture.base/"vigia.jsonl"))
  calls=[]
  def comando(cmd):
   calls.append(cmd)
   if cmd[0]=="ssh" and cmd[1]=="clientes":
    with patch.object(ctl,"RAIZ",gen):ctl.parar(SimpleNamespace(ejecucion="TECNICA",motivo="presupuesto"))
    proc.wait(timeout=3)
    if tipo=="fallo_parada":raise OSError("respuesta perdida tras enviar parada")
    return ""
   if "touch " in cmd[-1]:
    (ar.dir/"PARAR").touch()
    counter={"utc":"2026-12-12T00:00:00Z","nic_rx_dropped":0,"nic_rx_packets":0}
    with patch.object(ta.ar,"contadores",return_value=counter),patch.object(ta.ar,"relojes",return_value={}):
     ar.correr()
    return ""
   if tipo=="ausente":raise OSError("sin medicion")
   return json.dumps({"libre":0 if tipo=="espacio" else 1000000,"dispositivo":1,"epoch":1000})
  v=vg.Vigia(a,ejecutor=comando,reloj=lambda:1000)
  v.presupuesto_previo={"sensor":{"libre":2000000,"dispositivo":1,"epoch":990}}
  self.assertFalse(v.presupuesto())
  self.assertIsNotNone(proc.poll())
  self.assertTrue(fixture.eve.read_bytes().endswith(b"parcial"))
  self.assertEqual(json.loads((gd/"manifiesto-fin.json").read_text())["estado"],"incompleta")
  self.assertEqual(json.loads((ar.dir/"manifiesto.json").read_text())["estado"],"incompleta")
  self.assertTrue((ar.dir/"eve/huecos.jsonl").exists())
  self.assertTrue((gd/"motivo-parada.txt").exists())
  recibo=json.loads((fixture.base/"parada-presupuesto.jsonl").read_text())
  self.assertTrue(recibo["archivo_solicitado"])
  self.assertFalse(recibo["generacion_confirmada"])
  self.assertTrue(any(cmd[1]=="clientes" for cmd in calls))
 def test_espacio_insuficiente(self):self.caso("espacio")
 def test_crecimiento_excesivo(self):self.caso("crecimiento")
 def test_medicion_ausente(self):self.caso("ausente")
 def test_fallo_respuesta_durante_parada(self):self.caso("fallo_parada")
