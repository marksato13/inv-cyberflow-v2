"""Pruebas sintéticas del contrato de explotación. No requieren red ni credenciales."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

R = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(R/"operacion"))
import c13_operativo as op
import exclusion_v1
import fases_v2
import revisar_criterios as rev
import vigia_v2
from tests.test_revision_c13 import datos

T = 2000000
ID = "V2-C49-TECNICA"
H = "2"*64
V1 = dict(cubierto=True, cambio=False, regla="*@"+exclusion_v1.iso(T-600)+"/"+exclusion_v1.iso(T+184470))
Q = R/"evidencias/bloque4/particionado-cierre-2026-12-11/admision-v10-cuota-20261213/contrato.json"


def artificial(i, t, directo=False):
    x = datos(directo)[0]["datos"]
    x.update(inicio=t, fin=t+2)
    s = x["srvdmz"]
    for r in [x["dc1"]["dc1_nft_lineas"], *(s[k] for k in s if k!="directos"), *s.get("directos",{}).values()]:
        r.update(inicio=t,fin=t+1)
    tr = s["traza"]["valor"]
    tr.update(bytes=1000+50*i,lineas=100+i,nuevas=int(i>0),ultima=t-5,
              prefijo="%064x" % i if i else hashlib.sha256(b"").hexdigest(),sha256="%064x"%(i+1))
    return x


def muestra(serie, fase, t, h=H, directa=False):
    i = len(serie)
    s = dict(id=ID,plan=h,indice=i,modo=op.MODO,fase=fase,datos=artificial(i,t,directa),
             intervalo=[T,T+(183870 if i==0 else 180500)],v1=V1.copy(),
             anterior=op.comun.huella(serie[-1]) if serie else None)
    serie.append(s)
    return s


def acuse(r):
    return dict(estado="compatible",huella=op.comun.huella(r),plan=r["plan"],indice=r["indice"],modo=op.MODO)


class Operacion(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.p=Path(tmp.name)/ID
        self.e=self.p/"registros"
        self.e.mkdir(parents=True)
        self.plan=json.loads(Q.read_bytes())
        self.plan.update(c13=fases_v2.POLITICA_C13,ejecucion=ID,autoriza_captura=True)
        raw=json.dumps(self.plan).encode()
        self.h=hashlib.sha256(raw).hexdigest()
        (self.e/"presupuesto-plan.json").write_bytes(raw)
        (self.e/"presupuesto-plan.sha256").write_text(self.h)
        self.s=[]
        for fase,t in (("inicial",T+10),("efectivo",T+90),("vigia",T+330),("vigia",T+630),("final",T+800)):
            muestra(self.s,fase,t,self.h)

    def test_modo_y_contrato(self):
        self.assertEqual(op.contrato(self.e,ID)[1],self.h)
        for nom, sha in ((ID,H),("otro",self.h)):
            with self.assertRaises(ValueError):op.contrato(self.e,nom,sha)
        for q in (None,dict(self.plan["c13"],max_hueco_s=361),dict(self.plan["c13"],modo="otro")):
            with self.assertRaises(ValueError):fases_v2.contrato(dict(self.plan,c13=q),fases_v2.PROGRAMA)

    def test_periodicidad_larga_sintetica(self):
        for directa in (False,True):
            s=[]
            muestra(s,"inicial",T+10,directa=directa)
            muestra(s,"efectivo",T+90,directa=directa)
            for i in range(589):
                muestra(s,"vigia",T+330+300*i,directa=directa)
            muestra(s,"final",T+176900,directa=directa)
            self.assertEqual(op.validar(s,ID,H,"final",T+176850)["estado"],"compatible")
            del s[270]
            self.assertEqual(op.validar(s,ID,H,"final",T+176850)["estado"],"insuficiente")

    def test_anexo_durante_lectura_no_se_pierde(self):
        from tests.test_revision_c13 import linea
        inicio, fin = 1797183359.8545008, 1797183361.6961434
        t = 1797183361.248309
        reloj = [inicio]
        a, b = linea(1797183341.1407099), linea(t)
        def flujo():
            yield a
            reloj[0] = fin
            yield b
        antiguo = op.fuente.resumir([a,b],None,1000,inicio)
        self.assertEqual(antiguo["invalidas"],1)
        nuevo = op.fuente.resumir(flujo(),None,1000,lambda: reloj[0])
        self.assertEqual((nuevo["lineas"],nuevo["invalidas"],nuevo["ultima"]),(2,0,t))
        self.assertEqual(antiguo["sha256"],nuevo["sha256"])
        self.assertEqual(nuevo["bytes"],len(a+b))

    def test_futura_y_aplicacion_concurrente_siguen_vetadas(self):
        from tests.test_revision_c13 import linea
        for raw in (linea(20.01),linea(19)[:-1],linea(19, True)):
            r=op.fuente.resumir([linea(10),raw],None,8,lambda:20)
            self.assertEqual(r["lineas"],2)
            self.assertEqual(r["invalidas"]+r["aplicaciones"],1)
        tr=self.s[1]["datos"]["srvdmz"]["traza"]
        tr["valor"]["ultima"]=tr["fin"]+0.1
        self.assertIn("1/traza/futura",op.validar(self.s,ID,self.h,"final",T+780)["faltas"])

    def test_sin_rescate_lectura_o_perdida_v1(self):
        self.s[2]["datos"]["srvdmz"]["ruleset"]["rc"]=1
        self.assertEqual(op.validar(self.s,ID,self.h,"final",T+780)["estado"],"insuficiente")
        self.s[2]["v1"]["cubierto"]=False
        r=op.validar(self.s,ID,self.h,"final",T+780)
        self.assertTrue(r["fallos"] and r["faltas"])

    def test_extremo_temporal_y_reglas(self):
        self.assertEqual(op.validar(self.s,ID,self.h,"final",T+796)["estado"],"insuficiente")
        for r in (None,"sin_regla","*@2026-12-01/2027-01-01",V1["regla"].replace("*","perfil")):
            self.assertFalse(op.cubre(r,T,T+200))
        self.s[1]["intervalo"][1]+=3600
        self.assertIn("1/intervalo",op.validar(self.s,ID,self.h,"final",T+780)["faltas"])

    def guardar(self):
        def poner(n,v):
            (self.e/n).write_text(json.dumps(v)+"\n")
        serie=self.s
        (self.e/op.FICHERO).write_text("".join(json.dumps(r)+"\n" for r in serie))
        for i,n in enumerate(("preflight-lab-inicial.jsonl","preflight-lab.jsonl")):
            (self.e/n).write_text("".join(json.dumps(v)+"\n" for v in [
                dict(comprobacion="exclusion_v1",resultado="ok"),dict(comprobacion="c13_operativo",resultado="ok",detalle=acuse(serie[i])),
                dict(preflight="ok",fallos=0)]))
        for i,k in ((0,"inicio"),(-1,"fin")):
            (self.e/("contadores-lab-"+k+".txt")).write_text("c13_operativo "+json.dumps(acuse(serie[i]))+"\n")
        poner("lanzamiento.json",dict(c13=op.MODO,ejecucion=ID,programa_sha256=fases_v2.PROGRAMA,codigo_version=self.plan["candidato"],
              presupuesto_sha256=self.h,planificado=dict(archivador_desde_epoch=T,tope_epoch=T+180500),
              real=dict(primer_paquete_epoch=T+65,ultimo_paquete_epoch=T+770,
                        generador_inicio_epoch=T+325,generador_fin_epoch=T+700)))
        poner("exclusion-v1.json",dict(V1,cubria_antes=True))
        self.sup=[dict(hasta_epoch=r["datos"]["inicio"]-2,c13_operativo=acuse(r)) for r in serie[2:-1]]
        self.ctx=dict(inicio=T+60,fin=T+770)

    def test_cierre_contrasta_ambos_extremos_y_vigia(self):
        self.guardar()
        self.assertTrue(rev.c13(self.p,self.e)["ok"])
        self.assertEqual(op.auditar(self.e,ID,self.ctx,self.sup)["estado"],"compatible")
        self.assertEqual(op.auditar(self.e,ID,self.ctx,self.sup[1:])["estado"],"insuficiente")
        self.sup[1]["hasta_epoch"]-=10
        self.assertIn("cadencia_vigia",op.auditar(self.e,ID,self.ctx,self.sup)["faltas"])
        (self.e/"exclusion-v1.json").write_text(json.dumps(dict(V1,cubria_antes=False,cambio=True)))
        self.assertIsNone(rev.c13(self.p,self.e)["ok"])

    def test_cierre_positivo_y_acuse_ausente(self):
        self.s[2]["datos"]["dc1"]["dc1_nft_lineas"]["valor"]=1
        self.guardar()
        (self.e/"contadores-lab-fin.txt").unlink()
        self.assertIs(rev.c13(self.p,self.e)["ok"],False)

    def test_rechazo_replay_y_truncado(self):
        self.guardar()
        with (self.e/op.FICHERO).open("a") as f:f.write('{"indice":')
        self.assertIsNone(rev.c13(self.p,self.e)["ok"])
        self.s[2]["id"]="otro"
        self.assertIn("2/enlace",op.validar(self.s,ID,self.h,"final",T+780)["faltas"])

    @unittest.skipUnless(sys.platform=="linux","fcntl")
    def test_vigia_real_con_dobles(self):
        for mal in (None,"permiso","positivo"):
            e=self.e
            def falso(cmd):
                if "exclusion_v1.py" in cmd[-1]:return json.dumps(V1)
                if "python3 -IB -c" in cmd[-1]:
                    x=self.s[2]["datos"]
                    if mal=="permiso":raise RuntimeError()
                    if mal=="positivo":x["dc1"]["dc1_nft_lineas"]["valor"]=1
                    return json.dumps(x["srvdmz" if cmd[1]=="srvdmz" else "dc1"])
                return ""
            (e/op.FICHERO).write_text("".join(json.dumps(r)+"\n" for r in self.s[:2]))
            a=SimpleNamespace(registro=str(e/"vigia.jsonl"),ejecucion=ID,contencion_v10=True,v2ctl_remoto="doble")
            v=vigia_v2.Vigia(a,ejecutor=falso,reloj=lambda:T+330)
            v.c13_sha=self.h
            with patch.object(op.time,"time",side_effect=[T+330,T+332]):
                self.assertEqual(v.supervision({}),mal is None)
            self.assertEqual(v.detenido,mal is not None)
            self.assertEqual(len(op.filas(e/op.FICHERO)),3)
            self.assertEqual((e/"invalidaciones.jsonl").exists(),mal=="positivo")

    @unittest.skipUnless(sys.platform=="linux","permisos POSIX")
    def test_v1_atomica_y_solo_lectura(self):
        for i,base in enumerate(("[]",'["*@2001-01-01T00:00:00Z/2001-01-02T00:00:00Z"]')):
            t=self.e/("v1-%d.toml"%i)
            raw=("[reentrenamiento]\nexcluir_ventanas = "+base+"\n").encode()
            t.write_bytes(raw)
            t.chmod(0o640)
            def ejecutar(*a):
                return subprocess.run([sys.executable,"-IB",exclusion_v1.__file__,"--toml",str(t),
                                       "--desde","1000.5","--hasta","2500.1",*a],capture_output=True)
            self.assertEqual(ejecutar("--solo-lectura").returncode,1)
            self.assertEqual(t.read_bytes(),raw)
            r=json.loads(ejecutar().stdout)
            self.assertEqual(Path(r["respaldo"]).read_bytes(),raw)
            self.assertEqual(t.stat().st_mode&0o777,0o640)
            self.assertFalse(json.loads(ejecutar("--solo-lectura").stdout)["cambio"])
            self.assertTrue(op.cubre(r["regla"],1000.5,2500.1))

    def test_lanzador_y_cierre(self):
        l=(R/"operacion/lanzar_v2.sh").read_text(encoding="utf8")
        self.assertLess(l.index("C13_EFECTIVO[@]"),l.index("c13_operativo.py\" puerta"))
        self.assertLess(l.index("c13_operativo.py\" puerta"),l.index("v2ctl.py iniciar"))
        self.assertIn("LECTURA_V1=--solo-lectura",(R/"operacion/cerrar_v2.sh").read_text(encoding="utf8"))

    def test_v1_solapadas_misma_regla_en_los_tres_cortes(self):
        def regla(a,b):
            return "*@"+exclusion_v1.iso(a)+"/"+exclusion_v1.iso(b)
        previa=regla(T-720,T+184350)
        actual=regla(T-600,T+184470)
        for reglas in ([previa,actual],[actual,previa]):
            for a,b in ((T-600,T+184470),(T-600,T+181100),(T-510,T+177500)):
                self.assertEqual(exclusion_v1.cubierto(reglas,a,b),actual)
                self.assertTrue(op.cubre(actual,a,b))
        self.assertIsNone(exclusion_v1.cubierto([previa],T-600,T+184470))
        self.assertIsNone(exclusion_v1.cubierto([actual],T-601,T+177500))

    def test_cambio_de_regla_previa_mantiene_veto(self):
        self.s[1]["v1"]["regla"]="*@"+exclusion_v1.iso(T-1000)+"/"+exclusion_v1.iso(T+181300)
        d=op.validar(self.s,ID,self.h,"final",T+780)
        self.assertIn("1/cambio_v1",d["faltas"])
        self.assertEqual(d["estado"],"insuficiente")

    def test_desempate_y_falta_de_zona(self):
        reglas=["*@"+exclusion_v1.iso(a)+"/"+exclusion_v1.iso(T+180600) for a in (T-100,T-600)]
        self.assertEqual(exclusion_v1.cubierto(reglas,T,T+176400),reglas[1])
        self.assertIsNone(exclusion_v1.cubierto([reglas[0].replace("+00:00","")],T,T+176400))
