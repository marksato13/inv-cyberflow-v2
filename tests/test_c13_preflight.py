"""Casos técnicos C13. Ni SSH real, ni cambios de reglas o procesos de laboratorio."""
from contextlib import redirect_stdout
from io import StringIO
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest
import os

R = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(R/"operacion"))
import aislamiento_c13 as c
import criterios_prolongados as cp
import revisar_criterios as rev
import vigia_v2 as vg


class Pruebas(unittest.TestCase):
    def setUp(self):
        self.temporal = TemporaryDirectory()
        self.addCleanup(self.temporal.cleanup)
        self.d = Path(self.temporal.name)
        self.cambios = {}
        self.ordenes = []

    def local(self, argv, **kw):
        if argv[0] == "systemctl":
            k = "agente"
            texto = "{ path=/usr/bin/python3 ; argv[]=/usr/bin/python3 agente.py ; }"
        elif argv[-1] == "ruleset":
            k, texto = "dc1", ""
        else:
            k = argv[-1]
            obj = dict(family="inet",table="cyberflow_dmz",name=k,type="ipv4_addr")
            texto = json.dumps(dict(nftables=[dict(set=obj)]))
        return subprocess.CompletedProcess(argv,*self.cambios.get(k,(0,texto,"")))

    def ssh(self, cmd):
        self.ordenes.append(cmd)
        if cmd[1] not in c.HOST.values():
            return ""
        rol = next(r for r,h in c.HOST.items() if h == cmd[1])
        return json.dumps(c.remoto(rol,self.local))

    def medir(self):
        return c.recoger(self.ssh)

    def emitir(self, modo, datos):
        buf = StringIO()
        with redirect_stdout(buf):
            rc = c.emitir(modo,datos)
        return rc,buf.getvalue()

    def vigia(self):
        a = SimpleNamespace(registro=str(self.d/"vigia.jsonl"),ejecucion="TECNICA",
                            v2ctl_remoto="/tecnica/v2ctl.py",contencion_v10=True)
        v = vg.Vigia(a, ejecutor=self.ssh,reloj=lambda: 10.0)
        v.supervision(dict(libre_gb=10,eve_huecos=0,pcap_huecos=0))
        fila = json.loads((self.d/"supervision.jsonl").read_text())
        return v,fila

    def cierre(self, datos):
        (self.d/"contadores-lab-fin.txt").write_text("=== aislamiento_v1\n"+self.emitir("final",datos)[1])
        (self.d/"exclusion-v1.json").write_text('{"cubierto":true}')
        lineas = self.emitir("preflight",self.medir())[1]
        (self.d/"preflight-lab.jsonl").write_text(lineas+'{"comprobacion":"exclusion_v1","resultado":"ok"}\n')
        return rev.c13(self.d,self.d)

    def test_equivalencia_ceros_comprobados(self):
        d = self.medir()
        self.assertEqual(list(d[0].values()),[0,0,0,0])
        self.assertEqual(self.emitir("preflight",d)[0],0)
        self.assertTrue(self.cierre(d)["ok"])
        v,f = self.vigia()
        self.assertFalse(v.detenido)
        self.assertEqual(f["aislamiento_v1"],d[0])

    def test_dos_ausentes(self):
        self.cambios.update(limitados=(1,"","ausente"),bloqueados=(1,"","ausente"))
        datos = self.medir()
        self.assertEqual(self.emitir("preflight",datos)[0],11)
        self.assertEqual(datos[1]["srvdmz_bloqueados"]["rc"],1)
        self.assertNotIn("srvdmz_bloqueados 0",self.emitir("final",datos)[1])
        _,f = self.vigia()
        self.assertIsNone(f["aislamiento_v1"]["srvdmz_limitados"])
        self.assertEqual(len(cp.aislamiento(dict(inicio=0,fin=10),[f])[1]),2)

    def test_positivo_y_ausencia(self):
        self.cambios.update(limitados=(1,"","sin respuesta"),agente=(0,"{ path=/p ; argv[]=/p --aplicar ; }",""))
        v,f = self.vigia()
        self.assertTrue(v.detenido)
        self.assertEqual(f["aislamiento_v1"]["agente_aplicar"],1)
        self.assertIsNone(f["aislamiento_v1"]["srvdmz_limitados"])
        self.assertEqual(len([x for x in self.ordenes if " parar " in x[-1]]),1)
        self.assertEqual(self.emitir("preflight",self.medir())[0],12)

    def test_evidencia_final_incompleta(self):
        self.cambios["dc1"] = (1,"","acceso")
        d = self.medir()
        self.cambios.clear()
        self.assertIsNone(self.cierre(d)["ok"])

    def test_set_con_elementos(self):
        s = dict(family="inet",table="cyberflow_dmz",name="limitados",type="ipv4_addr",elem=["192.0.2.5"])
        self.cambios["limitados"] = (0,json.dumps({"nftables":[{"set":s}]}),"")
        self.assertEqual(self.medir()[0]["srvdmz_limitados"],1)
        self.assertTrue(self.vigia()[0].detenido)

    def test_dc1_no_vacio(self):
        self.cambios["dc1"] = (0,"table inet ejemplo {\n}\n","")
        self.assertEqual(self.medir()[0]["dc1_nft_lineas"],2)
        self.assertFalse(self.cierre(self.medir())["ok"])

    def test_invalidos(self):
        for texto in ["", "truncado", '{}', '{"nftables":[]}', '{"nftables":[{"set":{"name":"otro"}}]}']:
            with self.subTest(texto=texto):
                self.cambios["limitados"] = (0,texto,"")
                self.assertIsNone(self.medir()[0]["srvdmz_limitados"])
        self.cambios["agente"] = (0,"","")
        self.cambios["dc1"] = (0,"","aviso")
        self.assertEqual(self.emitir("preflight",self.medir())[0],13)

    def test_canal_perdido(self):
        def falso(cmd):
            if cmd[1]=="srvdmz":
                raise subprocess.TimeoutExpired("ssh",20)
            return self.ssh(cmd)
        datos = c.recoger(falso)
        self.assertEqual(list(datos[0].values()),[None,None,None,0])
        self.assertEqual(self.emitir("preflight",datos)[0],12)

    def test_truncado_ssh(self):
        self.assertEqual(list(c.recoger(lambda cmd:"{")[0].values()),[None]*4)

    def test_no_aprobar_rc_ilegible(self):
        def falso(cmd):
            v=json.loads(self.ssh(cmd))
            for r in v.values():
                r["rc"]=False
            return json.dumps(v)
        self.assertEqual(list(c.recoger(falso)[0].values()),[None]*4)

    def test_contrato_shell(self):
        pre = (R/"operacion/preflight_lab.sh").read_text(encoding="utf8")
        self.assertIn('aislamiento_c13.py" preflight',pre)
        fin = (R/"operacion/contadores_lab.sh").read_text(encoding="utf8")
        self.assertIn('aislamiento_c13.py" final',fin)
        self.assertNotIn("grep -c elements",pre+fin)

    @unittest.skipUnless(sys.platform == "linux","Integración bash en Linux")
    def test_shell_real_sin_red(self):
        doble = self.d/"ssh"
        doble.write_text("""#!/bin/bash
case "$*" in
 *"python3 -IB -c"*)
   if [[ "$*" == *srvdmz* && "$*" != *"dcadmin@"* ]]; then cat "$DOBLES/srvdmz"; else cat "$DOBLES/dc1"; fi ;;
 *"show monitor"*) echo 'Both : Gi1/0/23,Gi2/0/23'; echo 'Destination Ports : Gi2/0/19' ;;
 *"Gi2/0/19"*) echo 'MTU 9198' ;;
 *"GigabitEthernet2/0/19 status"*) echo 'Gi2/0/19 a-1000' ;;
 *esxi-hv-siem*) echo 'vmnic2 x x x x 1000' ;;
 *"ip -o link"*) printf 'PROMISC UP\\nactive\\nactive\\nactive\\n%s\\nyes\\n' "$LIBRE" ;;
 *"sensor1 python3 - "*) echo 'ok regla' ;;
 *"sensor1"*) echo 0 ;;
 *srvdmz*) printf '2\\nyes\\n' ;;
 *dcadmin*) echo yes ;;
 *clientes*) printf 'yes\\n0\\n' ;;
 *) exit 99 ;;
esac
""")
        doble.chmod(0o700)
        env = dict(os.environ, PATH=str(self.d)+":/usr/bin:/bin", DOBLES=str(self.d))
        for fallo,libre,esperado in [(False,73000000000,0),(True,73000000000,1),(False,72999999999,1)]:
            self.cambios = {"limitados":(1,"","error")} if fallo else {}
            for rol in c.CAMPOS:
                (self.d/rol).write_text(json.dumps(c.remoto(rol,self.local)))
            env["LIBRE"]=str(libre)
            def correr(nombre,*args):
                return subprocess.run(["bash",str(R/"operacion"/nombre),*args],env=env,capture_output=True,
                                      text=True,timeout=15,stdin=subprocess.DEVNULL)
            x = correr("preflight_lab.sh","1","176401","69")
            self.assertEqual(x.returncode,esperado,(x.stdout,x.stderr))
            filas = [json.loads(l) for l in x.stdout.splitlines()]
            self.assertEqual(len(filas),19)
            self.assertEqual(filas[-1]["fallos"],esperado)
            salida = self.d/"contadores.txt"
            z = correr("contadores_lab.sh",str(salida))
            self.assertEqual(z.returncode,0)
            self.assertIn("srvdmz_limitados "+("no_verificado" if fallo else "0"),salida.read_text())

if __name__ == "__main__":
    unittest.main()
