"""La regla futura se prueba con datos artificiales, sin sondas ni tráfico V2."""
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "operacion"))
import regla_temporal_prospectiva as regla  # noqa: E402
import construir_atribucion_c10 as construir  # noqa: E402
import preparar_continuidad_atribucion_c10 as preparar_continuidad  # noqa: E402
import crear_manifiesto_anclas_c10 as manifiesto_anclas  # noqa: E402


def tanda(total=.30):
    bruto = {"referencia": "10.10.60.1", "muestras": [
        {"stratum": 2, "refid_hex": "a1"} for _ in range(8)]}
    dc = {"referencia": "10.10.10.1", "muestras": [
        {"stratum": 2, "refid_hex": "a1"} for _ in range(8)]}
    auditoria = {"estado_tanda": "no_pasa", "sensor1": {"continua": True,
        "validas": 8, "total": 8}, "dc1": {"continua": True, "validas": 8, "total": 8},
        "comparacion": {"modo": "vip_mismo_reloj", "referencia": "10.10.60.1",
          "referencia_dc1": "10.10.10.1", "identidad_vips": {"estado": "valido"},
          "continuidad_relojes_comprobada": True, "intervalo_sin_deriva_ms": [-.2, .3],
          "incertidumbre_total_ms": total,
          "incertidumbre_red_minima_ms": total - .001,
          "incertidumbre_separacion_temporal_ms": .001,
          "deriva_relativa_max_ppm": 2000, "pares": 8,
          "par_elegido": {"separacion_s": .001}, "estado": "no_viable"}}
    return auditoria, bruto, dc


class ReglaProspectiva(unittest.TestCase):
    def test_025_historico_no_bloquea_comparacion_prospectiva(self):
        a, s, d = tanda()
        r = regla.evaluar_tanda(a, s, d)
        self.assertEqual(r["estado"], "apta_para_diagnostico")
        self.assertEqual(r["estado_puerta_025_original"], "no_pasa")
        self.assertEqual(r["incertidumbre_total_ms"], .30)

    def test_fallo_prevalece_y_ausencia_no_aprueba(self):
        a, s, d = tanda()
        a["comparacion"]["identidad_vips"]["estado"] = "fallo"
        d["muestras"].pop()
        r = regla.evaluar_tanda(a, s, d)
        self.assertEqual(r["estado"], "fallo")
        self.assertTrue(r["fallos"] and r["insuficiencias"])
        a, s, d = tanda()
        a["comparacion"].pop("intervalo_sin_deriva_ms")
        self.assertEqual(regla.evaluar_tanda(a, s, d)["estado"], "indeterminado")
        a, s, d = tanda()
        a["comparacion"]["incertidumbre_total_ms"] = .2
        self.assertEqual(regla.evaluar_tanda(a, s, d)["estado"], "indeterminado")

    def test_tres_tandas_y_eventos_estructurados(self):
        tandas = []
        for t in (1000, 1060, 1120):
            a, s, d = tanda()
            for datos in (s, d):
                for i, muestra in enumerate(datos["muestras"]):
                    muestra["mitad_local_epoch"] = t + i * 4
            tandas.append({"previsto_epoch": t, "auditoria": a, "sensor1": s, "dc1": d})
        vig = [{"wall_ns": 1}]
        vig_dc = [{"wall_ns": 2}]
        eventos = {"a": {"eventos": []}, "b": {"eventos": []}}
        with patch.object(regla.serie, "continuidad_entre_tandas",
                          side_effect=lambda *a, **k: {"ok": True,
                              "equipo": "sensor" if a[0] is vig else "dc1"}), \
             patch.object(regla.serie, "cargar_validador_vips") as validador:
            validador.return_value.validar.return_value = {"estado": "valido"}
            r = regla.evaluar_serie(tandas, vig, vig_dc, vig, eventos, 1000, 1120)
            self.assertEqual(r["estado"], "apta_para_diagnostico")
            self.assertEqual(r["c10_formal"], "no_evaluado_ni_modificado")
            eventos["a"]["eventos"] = ["ntpd step"]
            self.assertEqual(regla.evaluar_serie(tandas, vig, vig_dc, vig,
                             eventos, 1000, 1120)["estado"], "no_apta")
            eventos["a"]["eventos"] = []
            tandas.pop()
            self.assertEqual(regla.evaluar_serie(tandas, vig, vig_dc, vig,
                             eventos, 1000, 1120)["estado"], "indeterminada")
            tandas[0]["sensor1"]["muestras"][0]["refid_hex"] = "b2"
            self.assertEqual(regla.evaluar_serie(tandas, vig, vig_dc, vig,
                             eventos, 1000, 1120)["estado"], "no_apta")

    def test_vigilancia_lenta_hueco_y_salto_no_aprueban_serie(self):
        tandas = []
        for t in (1000, 1060, 1120):
            a, s, d = tanda()
            for datos in (s, d):
                for i, m in enumerate(datos["muestras"]):
                    m["mitad_local_epoch"] = t + i * 4
            tandas.append({"previsto_epoch": t, "auditoria": a,
                           "sensor1": s, "dc1": d})
        vig = [{"equipo": "sensor", "wall_ns": t * 10**9,
                "raw_ns": t * 10**9, "lectura_bracket_ns": 4_000}
               for t in range(999, 1153)]
        dc = [dict(x, equipo="dc1") for x in vig]
        eventos = {"a": {"eventos": []}, "b": {"eventos": []}}
        with patch.object(regla.serie, "cargar_validador_vips") as validador:
            validador.return_value.validar.return_value = {"estado": "valido"}
            self.assertEqual(regla.evaluar_serie(tandas, vig, dc, vig,
                             eventos, 1000, 1120)["estado"], "apta_para_diagnostico")
            lenta = [dict(x) for x in vig]
            lenta[50]["lectura_bracket_ns"] = 67_107
            self.assertNotEqual(regla.evaluar_serie(tandas, lenta, dc, vig,
                                eventos, 1000, 1120)["estado"], "apta_para_diagnostico")
            hueco = vig[:50] + vig[51:]
            self.assertNotEqual(regla.evaluar_serie(tandas, hueco, dc, vig,
                                eventos, 1000, 1120)["estado"], "apta_para_diagnostico")
            salto = [dict(x) for x in vig]
            for x in salto[50:]:
                x["wall_ns"] += 500_000
            self.assertEqual(regla.evaluar_serie(tandas, salto, dc, vig,
                             eventos, 1000, 1120)["estado"], "no_apta")


class ConstructorReal(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.base = Path(temp.name)
        self.rutas = {k: self.base / (k + ".json") for k in
                      ("fijacion", "registro", "calidad", "programa", "lanzamiento", "anclas", "continuidad")}
        self.protocolo = self.base / "protocolo.md"
        self.protocolo.write_text("protocolo fijado", encoding="utf-8")
        self.programa = {"perfiles": {"P1": {"origen": "10.10.20.21"}},
                         "destinos": {"dns_servidor": "10.10.10.20"},
                         "bloques": [{"id": "D-B1", "inicio_s": 0, "fin_s": 3600}],
                         "niveles": [{"inicio_s": 0, "fin_s": 3600,
                                      "perfiles": {"P1": "base"}}]}
        self.guardar("programa", self.programa)
        self.fuente = self.base / "fundamento.txt"
        self.fuente.write_text("cotas acreditadas artificiales de prueba", encoding="utf-8")
        self.config = {"cotas": {k: {"valor": v, "fundamento": "caso artificial de test",
                                     "fuente": str(self.fuente)} for k, v in {
            "u_aparente_q_ms": .01, "u_aparente_r_ms": .01, "u_t_s": .001,
            "u_posicion_s": .001, "deriva_relativa_max_ppm": 1,
            "max_gap_anclas_s": 60}.items()}}
        self.fijacion = construir.fijar(self.config, self.rutas["programa"],
                                        self.protocolo, ahora=100)
        self.guardar("fijacion", self.fijacion)
        self.registro = construir.registrar(self.fijacion, self.rutas["fijacion"], ahora=200)
        self.guardar("registro", self.registro)
        self.lanzamiento = {"ejecucion": "TEST", "programa_sha256": construir.sha(
            self.rutas["programa"]), "real": {"generador_inicio_epoch": 1000}}
        self.guardar("lanzamiento", self.lanzamiento)
        self.calidad = {"parametros": {"pcap_dc1": True, "registro_v1": False},
                        "por_transaccion": [{"transaccion_id": "TEST-P1-1", "ejecucion_id": "TEST",
                        "perfil": "P1", "estado": "comprobado", "instantes": {
                        "generador_inicio": 1010, "dc1_consulta": 1010.001,
                        "sensor1_consulta_primera": 1010, "dc1_respuesta": 1010.003,
                        "sensor1_respuesta_primera": 1010.002}}]}
        self.guardar("calidad", self.calidad)
        self.anclas = {"anclas": [{"t_dc1_epoch": 990, "delta_dc1_menos_sensor_ms": [0, .1]},
                                    {"t_dc1_epoch": 1040, "delta_dc1_menos_sensor_ms": [0, .1]}]}
        self.guardar("anclas", self.anclas)
        self.continuidad = {"estado": "verificada", "evidencia": "watchdog test",
                           "desde_dc1_epoch": 990, "hasta_dc1_epoch": 1040}
        self.guardar("continuidad", self.continuidad)

    def guardar(self, nombre, dato):
        self.rutas[nombre].write_text(json.dumps(dato), encoding="utf-8")

    def construir(self):
        return construir.construir(self.fijacion, self.registro, self.calidad, self.programa,
                                  self.lanzamiento, self.anclas, self.continuidad,
                                  self.rutas, self.protocolo)

    def test_entrada_desde_campos_reales_con_hash_y_poblacion_completa(self):
        self.calidad["por_transaccion"].append({**self.calidad["por_transaccion"][0],
                                               "transaccion_id": "TEST-P1-2",
                                               "estado": "no_comprobado"})
        self.guardar("calidad", self.calidad)
        r = self.construir()
        self.assertEqual(r["tipo"], "prospectiva")
        self.assertEqual(r["control"]["filas_dns_fuente"], 2)
        self.assertEqual(len(r["bloques"][0]["dns"]), 2)
        self.assertEqual(r["bloques"][0]["dns"][0]["estrato"],
                         "P1|base|no_aplica|10.10.10.20")
        self.assertEqual(r["bloques"][0]["dns"][1]["estado"], "no_comprobado")

    def test_cota_ausente_o_cambiada_es_indeterminada(self):
        self.fijacion["cotas"]["deriva_relativa_max_ppm"]["valor"] = None
        self.assertEqual(self.construir()["estado"], "atribucion_indeterminada")
        self.fijacion["cotas"]["deriva_relativa_max_ppm"]["valor"] = 1
        self.fuente.write_text("cambio posterior", encoding="utf-8")
        self.assertIn("cota/fuente", " ".join(self.construir()["motivos"]))

    def test_registro_previo_distinto_o_tardio_no_acredita_procedencia(self):
        self.registro["fijacion_sha256"] = "0" * 64
        self.assertEqual(self.construir()["estado"], "atribucion_indeterminada")
        self.registro["fijacion_sha256"] = construir.sha(self.rutas["fijacion"])
        self.registro["registrado_epoch"] = 1001
        self.assertIn("registro de fijación previo", " ".join(self.construir()["motivos"]))

    def test_fijacion_posterior_y_filas_fuera_no_se_descartan(self):
        self.fijacion["fijado_epoch"] = 1001
        self.assertEqual(self.construir()["estado"], "atribucion_indeterminada")
        self.fijacion["fijado_epoch"] = 100
        self.calidad["por_transaccion"][0]["instantes"]["generador_inicio"] = 5000
        self.guardar("calidad", self.calidad)
        r = self.construir()
        self.assertEqual(r["filas_dns"], 1)
        self.assertEqual(r["filas_asignadas"], 0)
        self.assertEqual(r["estado"], "atribucion_indeterminada")


class ContinuidadReal(unittest.TestCase):
    def test_fuentes_estructuradas_y_fallo_prevalente(self):
        with tempfile.TemporaryDirectory() as tmp:
            fuente = Path(tmp) / "fuente.json"
            fuente.write_text("{}", encoding="utf-8")
            rutas = {"control": fuente}
            control = {"desde_epoch": 1000, "hasta_epoch": 4600,
                       "regla": "prospectiva_v1", "modo": "vip_mismo_reloj"}
            dc1 = [{"wall_ns": 999 * 10**9}, {"wall_ns": 4633 * 10**9}]
            sensor = [{"wall_ns": 998 * 10**9}, {"wall_ns": 4633 * 10**9}]
            delta = {n: {tipo: {"stdout": "línea ordinaria\n"} for tipo in
                         ("system", "ntpd")} for n in ("a", "b")}
            from ejecutar_tres_tandas_ntp import verificar_eventos
            eventos = verificar_eventos(delta)
            with patch.object(preparar_continuidad.serie, "continuidad_entre_tandas",
                              side_effect=lambda x, *a: {"ok": True,
                                  "equipo": "sensor" if x is sensor else "dc1"}), \
                 patch.object(preparar_continuidad.serie, "cargar_validador_vips") as validador:
                validador.return_value.validar.return_value = {"estado": "valido"}
                r = preparar_continuidad.preparar(control, sensor, dc1, [], eventos,
                                                 delta, rutas)
                self.assertEqual(r["estado"], "verificada")
                self.assertEqual(r["desde_dc1_epoch"], 999)
                self.assertEqual(r["evidencia"]["control"]["sha256"], construir.sha(fuente))
                eventos["a"]["eventos"] = ["ntpd step"]
                dc1.pop()
                r = preparar_continuidad.preparar(control, sensor, dc1, [], eventos,
                                                 delta, rutas)
                self.assertEqual(r["estado"], "fallo")
                self.assertTrue(r["fallos"])


class ManifiestoCompleto(unittest.TestCase):
    def test_enumera_preflight_y_hora_sin_elegir_tandas(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp) / "control"
            base.mkdir()
            salida = Path(tmp) / "manifiesto.json"
            control = {"regla": "prospectiva_v1", "modo": "vip_mismo_reloj",
                       "preflight_desde_epoch": 60.0, "desde_epoch": 300.0,
                       "hasta_epoch": 3900.0}
            (base / "control.json").write_text(json.dumps(control))
            tiempos = [60, 120, 180] + list(range(300, 3901, 60))
            for t in tiempos:
                for nombre in ("auditoria", "dc1"):
                    (base / f"tanda-{t}-{nombre}.json").write_text("{}")
            r = manifiesto_anclas.crear(control, base, salida)
            self.assertEqual(r["estado"], "completo")
            self.assertEqual(r["tandas_esperadas"], 64)
            self.assertEqual(len(r["tandas"]), 64)
            (base / "tanda-300-dc1.json").unlink()
            r = manifiesto_anclas.crear(control, base, salida)
            self.assertEqual(r["estado"], "indeterminado")
            self.assertEqual(r["faltantes"], [300])


if __name__ == "__main__":
    unittest.main()
