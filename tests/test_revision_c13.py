"""Datos inventados exclusivamente para verificar el banco de revisión C13."""
import copy
import hashlib
import io
import json
from pathlib import Path
import shlex
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch, MagicMock

R = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(R/"operacion"))
import banco_c13 as b
import fuente_sombra_c13 as f
import revision_c13 as c
import revisar_criterios as cierre
import vigia_v2 as vg

T = 2000000
P = c.plan(T)
V1 = dict(preflight="ok", cubierto=True, inicio=T, fin=T+310)
M = dict(metainfo=dict(version="1.0", release_name="prueba", json_schema_version=1))
TABLA = dict(table=dict(name="cyberflow_dmz", family="inet"))


def linea(t, aplica=False):
    e = dict(t=t, evento="lectura")
    if aplica:
        e.update(evento="aplicacion", aplicado_en=t)
    return (json.dumps(e)+"\n").encode()


def datos(directa=False):
    serie, previo = [], None
    raw = [linea(3, True)]
    for i, a in enumerate(P["citas"]):
        def rec(v):
            return dict(valor=v, inicio=a, fin=a+0.2, rc=0)
        e = dict(activo=True, aplica_unidad=False, aplica_proceso=False, mismo_espacio=True,
                 timer_inactivo=True, anterior_inactivo=True, arranque=1000, espacio="a"*64, instancia="b"*64)
        raw.append(linea(a-6))
        tr = f.resumir(raw, previo, 1000, a)
        tr.update(estable=True, archivo="c"*64)
        previo = tr
        s = dict(antes=rec(e), despues=rec(e.copy()), traza=rec(tr))
        for k in ("tables", "ruleset"):
            s[k] = rec(f.inventario(json.dumps(dict(nftables=[M, TABLA] if directa else [M])), k))
        if directa:
            s["directos"] = {k: rec(0) for k in ("srvdmz_limitados", "srvdmz_bloqueados", "agente_aplicar")}
        serie.append(c.recibo(P, i, dict(inicio=a, fin=a+1, srvdmz=s, dc1=dict(dc1_nft_lineas=rec(0)))))
    return serie


def resultado(s, p=P):
    return c.evaluar(p, s, "final", completo=True)


def observar(s, carpeta):
    ahora = [0]
    v = vg.VigiaRevisionC13(carpeta, reloj=lambda: ahora[0])
    for i in (1, 2):
        ahora[0] = s[i]["datos"]["inicio"]
        if not v.supervision({}, revision_c13=(P, s[:i+1])):
            break
    return v, b.leer_filas(carpeta)


class Revision(unittest.TestCase):
    def setUp(self):
        t = tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.d = Path(t.name)
        self.s = datos()

    def test_agregador_en_origen(self):
        def orden(argv, **kw):
            if argv[0] == "systemctl":
                prop = "LoadState=loaded\nActiveState=inactive"
                if "timer" in argv[2]:
                    prop += "\nUnitFileState=disabled"
                if "v2" in argv[2]:
                    prop = ("LoadState=loaded\nActiveState=active\nExecStart={ path=/a ; argv[]=/a agente_enforce_v2.py ; }"
                            "\nMainPID=121\nInvocationID="+"1"*32+"\nExecMainStartTimestamp=1000")
            elif argv[0] == "date":
                prop = "1000"
            elif argv[2] == "readlink":
                prop = "red"
            elif argv[2] == "stat":
                prop = "1:1:%d" % len(linea(1500))
            else:
                prop = json.dumps(dict(nftables=[M]))
            return subprocess.CompletedProcess(argv, 0, prop.encode(), b"")
        proc = MagicMock()
        proc.__enter__.return_value = proc
        proc.stdout, proc.stderr = io.BytesIO(linea(1500)), io.BytesIO()
        proc.wait.return_value = 0
        with patch("os.readlink", return_value="red"), patch("subprocess.Popen", return_value=proc), \
             patch.object(Path, "read_bytes", return_value=b"/bin/python3\0/agente_enforce_v2.py\0"):
            x = f.observar(None, orden)
        self.assertTrue(x["antes"]["valor"]["mismo_espacio"])
        self.assertEqual(x["traza"]["valor"]["lineas"], 1)
        self.assertNotIn("lectura", json.dumps(x))
        self.assertNotIn("directos", x)

    def test_dos_fuentes_sin_ceros_inventados(self):
        for directa in (True, False):
            s = datos(directa)
            d = self.d/str(directa)
            d.mkdir()
            v, filas = observar(s, d)
            self.assertFalse(v.detenido)
            self.assertEqual(len(filas), 2)
            self.assertEqual("directos" in s[0]["datos"]["srvdmz"], directa)
            self.assertTrue(cierre.c13_revision(P, s, filas, V1)["ok"])
            self.assertNotIn("aislamiento_v1", filas[0])
            self.assertIsNone(cierre.c13(d, d)["ok"])

    def test_exclusion_independiente(self):
        _, filas = observar(self.s, self.d)
        for ex in (None, {}, dict(V1, inicio=T+1), dict(V1, fin=T+309), dict(V1, preflight="")):
            r = cierre.c13_revision(P, self.s, filas, ex)
            self.assertIsNone(r["ok"])
            self.assertEqual(r["faltas"], ["exclusion_v1"])
        self.assertFalse(cierre.c13_revision(P, self.s, filas, dict(V1, cubierto=False))["ok"])

    def test_inventarios_invalidos(self):
        for x in ([], [M, M], [{}], [{"metainfo":{}}], [M, {"table":{"family":"inet","name":"otra"}}],
                  [M, TABLA, TABLA], [M, {"rule":{}}], [M, {"set":{}}]):
            with self.assertRaises((ValueError, KeyError, TypeError)):
                f.inventario(json.dumps(dict(nftables=x)), "tables")
        for raw in ('{"nftables": [', '{}', '{"nftables": [], "nftables": []}'):
            with self.assertRaises((ValueError, KeyError)):
                f.inventario(raw, "ruleset")

    def test_ausencia_no_es_error_de_lectura(self):
        for i in range(4):
            for k in ("tables", "ruleset", "antes", "despues", "traza"):
                for mal in (dict(rc=1), dict(rc=False), dict(error="aviso"), dict(valor=None), dict(inicio=0)):
                    s = datos()
                    s[i]["datos"]["srvdmz"][k].update(mal)
                    self.assertEqual(resultado(s)["estado"], "insuficiente", (i,k,mal))
            for valor in (None, False, "0", -1, 0.0):
                s = datos()
                s[i]["datos"]["dc1"]["dc1_nft_lineas"]["valor"] = valor
                self.assertEqual(resultado(s)["estado"], "insuficiente")

    def test_directa_no_admite_rescate(self):
        s = datos(True)
        s[1]["datos"]["srvdmz"]["directos"]["srvdmz_limitados"].update(rc=1)
        self.assertEqual(resultado(s)["estado"], "insuficiente")
        s[1]["datos"]["srvdmz"]["directos"]["srvdmz_bloqueados"]["valor"] = 1
        r = resultado(s)
        self.assertTrue(r["fallos"] and r["faltas"])
        self.assertEqual(r["estado"], "fallo")

    def test_inventarios_discordantes_o_fuente_cambiante(self):
        for cambio in (dict(meta="4"*64), dict(objetos=1), dict(fuente="directa")):
            s = datos()
            s[1]["datos"]["srvdmz"]["tables"]["valor"].update(cambio)
            self.assertEqual(resultado(s)["estado"], "insuficiente")
        self.assertEqual(resultado(self.s[:2]+datos(True)[2:])["estado"], "insuficiente")

    def test_agente_espacio_y_temporizador(self):
        for k in ("activo", "mismo_espacio", "anterior_inactivo", "timer_inactivo", "instancia", "espacio"):
            s = datos()
            s[2]["datos"]["srvdmz"]["despues"]["valor"][k] = False
            self.assertEqual(resultado(s)["estado"], "insuficiente")
        for k in ("aplica_unidad", "aplica_proceso"):
            s = datos()
            s[2]["datos"]["srvdmz"]["antes"]["valor"][k] = True
            self.assertEqual(resultado(s)["estado"], "fallo")

    def test_traza_preserva_pasado_y_aplicacion_transitoria(self):
        raw = [linea(9,True), linea(996)]
        base = f.resumir(raw, None, 100, 1000)
        self.assertEqual((base["historicas"],base["aplicaciones"]), (1,0))
        for marca in (997, 90):
            x = f.resumir(raw+[linea(marca,True), linea(999)], base, 100, 1000)
            self.assertEqual(x["aplicaciones"], 1)
        for mala in (b"...", b"{}\n", linea(995), linea(1001), linea(999)[:-1]):
            self.assertTrue(f.resumir(raw+[mala],base,100,1000)["invalidas"])
        mod = f.resumir([linea(8,True),linea(996)], base, 100, 1000)
        self.assertNotEqual(mod["prefijo"], base["sha256"])

    def test_hueco_rotacion_prefijo_extremo(self):
        for mal in (dict(salto=361), dict(prefijo="f"*64), dict(estable=False), dict(archivo="e"*64),
                    dict(nuevas=0), dict(bytes=1), dict(lineas=2), dict(invalidas=1),
                    dict(ultima=T+309), dict(ultima=float("nan")), dict(historicas=0)):
            s = datos()
            s[3]["datos"]["srvdmz"]["traza"]["valor"].update(mal)
            self.assertEqual(resultado(s)["estado"], "insuficiente", mal)

    def test_precedencia_y_parada(self):
        self.s[1]["datos"]["srvdmz"]["traza"]["valor"]["aplicaciones"] = 1
        self.s[1]["datos"]["dc1"] = {}
        v, filas = observar(self.s, self.d)
        self.assertTrue(v.detenido)
        self.assertEqual(len(filas),1)
        self.assertTrue((self.d/"invalidaciones.jsonl").exists())
        self.assertIn("c13_fallo", (self.d/"vigia-revision.jsonl").read_text())
        r = cierre.c13_revision(P, self.s[:2], filas)
        self.assertIs(r["ok"], False)
        self.assertTrue(r["faltas"] and r["fallos"])

    def test_insuficiencia_sin_imputar_contaminacion(self):
        del self.s[1]["datos"]["srvdmz"]["tables"]
        v, filas = observar(self.s, self.d)
        self.assertTrue(v.detenido)
        self.assertFalse((self.d/"invalidaciones.jsonl").exists())
        self.assertIn("c13_insuficiente", (self.d/"vigia-revision.jsonl").read_text())

    def test_vigia_operativo_no_admite_revision(self):
        with self.assertRaises(ValueError):
            vg.Vigia(None).supervision({}, revision_c13=(P, self.s[:2]))

    def test_cobertura_orden_identidad_y_replay(self):
        for s in (self.s[1:], self.s[:-1], self.s+[self.s[3]], self.s[::-1], [], None):
            self.assertEqual(resultado(s)["estado"], "insuficiente")
        for k, v in (("plan",""), ("modo","estricto"), ("fase","final"), ("indice",True)):
            s = datos()
            s[1][k] = v
            self.assertEqual(resultado(s)["estado"], "insuficiente")
        self.assertEqual(resultado(self.s, dict(P, fin=T+299))["estado"], "insuficiente")
        for mal in (dict(inicio=T+5), dict(fin=T+23), dict(fin=T), dict(inicio=float("nan"))):
            s = datos()
            s[1]["datos"].update(mal)
            self.assertEqual(resultado(s)["estado"], "insuficiente")

    def test_perdida_y_alteracion_supervision(self):
        _, filas = observar(self.s, self.d)
        edit = copy.deepcopy(filas)
        edit[0]["revision_c13"]["decision"]["estado"] = "otro"
        for x in (filas[:1], filas[::-1], filas*2, None, edit, [None,None],
                  [dict(filas[0],hasta_epoch=T+361),filas[1]]):
            self.assertIsNone(cierre.c13_revision(P,self.s,x,V1)["ok"])

    def test_ssh_caido_y_compilacion_de_ambas_lecturas(self):
        def doble(argv):
            compile(shlex.split(argv[-1])[-1], "remoto", "exec")
            if argv[1] == "srvdmz":
                raise subprocess.TimeoutExpired("ssh", 20)
            return json.dumps(self.s[0]["datos"]["dc1"])
        x = f.adquirir(None, doble)
        self.assertEqual(x["srvdmz"], dict(error="TimeoutExpired"))
        self.assertEqual(x["dc1"]["dc1_nft_lineas"]["valor"], 0)

    @unittest.skipUnless(sys.platform == "linux", "bash y reloj simulado")
    def test_cadena_linux_y_veto_en_cada_fase(self):
        for corte in (None, 0, 1, 2, 3):
            s = datos()
            if corte is not None:
                s[corte]["datos"]["dc1"]["dc1_nft_lineas"]["valor"] = 2
            reloj = [T-40]
            def dormir(seg):
                reloj[0] += seg
            def adquirir(previo):
                j = P["citas"].index(reloj[0])
                reloj[0] += 1
                return s[j]["datos"]
            r = b.ejecutar(self.d/str(corte), P, adquirir, lambda: reloj[0], dormir)
            self.assertEqual(r["compatible"], corte is None, r["incidencia"])
            self.assertEqual(len(r["serie"]), 4 if corte is None else corte+1)
            if corte is not None:
                self.assertIs(r["cierre"]["ok"], False)
            else:
                self.assertIsNone(r["cierre"]["ok"])
                self.assertEqual(r["controles"][-1]["rc"], 0)

    @unittest.skipUnless(sys.platform == "linux", "bash")
    def test_rc_dos_en_extremos_sin_dc1(self):
        for i in (0,3):
            s = datos()[:i+1]
            s[i]["datos"]["dc1"] = {}
            self.assertEqual(b.extremo(P, s, c.FASES[i])["rc"], 2)


if __name__ == "__main__":
    unittest.main()
