"""Dobles sin red. Ningún proceso ni dato de una ejecución real."""
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

R=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(R/"operacion"),str(R/"captura")]
import presupuesto_vivo as pv
import archivar_v2 as ar
import atencion_aborto as aa
import fases_v2 as fases
import vigia_v2 as vg

PLANTILLA=R/"evidencias/bloque4/particionado-cierre-2026-12-11/admision-v10-cuota-20261213/contrato.json"
ID="V2-C49-20990101T000000Z"

class Casos(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root=Path(tmp.name).resolve()
        self.d=self.root/"cyberflow-v2"/"ejecuciones"/ID
        self.d.mkdir(parents=True)
        self.c=self.d.parents[1]/"CAPTURA_EN_CURSO"
        self.c.write_text(ID+" desde 1000\n")
        self.plan=json.loads(PLANTILLA.read_bytes())
        self.plan.update(autoriza_captura=True,ejecucion=ID,c13=fases.POLITICA_C13,candidato="1"*40)
        self.raw=json.dumps(self.plan).encode()
        self.sha=hashlib.sha256(self.raw).hexdigest()
        (self.d/"presupuesto-plan.json").write_bytes(self.raw)
        (self.d/"presupuesto-plan.sha256").write_text(self.sha)
        self.guardar("lanzamiento.json",dict(ejecucion=ID,presupuesto_sha256=self.sha,
            planificado=dict(archivador_desde_epoch=1000,captura_hasta_epoch=177400),
            tipo_ejecucion="captura_definitiva",programa_sha256=fases.PROGRAMA,
            codigo_version=self.plan["candidato"],contencion_v10=True))
        self.args=SimpleNamespace(ejecucion=ID,contencion_v10=True,presupuesto_sha256=self.sha,
            presupuesto_plan=str(self.d/"presupuesto-plan.json"),registro=str(self.d/"vigia.jsonl"),
            v2ctl_remoto="v2ctl.py",estado_remoto="/tecnico/estado.json",cada=10)
        self.marca=1000.001
        self.llamadas=[]

    def guardar(self,n,obj):
        (self.d/n).write_text(json.dumps(obj)+"\n")

    def doble(self,cmd):
        instruccion=cmd[-1]
        self.llamadas.append(instruccion)
        if "comprobar(" in instruccion:return "{}"
        if "statvfs" in instruccion:
            import ast,shlex
            source=shlex.split(instruccion)[-1] if cmd[0]=="ssh" else instruccion
            m=ast.literal_eval(source.split("\nm=",1)[1].splitlines()[0])
            self.assertIn(m,self.plan["montajes"])
            return json.dumps(dict(dispositivo=m["dispositivo"],libre=m["libre_inicial"]-m.get("imagen_pagada",0),
                    epoch=self.marca if m["id"]=="clientes" else 1000,consumos={x["id"]:0 for x in m["partidas"]}))
        if " parar " in instruccion or "touch " in instruccion:return ""
        if " estado " in instruccion:return '{"terminado":true}'
        if instruccion.endswith("/estado.json"):return '{"estado":"terminado"}'
        if instruccion.endswith("/manifiesto.json"):return json.dumps(dict(ejecucion=ID,estado="incompleta",motivo="parada"))
        if instruccion.endswith("/contencion.json"):return json.dumps(dict(ejecucion=ID,estado="incompleta",confirmado=True,rc=1))
        raise AssertionError(instruccion)

    def veto(self):
        monotono=0
        v=vg.Vigia(self.args,ejecutor=self.doble,reloj=lambda:1000,dormir=lambda s:None,
                   monotono=lambda:monotono)
        self.assertTrue(v.presupuesto())
        self.assertFalse(any(" parar " in x for x in self.llamadas))
        monotono=601
        self.assertFalse(v.presupuesto())
        r=json.loads((self.d/"presupuesto.jsonl").read_bytes().splitlines()[-1])
        self.assertEqual(r['razones'],["clientes:medicion_vencida"])
        self.assertFalse(any("touch " in x and "PERMISO" in x for x in self.llamadas))
        self.assertTrue(any(" parar " in x for x in self.llamadas))
        return r

    def test_edad_veto_fechado_y_orden(self):
        r=self.veto()
        self.assertEqual([x["id"] for x in r["adquisicion"]],
                    ["sensor1","srvdmz","dc1","clientes","bastion-datos","bastion-raiz"])
        c=r["adquisicion"][3]
        self.assertEqual(c["estado"],"adelantada")
        self.assertAlmostEqual(c["edad_s"],-0.001)
        self.assertEqual(c["epoch"],self.marca)
        self.assertEqual(c["inicio"],c["fin"])
        self.assertEqual(c["evaluacion"],1000)
        self.assertGreaterEqual(c["mono_fin_ns"],c["mono_inicio_ns"])

    def test_limites_y_no_finitos(self):
        for t,esperado in [(1000,"vigente"),(940,"vigente"),(939.99,"antigua"),(1000.01,"adelantada"),
                           (float("nan"),"no_finita"),(float("inf"),"no_finita"),(None,"ausente_o_invalida")]:
            with self.subTest(t=t):
                self.marca=t
                actual,r=pv.ciclo(self.plan,self.doble,None,lambda:1000)
                self.assertEqual(r["ok"],esperado=="vigente")
                self.assertEqual(r["adquisicion"][3]["estado"],esperado)
                json.dumps(r,allow_nan=False)

    def test_perdida_de_canal_conserva_consultas(self):
        def desconexion(cmd):
            if cmd[1]=="clientes":raise TimeoutError()
            return self.doble(cmd)
        _,r=pv.ciclo(self.plan,desconexion,None,lambda:1000)
        self.assertFalse(r["ok"])
        self.assertEqual([x.get("epoch") for x in r["adquisicion"]],[1000]*3+[None])
        self.assertEqual(r["adquisicion"][-1]["error"],"TimeoutError")

    def test_reintento_hasta_agotar_gracia(self):
        self.marca=939.8
        r=self.veto()
        self.assertEqual(r["adquisicion"][3]["estado"],"antigua")
        self.assertEqual(sum("consumos={}" in x for x in self.llamadas),12)
        self.assertEqual(sum("comprobar(" in x for x in self.llamadas),2)

    def test_candado_ajeno(self):
        self.veto()
        self.c.write_text("OTRO desde 999\n")
        self.assertFalse(aa.atender(self.d,ID,self.sha,self.c,lambda *a,**k:self.fail()))
        self.assertTrue((self.d/"intervencion-aborto").exists())

    def test_drenaje_ajeno(self):
        self.veto()
        p=self.d/"drenaje-presupuesto.jsonl"
        p.write_text(p.read_text().replace(ID,"OTRO"))
        self.assertFalse(aa.atender(self.d,ID,self.sha,self.c,lambda *a,**k:self.fail()))
        self.assertFalse((self.d/"atencion-reclamada").exists())

    def test_sin_confirmacion_no_adelanta_cierre(self):
        self.veto()
        p=self.d/"parada-presupuesto.jsonl"
        x=json.loads(p.read_bytes())
        x["generacion_confirmada"]=False
        self.guardar(p.name,x)
        self.assertFalse(aa.atender(self.d,ID,self.sha,self.c,lambda *a,**k:self.fail()))

    def test_no_repetir_si_falta_recibo(self):
        self.veto()
        def sin_recibos(*a,**k):
            self.guardar("cierre-rechazado.json",{"global":"no_aprobada","motivos":["fin_no_acreditado"]})
            return SimpleNamespace(returncode=4)
        self.assertFalse(aa.atender(self.d,ID,self.sha,self.c,sin_recibos))
        self.assertTrue((self.d/"intervencion-aborto").exists())
        self.assertFalse(aa.atender(self.d,ID,self.sha,self.c,lambda *a,**k:self.fail()))

    def test_nic_incompleta_sin_imputar_cero(self):
        with patch.object(Path,"read_text",side_effect=OSError()):
            x=ar.muestra_nic("inexistente")
        self.assertIsNone(x["rx_dropped"])
        self.assertGreaterEqual(x["mono_hasta_ns"],x["mono_desde_ns"])

    @unittest.skipUnless(sys.platform.startswith("linux"),"Requiere Bash y sesión Linux independiente")
    def test_vigia_cierra_en_sesion_sin_terminal(self):
        self.veto()
        # Copia idéntica del cierre en una raíz efímera. No se llama al lanzador.
        op=self.root/"op"
        op.mkdir()
        shutil.copyfile(R/"operacion/cerrar_v2.sh",op/"cerrar_v2.sh")
        (op/"vigilar_cierre_v10.py").write_text("import pathlib,sys\nd=pathlib.Path(sys.argv[1]);(d/'inicio-cierre-v10').touch();(d/'control-cierre-ok').touch()\nimport time\nwhile not (d/'fin-cierre-v10').exists():time.sleep(.05)\n")
        for n in ("recibo_unidad_v10.py","guardia_cierre.py","contadores_lab.sh"):
            (op/n).write_text("exit 0\n" if n.endswith(".sh") else "pass\n")
        (op/"vigilar_referencias.py").write_text("print('{}')\n")
        (op/"analizar_sondeo.py").write_text("print('{}')\n")
        doble=op/"ssh"
        doble.write_text("""#!/bin/bash
case "${!#}" in
 *"test -"* ) echo si ;;
 *"systemctl is-active"*) echo 42 ;;
 *"python3 -IB -"*) printf 'LoadState=loaded\\nActiveState=inactive\\nResult=success\\nExecMainPID=42\\nExecMainCode=1\\nExecMainStatus=0\\nMainPID=0\\n' ;;
 *"supervisor.jsonl") : ;;
 *"manifiesto"*|*"contencion.json") echo '{"estado":"incompleta"}' ;;
 *) echo inesperado >&2; exit 9 ;;
esac
""")
        doble.chmod(0o700)
        def ejecutar(cmd,**kw):
            self.assertEqual(cmd[2:],[ID,"--solo-aborto"])
            env=dict(HOME=str(self.root),PATH=str(op)+":/usr/bin:/bin",LANG="C.UTF-8")
            return subprocess.run(["bash",str(op/"cerrar_v2.sh"),*cmd[2:]],cwd=self.root,
                                    start_new_session=True,env=env,timeout=15,**kw)
        self.assertTrue(aa.atender(self.d,ID,self.sha,self.c,ejecutar),
                        (self.d/"atencion-aborto.jsonl").read_text()+(self.d/"atencion-salida.txt").read_text())
        self.assertTrue(self.c.exists())
        self.assertTrue((self.d/"fin-cierre-v10").exists())
        self.assertFalse(aa.atender(self.d,ID,self.sha,self.c,lambda *a,**k:self.fail()))
        self.assertEqual(json.loads((self.d/"cierre-rechazado.json").read_bytes())["global"],"no_aprobada")
