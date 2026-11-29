"""Casos sintéticos de 49 h para la lógica; nunca son datos de investigación."""
from __future__ import annotations

import datetime as dt
import hashlib
import json
import sys
import tempfile
import unittest
from contextlib import ExitStack
from pathlib import Path
from unittest.mock import patch

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "operacion"))
import criterios_prolongados as cp  # noqa: E402
import revisar_criterios as rc  # noqa: E402
import estado_global as eg  # noqa: E402

ID = "V2-TECNICO-49H"
T0 = 1800000000
DUR = 49 * 3600


def utc(t):
    return dt.datetime.fromtimestamp(t, dt.timezone.utc).isoformat()


def guardar(p, obj):
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(obj, ensure_ascii=False), encoding="utf-8")


def lineas(p, filas):
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text("".join(json.dumps(x, ensure_ascii=False) + "\n" for x in filas), encoding="utf-8")


class Prolongados(unittest.TestCase):
    def setUp(self):
        t = tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        raiz = Path(t.name)
        self.P = raiz / "pruebas" / ID
        self.E = self.P / "registros"
        self.G = self.P / "generador" / ID
        self.CAP = raiz / "capturas" / ID
        self.txs, cob = [], []
        bloques = []
        for i in range(14):
            bid = "J%d-B%d" % (i // 2 + 1, i % 2 + 1)
            bloques.append({"id": bid, "inicio_s": i * 12600, "fin_s": (i + 1) * 12600})
            for perfil in sorted(cp.PERFILES):
                for extremo, segundo in (("inicio", 300), ("fin", 12300)):
                    tid = "%s-%s-%s-%s" % (ID, bid, perfil, extremo)
                    self.txs.append({"transaccion_id": tid, "bloque_id": bid, "perfil": perfil,
                                     "clase": "ok", "inicio_utc": utc(T0 + i * 12600 + segundo)})
                    cob.append({"transaccion_id": tid, "protocolo": "dns", "peticion": True,
                                "respuesta": True, "fraccion": None})
        guardar(self.G / "programa.json", {"duracion_s": DUR, "bloques": bloques})
        guardar(self.E / "lanzamiento.json", {"duracion_s": DUR, "tipo_ejecucion": "captura_definitiva",
                                             "real": {"generador_inicio_epoch": T0,
                                                      "generador_fin_epoch": T0 + DUR}})
        guardar(self.P / "cobertura" / "cobertura.json", {"por_transaccion": cob})
        lineas(self.G / "transacciones-tecnicas.jsonl", self.txs)
        eve = b'{"event_type":"flow"}\n'
        ev = self.CAP / "eve" / ("eve-%s.json" % ID)
        ev.parent.mkdir(parents=True)
        ev.write_bytes(eve)
        inicio, fin = T0 - 120, T0 + DUR + 120
        guardar(self.CAP / "manifiesto.json",
                {"ejecucion": ID, "inicio": utc(inicio), "fin": utc(fin),
                 "eve_bytes": len(eve), "pcap_bytes": 0, "eve_sha256": hashlib.sha256(eve).hexdigest(),
                 "eve_completo": True, "eve_huecos": 0, "eve_corruptas": 0})
        guardar(self.P / "extraccion" / "resumen.json",
                {"ejecucion": ID, "orden_eve": {"tardios_descartados": 0}})
        self.sup = [{"hasta_epoch": t, "desde_epoch": t - 300,
                     "output_drops": 10, "kernel_drops": 0, "kernel_drops_estado": "presente",
                     "suricata_uptime_s": t - inicio + 100, "stats_antiguedad_s": 2,
                     "eve_huecos": 0, "pcap_huecos": 0, "libre_gb": 50,
                     "aislamiento_v1": {k: 0 for k in
                         ("srvdmz_limitados", "srvdmz_bloqueados", "agente_aplicar", "dc1_nft_lineas")}}
                    for t in range(inicio, fin + 1, 300)]
        lineas(self.E / "supervision.jsonl", self.sup)
        self.vol = [{"minuto_epoch": t, "pcap_bytes": 0, "eve_bytes": len(eve) if t == inicio else 0}
                    for t in range(inicio, fin + 1, 60)]
        lineas(self.CAP / "volumen.jsonl", self.vol)

    def evaluar(self):
        return cp.evaluar(self.P, self.E, self.G, self.CAP, self.txs, rc.cargar, rc.jsonl)

    def ver(self, clave):
        d = self.evaluar()[clave]
        return rc.criterio(d["comprobaciones"], d["falta"])["ok"], d

    def integrado(self):
        guardar(self.P / "criterios.json", {k: {"ok": None if k in
                ("C7", "C9", "C11", "C12", "C13") else True}
                for k in [f"C{i}" for i in range(1, 14)] + ["C11b"]})
        with ExitStack() as parches:
            for nombre in ("c7", "c9", "c11", "c12", "c13"):
                parches.enter_context(patch.object(rc, nombre, return_value=rc.criterio([rc.c("base", True)])))
            rev = rc.revisar(self.P, self.CAP)
        guardar(self.P / "criterios-revisados.json", rev)
        return rev, eg.evaluar(ID, self.P, self.E, self.CAP)

    def test_completa_cinco_criterios(self):
        for clave in ("C7", "C9", "C11", "C12", "C13"):
            with self.subTest(clave=clave):
                ok, d = self.ver(clave)
                self.assertIs(ok, True, d)
                self.assertFalse(d["falta"])

    def test_corta_no_certifica_49h_aunque_los_registros_parezcan_completos(self):
        guardar(self.G / "programa.json", {"duracion_s": 1440, "bloques": []})
        guardar(self.E / "lanzamiento.json", {"duracion_s": 1440, "tipo_ejecucion": "verificacion_dirigida"})
        self.assertIsNone(self.evaluar())

    def test_ausencia_y_parcialidad_no_aprueban(self):
        (self.E / "supervision.jsonl").unlink()
        for clave in ("C9", "C12", "C13"):
            self.assertIsNone(self.ver(clave)[0])
        lineas(self.E / "supervision.jsonl", self.sup[:10] + self.sup[12:])
        for clave in ("C9", "C12", "C13"):
            self.assertIsNone(self.ver(clave)[0])
        (self.P / "cobertura" / "cobertura.json").unlink()
        (self.P / "extraccion" / "resumen.json").unlink()
        (self.CAP / "volumen.jsonl").unlink()
        for clave in ("C7", "C11", "C12"):
            self.assertIsNone(self.ver(clave)[0])

    def test_c12_supervision_sin_tiempo_ni_espacio_no_aprueba(self):
        lineas(self.E / "supervision.jsonl", [{"tipo": "supervision"}])
        man = rc.cargar(self.CAP / "manifiesto.json")
        man["estado"] = "completa"
        guardar(self.CAP / "manifiesto.json", man)
        ok, d = self.ver("C12")
        self.assertIsNone(ok, d)
        self.assertTrue(any("cobertura temporal" in x for x in d["falta"]), d["falta"])
        self.assertTrue(any("espacio medido" in x for x in d["falta"]), d["falta"])
        rev, global_ = self.integrado()
        self.assertIsNone(rev["criterios"]["C12"]["ok"])
        self.assertTrue(rev["criterios"]["C12"]["requiere_duracion_prolongada"])
        self.assertIn("falta:prolongada:C12", global_["motivos"])
        self.assertNotIn("criterio:C12", global_["motivos"])
        self.assertEqual(global_["global"], "indeterminada")

    def test_c9_aumento_tras_lectura_ausente_en_cada_contador(self):
        for campo, inicial in (("kernel_drops", 0), ("output_drops", 10),
                               ("eve_huecos", 0), ("pcap_huecos", 0)):
            with self.subTest(campo=campo):
                filas = [dict(r) for r in self.sup]
                filas[1][campo] = None
                if campo == "kernel_drops":
                    filas[1]["kernel_drops_estado"] = "ausente"
                for r in filas[2:]:
                    r[campo] = inicial + 3
                lineas(self.E / "supervision.jsonl", filas)
                ok, d = self.ver("C9")
                self.assertIs(ok, False, d)
                self.assertTrue(any(c["ok"] is False and campo in c["que"]
                                    for c in d["comprobaciones"]), d)
                self.assertTrue(any(campo in x for x in d["falta"]), d["falta"])
                rev, global_ = self.integrado()
                self.assertIs(rev["criterios"]["C9"]["ok"], False)
                self.assertIn("criterio:C9", global_["motivos"])
                self.assertIn("falta:prolongada:C9", global_["motivos"])
                self.assertEqual(global_["global"], "no_aprobada")

    def test_c9_cambio_que_cruza_inicio_no_se_atribuye_al_intervalo(self):
        filas = [dict(self.sup[0], hasta_epoch=self.sup[0]["hasta_epoch"] - 60,
                      desde_epoch=self.sup[0]["desde_epoch"] - 60,
                      suricata_uptime_s=self.sup[0]["suricata_uptime_s"] - 60,
                      kernel_drops=0)]
        filas += [dict(r, kernel_drops=3) for r in self.sup]
        lineas(self.E / "supervision.jsonl", filas)
        ok, d = self.ver("C9")
        self.assertIsNone(ok, d)
        self.assertFalse(any(c["ok"] is False and "kernel_drops" in c["que"]
                             for c in d["comprobaciones"]), d)
        despues = dict(self.sup[-1], hasta_epoch=self.sup[-1]["hasta_epoch"] + 300,
                       desde_epoch=self.sup[-1]["desde_epoch"] + 300,
                       suricata_uptime_s=self.sup[-1]["suricata_uptime_s"] + 300,
                       kernel_drops=3)
        lineas(self.E / "supervision.jsonl", self.sup + [despues])
        ok, d = self.ver("C9")
        self.assertIsNone(ok, d)
        self.assertFalse(any(c["ok"] is False and "kernel_drops" in c["que"]
                             for c in d["comprobaciones"]), d)

    def test_c9_reinicio_tras_lectura_ausente_conserva_fallo_y_falta(self):
        filas = [dict(r) for r in self.sup]
        filas[1]["kernel_drops"] = None
        filas[1]["kernel_drops_estado"] = "ausente"
        filas[1]["suricata_uptime_s"] = None
        for r in filas[2:]:
            r["suricata_uptime_s"] -= 100
        lineas(self.E / "supervision.jsonl", filas)
        ok, d = self.ver("C9")
        self.assertIs(ok, False, d)
        self.assertTrue(any(c["ok"] is False and "uptime" in c["que"]
                            for c in d["comprobaciones"]), d)
        self.assertTrue(any("kernel_drops" in x for x in d["falta"]), d["falta"])

    def test_rotacion_inesperada_recuperada_y_perdida(self):
        ruta = self.CAP / "eve" / "huecos.jsonl"
        lineas(ruta, [{"tipo": "copytruncate_recuperado", "bytes_perdidos_estimados": 0,
                        "lineas_perdidas_estimadas": 0}])
        self.assertIs(self.ver("C11")[0], True)
        lineas(ruta, [{"tipo": "copytruncate_irrecuperable", "bytes_perdidos_estimados": 10,
                        "lineas_perdidas_estimadas": 1}])
        self.assertIs(self.ver("C11")[0], False)

    def test_programa_parcial_mal_formado_no_lanza_excepcion(self):
        programa = rc.cargar(self.G / "programa.json")
        programa["bloques"][4] = None
        guardar(self.G / "programa.json", programa)
        ok, d = self.ver("C7")
        self.assertIs(ok, False)
        self.assertTrue(d["falta"])

    def test_fallo_demostrado_prevalece_aunque_falte_otra_evidencia(self):
        # C7: un perfil ausente y otra transacción con respuesta no vista.
        cob = rc.cargar(self.P / "cobertura" / "cobertura.json")
        cob["por_transaccion"][1]["respuesta"] = False
        guardar(self.P / "cobertura" / "cobertura.json", cob)
        self.txs = self.txs[1:]
        self.assertIs(self.ver("C7")[0], False)
        # C9: aumento real y después una muestra sin contador.
        self.sup[1]["kernel_drops"] = 1
        self.sup[-1]["kernel_drops"] = None
        lineas(self.E / "supervision.jsonl", self.sup)
        self.assertIs(self.ver("C9")[0], False)
        # C11: hueco comprobado y resumen ausente.
        man = rc.cargar(self.CAP / "manifiesto.json")
        man["eve_huecos"] = 1
        guardar(self.CAP / "manifiesto.json", man)
        (self.P / "extraccion" / "resumen.json").unlink()
        self.assertIs(self.ver("C11")[0], False)
        # C12: espacio bajo la reserva y un minuto ausente.
        self.sup[2]["libre_gb"] = 3
        lineas(self.E / "supervision.jsonl", self.sup)
        lineas(self.CAP / "volumen.jsonl", self.vol[:10] + self.vol[11:])
        self.assertIs(self.ver("C12")[0], False)
        # C13: una activación y otra lectura parcial.
        self.sup[3]["aislamiento_v1"]["agente_aplicar"] = 1
        del self.sup[4]["aislamiento_v1"]["dc1_nft_lineas"]
        lineas(self.E / "supervision.jsonl", self.sup)
        self.assertIs(self.ver("C13")[0], False)

    def test_global_fallo_y_falta_longitudinal(self):
        # Aísla el efecto de la revisión prolongada sobre el dictamen; el resto de fuentes del
        # global en esta carpeta técnica son deliberadamente insuficientes.
        crit = {k: {"ok": True} for k in [f"C{i}" for i in range(1, 14)] + ["C11b"]}
        for k in ("C7", "C9", "C11", "C12", "C13"):
            crit[k] = {"ok": None}
        guardar(self.P / "criterios.json", crit)
        with patch.object(rc, "c7", return_value=rc.criterio([rc.c("base", True)])), \
             patch.object(rc, "c9", return_value=rc.criterio([rc.c("base", True)])), \
             patch.object(rc, "c11", return_value=rc.criterio([rc.c("base", True)])), \
             patch.object(rc, "c12", return_value=rc.criterio([rc.c("base", True)])), \
             patch.object(rc, "c13", return_value=rc.criterio([rc.c("base", True)])):
            rev = rc.revisar(self.P, self.CAP)
        self.assertTrue(all(rev["criterios"][k]["ok"] is True and not rev["criterios"][k]["requiere_duracion_prolongada"]
                            for k in ("C7", "C9", "C11", "C12", "C13")),
                        {k: (rev["criterios"][k]["ok"], rev["criterios"][k]["falta_evidencia"])
                         for k in ("C7", "C9", "C11", "C12", "C13")})
        guardar(self.P / "criterios-revisados.json", rev)
        global_ok = eg.evaluar(ID, self.P, self.E, self.CAP)
        self.assertFalse(any("prolongada:" in m for m in global_ok["motivos"]))
        self.sup[1]["kernel_drops"] = 1
        self.sup[-1]["kernel_drops"] = None
        lineas(self.E / "supervision.jsonl", self.sup)
        with patch.object(rc, "c7", return_value=rc.criterio([rc.c("base", True)])), \
             patch.object(rc, "c9", return_value=rc.criterio([rc.c("base", True)])), \
             patch.object(rc, "c11", return_value=rc.criterio([rc.c("base", True)])), \
             patch.object(rc, "c12", return_value=rc.criterio([rc.c("base", True)])), \
             patch.object(rc, "c13", return_value=rc.criterio([rc.c("base", True)])):
            rev = rc.revisar(self.P, self.CAP)
        guardar(self.P / "criterios-revisados.json", rev)
        g = eg.evaluar(ID, self.P, self.E, self.CAP)
        self.assertIn("criterio:C9", g["motivos"])
        self.assertIn("falta:prolongada:C9", g["motivos"])
        self.assertEqual(g["global"], "no_aprobada")


if __name__ == "__main__":
    unittest.main()
