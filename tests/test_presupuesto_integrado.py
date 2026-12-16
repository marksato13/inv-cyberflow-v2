import json,sys,subprocess,tempfile,time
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
  eid="V2-TECNICA-20261212T000000Z"
  ctor=ta.ar.Archivador
  def crear(a):
   a.ejecucion=eid
   return ctor(a)
  fixture=ta.TestArchivado("runTest")
  with patch.object(ta.ar,"Archivador",side_effect=crear):fixture.setUp()
  self.addCleanup(fixture.doCleanups)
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
  gen=fixture.base/"generador";gd=gen/eid;gd.mkdir(parents=True)
  proc=subprocess.Popen([sys.executable,"-c","import time;time.sleep(30)"])
  self.addCleanup(lambda: proc.poll() is None and proc.kill())
  (gd/"pids.json").write_text(json.dumps({"supervisor":99999999,"P1":proc.pid}))
  plan={"version":1,"generacion_confirmacion_s":0.001,"drenaje_max_s":0.1,"max_hueco_s":30,"montajes":[{"id":"sensor","host":"sensor1","ruta":"/","dispositivo":1,"libre_inicial":500000,"restante":100000,"temporales":100000,"drenaje":100000,"max_consumo_bytes_s":100,"partidas":[{"id":"datos","ruta":"/tecnico/nuevo","provision":100000,"inicial":0}]}]}
  pf=fixture.base/"plan.json";pf.write_text(json.dumps(plan))
  a=SimpleNamespace(presupuesto_plan=str(pf),ejecucion=eid,estado_remoto=str(ar.dir/"estado.json"),v2ctl_remoto="v2ctl.py",registro=str(fixture.base/"vigia.jsonl"))
  calls=[]
  def comando(cmd):
   calls.append(cmd)
   if cmd[0]=="ssh" and cmd[1]=="clientes":
    if " estado " in cmd[-1]:
     import io
     from contextlib import redirect_stdout
     buf=io.StringIO()
     with patch.object(ctl,"RAIZ",gen),patch.object(sys,"argv",["v2ctl","estado","--ejecucion",eid,"--json"]),redirect_stdout(buf):
      ctl.main()
     return buf.getvalue()
    with patch.object(ctl,"RAIZ",gen),patch.object(sys,"argv",["v2ctl","parar","--ejecucion",eid,"--motivo","presupuesto"]):ctl.main()
    proc.wait(timeout=3)
    if tipo=="fallo_parada":raise OSError("respuesta perdida tras enviar parada")
    return ""
   if "touch " in cmd[-1]:
    (ar.dir/"PARAR").touch()
    counter={"utc":"2026-12-12T00:00:00Z","nic_rx_dropped":0,"nic_rx_packets":0}
    with patch.object(ta.ar,"contadores",return_value=counter),patch.object(ta.ar,"relojes",return_value={}):
     ar.correr()
    return ""
   if cmd[0]=="ssh" and cmd[1]=="sensor1" and cmd[-1].startswith("cat "):
    name="manifiesto.json" if "manifiesto.json" in cmd[-1] else "estado.json"
    return (ar.dir/name).read_text()
   if tipo=="ausente":raise OSError("sin medicion")
   return json.dumps({"libre":0 if tipo in ("espacio", "fallo_parada") else 1000000,"dispositivo":1,"epoch":1000,"consumos":{"datos":0}})
  v=vg.Vigia(a,ejecutor=comando,reloj=lambda:1000)
  v.presupuesto_previo={"sensor":{"libre":2000000,"dispositivo":1,"epoch":990,"consumos":{"datos":0}}}
  self.assertFalse(v.paso())
  self.assertIsNotNone(proc.poll())
  self.assertTrue(fixture.eve.read_bytes().endswith(b"parcial"))
  self.assertEqual(json.loads((gd/"manifiesto-fin.json").read_text())["estado"],"incompleta")
  self.assertEqual(json.loads((ar.dir/"manifiesto.json").read_text())["estado"],"incompleta")
  self.assertTrue((ar.dir/"eve/huecos.jsonl").exists())
  self.assertTrue((gd/"motivo-parada.txt").exists())
  recibo=json.loads((fixture.base/"parada-presupuesto.jsonl").read_text())
  self.assertTrue(recibo["archivo_solicitado"])
  self.assertTrue(recibo["archivo_finalizado"])
  self.assertTrue(recibo["generacion_confirmada"])
  self.assertTrue(any(cmd[1]=="clientes" for cmd in calls))
 def test_espacio_insuficiente(self):self.caso("espacio")
 def test_medicion_ausente(self):self.caso("ausente")
 def test_fallo_respuesta_durante_parada(self):self.caso("fallo_parada")

class Ledger(unittest.TestCase):
 def plan(self):
  return {"version":1,"generacion_confirmacion_s":0.001,"drenaje_max_s":0.1,"max_hueco_s":30,"montajes":[{"id":"s","host":"sensor1","ruta":"/","dispositivo":1,"libre_inicial":1000,"restante":100,"temporales":20,"drenaje":10,"max_consumo_bytes_s":100,"partidas":[{"id":"datos","ruta":"/nuevo","provision":100,"inicial":0}]}]}
 def test_escritura_descuenta_restante_sin_doble_conteo(self):
  p=self.plan()
  a={"s":{"libre":500,"epoch":1000,"dispositivo":1,"consumos":{"datos":0}}}
  b={"s":{"libre":450,"epoch":1001,"dispositivo":1,"consumos":{"datos":50}}}
  x=pv.evaluar(p,a,None,1000);y=pv.evaluar(p,b,a,1001)
  self.assertEqual(x["montajes"]["s"]["libre"]-x["montajes"]["s"]["umbral"],y["montajes"]["s"]["libre"]-y["montajes"]["s"]["umbral"])
 def test_reserva_historica_no_se_reduce_con_foto_menor(self):
  p=self.plan();p["montajes"][0]["reserva_minima"]=300
  a={"s":{"libre":500,"epoch":1000,"dispositivo":1,"consumos":{"datos":0}}}
  self.assertEqual(pv.evaluar(p,a,None,1000)["montajes"]["s"]["reserva"],300)
 def test_mismo_montaje_dos_veces_rechazado(self):
  p=self.plan();p["montajes"].append(p["montajes"][0].copy())
  with self.assertRaises(ValueError):pv.validar(p)
 def test_partidas_solapadas_rechazadas(self):
  p=self.plan();p["montajes"][0]["partidas"]+=[{"id":"otra","ruta":"/nuevo/a","provision":0,"inicial":0}]
  with self.assertRaises(ValueError):pv.validar(p)

class CrecimientoPresupuesto(unittest.TestCase):
 def setUp(self):
  self.mib = 1024**2
  self.plan = Ledger().plan()
  self.plan["montajes"][0].update(
      libre_inicial=4096 * self.mib, max_consumo_bytes_s=self.mib)
  self.previo = None

 def muestra(self, segundos, libre_mib):
  epoch = 1000 + segundos
  actual = {"s": dict(libre=libre_mib * self.mib, epoch=epoch,
                      dispositivo=1, consumos={"datos": 0})}
  with patch.object(pv, "medir", return_value=actual):
   self.previo, decision = pv.ciclo(self.plan, None, self.previo, lambda: epoch)
  return decision

 def test_rafaga_journal_y_recuperacion(self):
  self.assertTrue(self.muestra(0, 4096)["ok"])
  rafaga = self.muestra(15, 4080)
  self.assertTrue(rafaga["ok"])
  self.assertEqual(rafaga["montajes"]["s"]["exceso_consumo_bytes"], self.mib)
  estable = self.muestra(30, 4080)
  self.assertTrue(estable["ok"])
  self.assertEqual(estable["montajes"]["s"]["exceso_consumo_bytes"], 0)

 def test_llenado_sostenido_acumula_excesos(self):
  self.assertTrue(self.muestra(0, 4096)["ok"])
  self.assertTrue(self.muestra(15, 4071)["ok"])
  decision = self.muestra(30, 4046)
  self.assertTrue(decision["ok"])
  self.assertEqual(decision["alertas"][0]["motivo"], "crecimiento_excesivo")

 def test_rafagas_de_srvdmz_y_clientes_alertan_sin_parar(self):
  for montaje, consumo, intervalo in (("srvdmz", 117_000_000, 3),
                                       ("clientes", 62_857_216, 14)):
   with self.subTest(montaje=montaje):
    self.plan["montajes"][0]["id"] = montaje
    previo = dict(libre=4096 * self.mib, epoch=1000, dispositivo=1, consumos={"datos": 0})
    actual = dict(previo, libre=previo["libre"] - consumo, epoch=1000 + intervalo)
    decision = pv.evaluar(self.plan, {montaje: actual}, {montaje: previo}, actual["epoch"])
    self.assertTrue(decision["ok"])
    self.assertEqual(decision["razones"], [])
    alerta, = decision["alertas"]
    self.assertEqual(alerta["motivo"], "crecimiento_excesivo")
    self.assertEqual(alerta["montaje"], montaje)
    self.assertEqual(alerta["intervalo_s"], intervalo)
    self.assertEqual(alerta["libre_previo"] - alerta["libre"], consumo)

 def test_vigia_registra_alerta_sin_solicitar_parada(self):
  self.muestra(0, 4096)
  decision = self.muestra(3, 3984)
  with tempfile.TemporaryDirectory() as carpeta:
   plan = Path(carpeta) / "plan.json"
   registro = Path(carpeta) / "vigia.jsonl"
   plan.write_text(json.dumps(self.plan))
   with patch.object(pv, "ciclo", return_value=({}, decision)):
    vigia = vg.Vigia(SimpleNamespace(presupuesto_plan=plan, registro=registro))
    self.assertTrue(vigia.presupuesto())
    self.assertFalse(vigia.detenido)
   self.assertEqual(json.loads(registro.read_text())["tipo"], "alerta_presupuesto")
   self.assertEqual(json.loads((plan.parent / "presupuesto.jsonl").read_text())["alertas"],
                    decision["alertas"])

 def test_espacio_insuficiente_durante_rafaga(self):
  self.assertTrue(self.muestra(0, 830)["ok"])
  decision = self.muestra(3, 798)
  self.assertFalse(decision["ok"])
  self.assertEqual(decision["razones"], ["s:espacio_insuficiente"])
  self.assertEqual(decision["alertas"][0]["motivo"], "crecimiento_excesivo")

 def test_perdida_de_seguimiento_durante_rafaga(self):
  self.assertTrue(self.muestra(0, 4096)["ok"])
  self.assertEqual(self.muestra(31, 4080)["razones"], ["s:seguimiento_perdido"])


class ColectorReal(unittest.TestCase):
 def test_bloques_y_ancla_sin_leer_contenido_al_receptor(self):
  import tempfile,os,hashlib
  with tempfile.TemporaryDirectory() as td:
   p=Path(td);f=p/'eve';f.write_bytes(b'linea original\n')
   st=f.stat();free=os.statvfs(p).f_bavail*os.statvfs(p).f_frsize
   m={"id":"s","host":None,"ruta":td,"dispositivo":st.st_dev,"libre_inicial":free,"restante":8192,"temporales":0,"drenaje":0,"max_consumo_bytes_s":1000000,"partidas":[{"id":"eve","ruta":str(f),"provision":8192,"inicial":0,"requerida":True,"inodo_inicial":st.st_ino,"ancla_offset":0,"ancla_bytes":len(f.read_bytes()),"ancla_sha256":hashlib.sha256(f.read_bytes()).hexdigest()}]}
   plan={"version":1,"generacion_confirmacion_s":0.001,"drenaje_max_s":0.1,"max_hueco_s":30,"montajes":[m]}
   out=pv.medir(plan,vg.ejecutar)
   self.assertEqual(out["s"]["consumos"]["eve"],st.st_blocks*512)
   self.assertNotIn("linea original",json.dumps(out))
   f.write_bytes(b'linea alterada\n')
   with self.assertRaises(RuntimeError):pv.medir(plan,vg.ejecutar)


class CanalInaccesible(unittest.TestCase):
 def test_no_cierra_archivo_si_generacion_no_confirmada(self):
  import tempfile
  with tempfile.TemporaryDirectory() as td:
   p=Path(td);pf=p/'plan.json'
   pf.write_text(json.dumps({"version":1,"generacion_confirmacion_s":0.001,"drenaje_max_s":0.01,"max_hueco_s":30,"montajes":[{"id":"s","host":None,"ruta":"/","dispositivo":1,"libre_inicial":100,"restante":1,"temporales":1,"drenaje":1,"max_consumo_bytes_s":1,"partidas":[{"id":"d","ruta":"/nuevo","provision":1,"inicial":0}]}]}))
   calls=[]
   def falla(cmd):
    calls.append(cmd);raise OSError("canal ausente")
   a=SimpleNamespace(presupuesto_plan=str(pf),ejecucion="V2-TECNICA-20261212T000000Z",estado_remoto="/tecnico/estado.json",v2ctl_remoto="v2ctl.py",registro=str(p/'vigia.jsonl'))
   v=vg.Vigia(a,ejecutor=falla,dormir=lambda _:None)
   self.assertFalse(v.paso());self.assertTrue(v.detenido)
   self.assertFalse(any("touch " in cmd[-1] for cmd in calls))
   x=json.loads((p/'parada-presupuesto.jsonl').read_text())
   self.assertFalse(x["generacion_confirmada"]);self.assertFalse(x["archivo_solicitado"])


class SupervisorSinCanal(unittest.TestCase):
 def caso(self,con_permiso):
  import tempfile,signal,os
  with tempfile.TemporaryDirectory() as td:
   root=Path(td);eid="V2-TECNICA-20261212T000000Z";d=root/eid;d.mkdir()
   dummy=root/'dummy';dummy.mkdir();(dummy/'clientes_lab_v2.py').write_text("import time;time.sleep(30)\n")
   (d/'programa.json').write_text('{}')
   if con_permiso:(d/'PERMISO_CAPTURA').touch()
   original=ctl.detener_sin_permiso
   def vencido(d,h,inicio,**kwargs):
    return original(d,h,inicio,ahora=lambda:inicio+(91 if con_permiso else 121),**kwargs)
   a=SimpleNamespace(ejecucion=eid,programa=d/'programa.json',requiere_permiso=True,permiso_max_s=90,permiso_gracia_s=120)
   anteriores={s:signal.getsignal(s) for s in (signal.SIGTERM,signal.SIGINT)}
   try:
    with patch.object(ctl,'RAIZ',root),patch.object(ctl,'GEN',dummy),patch.object(ctl.prg,'cargar',return_value={'perfiles':{'P1':{'origen':'127.0.0.1'}}}),patch.object(ctl,'relojes',return_value={}),patch.object(ctl,'entorno',return_value={}),patch.object(ctl,'detener_sin_permiso',side_effect=vencido):
     self.assertEqual(ctl.supervisar(a),0)
   finally:
    for s,h in anteriores.items():signal.signal(s,h)
   m=json.loads((d/'manifiesto-fin.json').read_text());self.assertEqual(m['estado'],'incompleta')
   self.assertEqual(m['motivo'],'sin_permiso_captura')
   self.assertTrue(all(c!=0 for c in m['codigos'].values()))
   pid=json.loads((d/'pids.json').read_text())['P1']
   self.assertFalse(ctl.vivo(pid))
 def test_permiso_caducado90s_detiene_hijo_real(self):self.caso(True)
 def test_permiso_ausente120s_detiene_hijo_real(self):self.caso(False)
