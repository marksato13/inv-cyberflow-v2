"""C10 decide con pares DNS de la ejecución; el hallazgo histórico no es un pendiente automático."""
import datetime as dt
import json
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "operacion"))
import revisar_criterios as rc
import estado_global as eg


def utc(epoch):
    return dt.datetime.fromtimestamp(epoch, dt.timezone.utc).isoformat().replace("+00:00", "Z")


def desfase_y_bloque_insuficiente(P):
    """B01 supera 5 ms; B02 carece de pares. Los demás bloques siguen comprobados."""
    ruta = P / "calidad-contraste-dns.json"
    dato = json.loads(ruta.read_text(encoding="utf-8"))
    for fila in dato["por_transaccion"][40:80]:
        fila["instantes"]["dc1_consulta"] -= .004
        fila["instantes"]["dc1_respuesta"] -= .004
    dato["por_transaccion"] = dato["por_transaccion"][:80] + dato["por_transaccion"][120:]
    ruta.write_text(json.dumps(dato), encoding="utf-8")


class C10Vigente(unittest.TestCase):
    def escenario(self, largo=False):
        temporal = tempfile.TemporaryDirectory()
        self.addCleanup(temporal.cleanup)
        base = Path(temporal.name)
        P, CAP = base / "pruebas" / "V2-X", base / "capturas" / "V2-X"
        E, G = P / "registros", P / "generador" / "V2-X"
        for carpeta in (E, G, CAP, P / "cobertura"):
            carpeta.mkdir(parents=True)
        duracion = 176400 if largo else 1000
        t0 = 1200
        (CAP / "manifiesto.json").write_text(json.dumps(
            {"ejecucion": "V2-X", "inicio": utc(1000), "fin": utc(t0 + duracion + 120)}))
        (E / "lanzamiento.json").write_text(json.dumps(
            {"duracion_s": duracion, "real": {"generador_inicio_epoch": t0}}))
        (E / "preflight-lab.jsonl").write_text("".join(json.dumps(
            {"comprobacion": "ntp_" + h, "resultado": "ok"}) + "\n"
            for h in ("sensor1", "clientes", "srvdmz", "dc1")))
        for h in ("sensor1", "srvdmz", "10.10.10.20"):
            (E / ("relojes-fin-%s.txt" % h)).write_text("NTPSynchronized=yes\n")
        (G / "manifiesto-fin.json").write_text(json.dumps(
            {"entorno_fin": {"ntp_sincronizado": "yes"}}))
        bloques = ([{"id": "B%02d" % i, "inicio_s": i * 12600, "fin_s": (i + 1) * 12600}
                    for i in range(14)] if largo else [])
        (G / "programa.json").write_text(json.dumps({"bloques": bloques, "duracion_s": duracion}))
        filas = []
        for b in (bloques if largo else [{"inicio_s": 0, "fin_s": 1000}]):
            for i in range(40):
                t = t0 + b["inicio_s"] + (b["fin_s"] - b["inicio_s"]) * (.1 + .8 * i / 39)
                filas.append({"ejecucion_id": "V2-X", "estado": "comprobado",
                              "instantes": {"dc1_consulta": t - .004,
                                            "sensor1_consulta_primera": t,
                                            "dc1_respuesta": t + .496,
                                            "sensor1_respuesta_primera": t + .5}})
        (P / "calidad-contraste-dns.json").write_text(json.dumps(
            {"parametros": {"pcap_dc1": True, "registro_v1": False},
             "por_transaccion": filas}))
        (P / "cobertura" / "cobertura.json").write_text(json.dumps(
            {"por_transaccion": [{"desfase_aparente_s": .001} for _ in filas]}))
        return P, E, G, CAP

    def test_suficiente_resuelve_y_sin_otra_comprobacion(self):
        P, E, G, CAP = self.escenario()
        r = rc.c10(P, E, G, CAP)
        self.assertIs(r["ok"], True)
        self.assertEqual(r["pendiente_otra_comprobacion"], [])
        self.assertEqual(r["falta_evidencia"], [])
        self.assertEqual(next(x for x in r["comprobaciones"] if x["que"].startswith("DC1"))["valor"]["transacciones"], 40)

    def test_falta_escasez_y_otro_id_quedan_indeterminados(self):
        for cambio in ("ausente", "pocos", "otro_id"):
            with self.subTest(cambio=cambio):
                P, E, G, CAP = self.escenario()
                ruta = P / "calidad-contraste-dns.json"
                if cambio == "ausente":
                    ruta.unlink()
                else:
                    dato = json.loads(ruta.read_text())
                    if cambio == "pocos":
                        dato["por_transaccion"] = dato["por_transaccion"][:5]
                    else:
                        dato["por_transaccion"][0]["ejecucion_id"] = "OTRA"
                    ruta.write_text(json.dumps(dato))
                r = rc.c10(P, E, G, CAP)
                self.assertIsNone(r["ok"])
                self.assertTrue(any("DC1-Sensor1" in x for x in r["falta_evidencia"]))

    def test_desfase_demostrado_superior_a_cinco_ms_falla(self):
        P, E, G, CAP = self.escenario()
        ruta = P / "calidad-contraste-dns.json"
        dato = json.loads(ruta.read_text())
        for r in dato["por_transaccion"]:
            r["instantes"]["dc1_consulta"] -= .004
            r["instantes"]["dc1_respuesta"] -= .004
        ruta.write_text(json.dumps(dato))
        self.assertIs(rc.c10(P, E, G, CAP)["ok"], False)

    def test_captura_larga_exige_cada_bloque_y_resuelve_deriva(self):
        P, E, G, CAP = self.escenario(largo=True)
        r = rc.c10(P, E, G, CAP)
        self.assertIs(r["ok"], True)
        self.assertEqual(r["requiere_duracion_prolongada"], [])
        ruta = P / "calidad-contraste-dns.json"
        dato = json.loads(ruta.read_text())
        dato["por_transaccion"] = dato["por_transaccion"][:40] + dato["por_transaccion"][80:]
        ruta.write_text(json.dumps(dato))
        r = rc.c10(P, E, G, CAP)
        self.assertIsNone(r["ok"])
        self.assertTrue(any("B01" in x for x in r["falta_evidencia"]))

    def test_captura_larga_no_se_convierte_en_corta_por_lanzamiento_erroneo(self):
        P, E, G, CAP = self.escenario(largo=True)
        (E / "lanzamiento.json").write_text(json.dumps(
            {"duracion_s": 1000, "real": {"generador_inicio_epoch": 1200}}))
        dato = json.loads((P / "calidad-contraste-dns.json").read_text())
        dato["por_transaccion"] = dato["por_transaccion"][:40]
        (P / "calidad-contraste-dns.json").write_text(json.dumps(dato))
        self.assertIsNone(rc.c10(P, E, G, CAP)["ok"])

    def test_captura_larga_con_bloque_fuera_de_umbral_falla(self):
        P, E, G, CAP = self.escenario(largo=True)
        ruta = P / "calidad-contraste-dns.json"
        dato = json.loads(ruta.read_text())
        for fila in dato["por_transaccion"][40:80]:
            fila["instantes"]["dc1_consulta"] -= .004
            fila["instantes"]["dc1_respuesta"] -= .004
        ruta.write_text(json.dumps(dato))
        r = rc.c10(P, E, G, CAP)
        self.assertIs(r["ok"], False)
        self.assertFalse(next(c for c in r["comprobaciones"] if "bloque B01" in c["que"])["ok"])

    def test_bloque_fuera_de_umbral_y_otro_insuficiente_conserva_ambos(self):
        P, E, G, CAP = self.escenario(largo=True)
        desfase_y_bloque_insuficiente(P)
        r = rc.c10(P, E, G, CAP)
        self.assertIs(r["ok"], False)
        self.assertFalse(next(c for c in r["comprobaciones"] if "bloque B01" in c["que"])["ok"])
        self.assertTrue(any("B02" in x for x in r["falta_evidencia"]))


VD4 = "V2-VD4-20261126T141333Z"
FUENTE = RAIZ / "evidencias" / "bloque1" / "entradas-r4" / VD4
COMP = RAIZ / "evidencias" / "bloque1"


class DictamenGlobalC10(unittest.TestCase):
    def evaluar(self, cambio, tipo=None):
        temporal = tempfile.TemporaryDirectory()
        self.addCleanup(temporal.cleanup)
        raiz = Path(temporal.name)
        P, CAP = raiz / VD4, raiz / "capturas" / VD4
        shutil.copytree(FUENTE / "pruebas" / VD4, P)
        shutil.copytree(FUENTE / "capturas" / VD4, CAP)
        for complemento in (COMP / "suricata-r5" / VD4, COMP / "suricata-r6" / VD4):
            if (complemento / "pruebas" / VD4).is_dir():
                shutil.copytree(complemento / "pruebas" / VD4, P, dirs_exist_ok=True)
            if (complemento / "capturas" / VD4).is_dir():
                shutil.copytree(complemento / "capturas" / VD4, CAP, dirs_exist_ok=True)
        ruta = P / "calidad-contraste-dns.json"
        if tipo:
            lanzamiento = P / "registros" / "lanzamiento.json"
            datos = json.loads(lanzamiento.read_text(encoding="utf-8"))
            datos["tipo_ejecucion"] = tipo
            lanzamiento.write_text(json.dumps(datos), encoding="utf-8")
        if cambio:
            dato = json.loads(ruta.read_text(encoding="utf-8"))
            if cambio == "desfase":
                for fila in dato["por_transaccion"]:
                    for clave in ("dc1_consulta", "dc1_respuesta"):
                        fila["instantes"][clave] -= .010
            elif cambio == "insuficiente":
                dato["por_transaccion"] = dato["por_transaccion"][:5]
            ruta.write_text(json.dumps(dato), encoding="utf-8")
        rev = rc.revisar(P, CAP)
        (P / "criterios-revisados.json").write_text(json.dumps(rev), encoding="utf-8")
        global_ = eg.evaluar(VD4, P, P / "registros", CAP)
        return rev["criterios"]["C10"], global_

    def test_medicion_vd4_satisfactoria_mantiene_aprobada(self):
        c10, g = self.evaluar(None)
        self.assertIs(c10["ok"], True)
        self.assertEqual(g["global"], "aprobada")
        self.assertNotIn("C10", g["pendientes_otra_comprobacion"])

    def test_desfase_de_vd4_modificado_falla_en_dictamen(self):
        c10, g = self.evaluar("desfase")
        self.assertIs(c10["ok"], False)
        self.assertEqual(g["global"], "no_aprobada")
        self.assertIn("criterio:C10", g["motivos"])

    def test_muestra_insuficiente_indetermina_dictamen(self):
        c10, g = self.evaluar("insuficiente")
        self.assertIsNone(c10["ok"])
        self.assertEqual(g["global"], "indeterminada")
        self.assertIn("falta:criterio:C10", g["motivos"])

    def test_piloto_final_no_hereda_el_pendiente_historico_de_c10(self):
        c10, g = self.evaluar(None, tipo="piloto_final")
        self.assertIs(c10["ok"], True)
        self.assertNotIn("C10", g["pendientes_otra_comprobacion"])
        self.assertNotIn("falta:otra:C10", g["motivos"])

    def test_dictamen_global_prioriza_bloque_fallido_con_otro_insuficiente(self):
        P, E, G, CAP = C10Vigente.escenario(self, largo=True)
        desfase_y_bloque_insuficiente(P)
        c10 = rc.c10(P, E, G, CAP)
        self.assertIs(c10["ok"], False)
        self.assertTrue(any("B02" in x for x in c10["falta_evidencia"]))

        # Inserta el C10 de 49 h en el resto de un dictamen íntegro ya publicado.
        # Así se prueba la precedencia del estado global sin inventar otros resultados.
        temporal = tempfile.TemporaryDirectory()
        self.addCleanup(temporal.cleanup)
        base = Path(temporal.name)
        P4, CAP4 = base / VD4, base / "capturas" / VD4
        shutil.copytree(FUENTE / "pruebas" / VD4, P4)
        shutil.copytree(FUENTE / "capturas" / VD4, CAP4)
        for complemento in (COMP / "suricata-r5" / VD4, COMP / "suricata-r6" / VD4):
            if (complemento / "pruebas" / VD4).is_dir():
                shutil.copytree(complemento / "pruebas" / VD4, P4, dirs_exist_ok=True)
            if (complemento / "capturas" / VD4).is_dir():
                shutil.copytree(complemento / "capturas" / VD4, CAP4, dirs_exist_ok=True)
        rev = rc.revisar(P4, CAP4)
        (P4 / "criterios-revisados.json").write_text(json.dumps(rev), encoding="utf-8")
        self.assertEqual(eg.evaluar(VD4, P4, P4 / "registros", CAP4)["global"], "aprobada")
        rev["criterios"]["C10"] = c10
        (P4 / "criterios-revisados.json").write_text(json.dumps(rev), encoding="utf-8")
        g = eg.evaluar(VD4, P4, P4 / "registros", CAP4)
        self.assertEqual(g["global"], "no_aprobada")
        self.assertIn("criterio:C10", g["motivos"])


if __name__ == "__main__":
    unittest.main()
