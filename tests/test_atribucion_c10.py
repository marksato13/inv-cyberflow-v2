"""Casos sintéticos: no alteran C10 ni son evidencia de una ejecución V2."""
import importlib.util
import json
import tempfile
import unittest
from pathlib import Path


RUTA = Path(__file__).resolve().parents[1] / "operacion/evaluar_atribucion_c10.py"
spec = importlib.util.spec_from_file_location("evaluar_atribucion_c10", RUTA)
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)
spec2 = importlib.util.spec_from_file_location(
    "preparar_anclas_atribucion_c10", RUTA.with_name("preparar_anclas_atribucion_c10.py"))
anclas_mod = importlib.util.module_from_spec(spec2)
spec2.loader.exec_module(anclas_mod)


def entrada(delta=(0, .1), aparente_ms=5, u_aparente=.01, ppm=0):
    anclas = [{"t_dc1_epoch": t, "delta_dc1_menos_sensor_ms": list(delta)}
              for t in (0, 100)]
    dns = []
    for i in range(60):
        t = (10 + i * .001) if i < 30 else (90 + i * .001)
        dns.append({"id": "tx-%02d" % i, "bloque_id": "B1",
                    "estrato": "P1|base|ON|DC1",
                    "estado": "comprobado",
                    "posicion_s": t, "u_posicion_s": .001,
                    "dc1_q_epoch": t, "sensor_q_epoch": t - aparente_ms / 1000,
                    "dc1_r_epoch": t + .002,
                    "sensor_r_epoch": t + .002 - aparente_ms / 1000,
                    "u_aparente_q_ms": u_aparente,
                    "u_aparente_r_ms": u_aparente, "u_t_s": 0})
    return {"protocolo": "atribucion-c10-v1", "tipo": "tecnica_sintetica",
            "configuracion": {"deriva_relativa_max_ppm": ppm,
                              "max_gap_anclas_s": 100,
                              "fundamento_deriva": "supuesto sintético explícito"},
            "continuidad": {"estado": "verificada", "desde_dc1_epoch": 0,
                            "hasta_dc1_epoch": 100},
            "anclas": anclas,
            "bloques": [{"id": "B1", "duracion_s": 100, "dns": dns}]}


class AtribucionProspectiva(unittest.TestCase):
    def test_intervalo_concluyente_sin_dictamen_c10(self):
        r = mod.evaluar(entrada())
        b = r["bloques"][0]
        self.assertEqual(b["estado"], "intervalos_calculados")
        self.assertEqual(b["dns_cuartos"], {"primero": 30, "ultimo": 30})
        self.assertEqual(b["agregados"]["consulta"]["residual_signo"],
                         "positivo_demostrado")
        self.assertEqual(b["agregados"]["consulta"][
            "cambio_reloj_ultimo_menos_primero_ms_signo"], "indeterminado")
        self.assertEqual(r["c10_formal"], "no_evaluado_ni_modificado")
        self.assertEqual(r["dictamen_global"], "no_evaluado_ni_modificado")

    def test_cerca_de_cinco_ms_atribucion_indeterminada(self):
        r = mod.evaluar(entrada((4.8, 5.2), 5.01, .01))
        marca = r["bloques"][0]["por_transaccion"][0]["consulta"]
        self.assertEqual(marca["residual_signo"], "indeterminado")
        self.assertLess(marca["camino_o_marcado_ms"][0], 0)
        self.assertGreater(marca["camino_o_marcado_ms"][1], 0)
        self.assertEqual(r["bloques"][0]["agregados"]["consulta"]["residual_signo"],
                         "indeterminado")

    def test_intervalo_mayor_a_025_puede_resolver_efecto_grande(self):
        r = mod.evaluar(entrada((-.6, .6), 5, .01))["bloques"][0]
        self.assertEqual(r["agregados"]["consulta"]["residual_signo"],
                         "positivo_demostrado")
        self.assertGreater(r["agregados"]["consulta"][
            "mediana_camino_o_marcado_ms"][0], 4)

    def test_anclas_contradicen_deriva_y_no_se_promedia(self):
        d = entrada()
        d["anclas"][1]["delta_dc1_menos_sensor_ms"] = [1, 1.1]
        r = mod.evaluar(d)["bloques"][0]
        self.assertEqual(r["estado"], "indeterminado")
        self.assertTrue(any("anclas incompatibles" in x for x in r["faltas"]))

    def test_hueco_deriva_o_continuidad_ausentes(self):
        for cambio in ("hueco", "continuidad", "tiempo"):
            with self.subTest(cambio=cambio):
                d = entrada()
                if cambio == "hueco":
                    d["configuracion"]["max_gap_anclas_s"] = 30
                elif cambio == "continuidad":
                    d["continuidad"]["estado"] = "indeterminada"
                else:
                    d["bloques"][0]["dns"][0]["u_t_s"] = None
                r = mod.evaluar(d)["bloques"][0]
                self.assertEqual(r["estado"], "indeterminado")
                self.assertIsNone(r["agregados"])
        d = entrada()
        d["configuracion"].pop("fundamento_deriva")
        with self.assertRaisesRegex(ValueError, "presupuesto de deriva"):
            mod.evaluar(d)

    def test_cuarto_ambiguo_y_fila_perdida_impiden_agregado(self):
        d = entrada()
        d["bloques"][0]["dns"][0]["posicion_s"] = 25
        d["bloques"][0]["dns"][0]["u_posicion_s"] = 1
        r = mod.evaluar(d)["bloques"][0]
        self.assertEqual(r["estado"], "indeterminado")
        d = entrada()
        d["bloques"][0]["dns"][1]["id"] = d["bloques"][0]["dns"][0]["id"]
        with self.assertRaisesRegex(ValueError, "transacción DNS repetida"):
            mod.evaluar(d)
        self.assertTrue(any("cuarto ambiguo" in x for x in r["faltas"]))
        d = entrada()
        d["bloques"][0]["dns"][0]["u_aparente_q_ms"] = None
        r = mod.evaluar(d)["bloques"][0]
        self.assertEqual(r["estado"], "indeterminado")

    def test_agregado_no_es_cumplimiento_formal(self):
        d = entrada((0, .1), 5.1, .01)
        r = mod.evaluar(d)
        self.assertEqual(r["bloques"][0]["estado"], "intervalos_calculados")
        self.assertEqual(r["c10_formal"], "no_evaluado_ni_modificado")
        self.assertNotIn("captura_fallida", str(r))
        self.assertNotIn("c10_ok", str(r))

    def test_mezcla_de_perfiles_no_se_interpreta_como_tendencia(self):
        d = entrada()
        for i in list(range(15)) + list(range(30, 45)):
            d["bloques"][0]["dns"][i]["estrato"] = "P2|base|ON|DC1"
        b = mod.evaluar(d)["bloques"][0]
        self.assertEqual(b["estado"], "intervalos_calculados")
        self.assertIsNone(b["agregados"]["consulta"]["cambio_reloj_ultimo_menos_primero_ms"])
        self.assertEqual(b["agregados"]["consulta"][
            "cambio_reloj_ultimo_menos_primero_ms_signo"], "indeterminado_por_mezcla")
        self.assertTrue(all(x["estado"] == "indeterminado_por_cobertura"
                            for x in b["tendencias_por_estrato"].values()))

    def test_no_se_reetiquetan_ejecuciones_historicas_como_prospectivas(self):
        d = entrada()
        d["tipo"] = "prospectiva"
        with self.assertRaisesRegex(ValueError, "fijados antes"):
            mod.evaluar(d)
        d["control"] = {"protocolo_fijado_epoch": 101,
                        "ejecucion_inicio_epoch": 100,
                        "protocolo_sha256": "a" * 64,
                        "evidencias_sha256": {"dns": "b" * 64}}
        with self.assertRaisesRegex(ValueError, "fijados antes"):
            mod.evaluar(d)

    def test_entrada_prospectiva_con_procedencia_previa(self):
        d = entrada()
        d["tipo"] = "prospectiva"
        d["control"] = {"protocolo_fijado_epoch": 1,
                        "ejecucion_inicio_epoch": 2,
                        "protocolo_sha256": "a" * 64,
                        "evidencias_sha256": {k: "b" * 64 for k in
                                              ("dns", "ntp", "continuidad", "programa")}}
        d["configuracion"].update(max_gap_anclas_s=50,
                                   fundamento_aparente="cota documentada",
                                   fundamento_posicion="cota documentada")
        d["continuidad"]["evidencia"] = "registro comprobable"
        d["anclas"] = [d["anclas"][0],
                       {"t_dc1_epoch": 50, "delta_dc1_menos_sensor_ms": [0, .1]},
                       d["anclas"][1]]
        r = mod.evaluar(d)
        self.assertEqual(r["bloques"][0]["estado"], "intervalos_calculados")
        self.assertEqual(r["c10_formal"], "no_evaluado_ni_modificado")

    def test_ejemplos_publicados_reproducen_resumen(self):
        base = Path(__file__).resolve().parents[1] / (
            "evidencias/bloque4/atribucion-c10-prospectiva-2026-12-02")
        esperado = json.loads((base / "resumen-ejemplos.json").read_text(encoding="utf-8"))
        for nombre, referencia in esperado.items():
            with self.subTest(nombre=nombre):
                datos = json.loads((base / f"ejemplo-{nombre}.json").read_text(encoding="utf-8"))
                r = mod.evaluar(datos)
                b = r["bloques"][0]
                self.assertEqual(b["estado"], referencia["estado_bloque"])
                self.assertEqual(b["dns_completos"], referencia["dns_completos"])
                self.assertEqual(b["faltas"], referencia["faltas"])
                self.assertEqual(b["agregados"]["consulta"] if b["agregados"] else None,
                                 referencia["consulta"])

    def test_ancla_usa_intervalo_sin_reetiquetar_puerta_fallida(self):
        audit = {"sensor1": {"continua": True, "validas": 8, "total": 8},
                 "dc1": {"continua": True, "validas": 8, "total": 8},
                 "estado_tanda": "no_pasa", "comparacion": {
                     "modo": "vip_mismo_reloj", "identidad_vips": {"estado": "valido"},
                     "continuidad_relojes_comprobada": True,
                     "intervalo_sin_deriva_ms": [-.3, .2],
                     "incertidumbre_separacion_temporal_ms": .001,
                     "par_elegido": {"dc1_i": 2}}}
        dc = {"muestras": [{"i": i, "mitad_local_epoch": 48 + i}
                          for i in range(8)]}
        with tempfile.TemporaryDirectory() as tmp:
            ra, rd = Path(tmp) / "auditoria.json", Path(tmp) / "dc1.json"
            ra.write_text(json.dumps(audit)); rd.write_text(json.dumps(dc))
            r = anclas_mod.ancla(audit, dc, ra, rd)
            self.assertEqual(r["delta_dc1_menos_sensor_ms"], [-.301, .201])
            self.assertEqual(r["estado_puerta_original"], "no_pasa")
            audit["comparacion"]["identidad_vips"]["estado"] = "indeterminado"
            with self.assertRaisesRegex(ValueError, "continuidad acreditados"):
                anclas_mod.ancla(audit, dc, ra, rd)

    def test_manifiesto_de_anclas_conserva_fallos_y_orden(self):
        audit = {"sensor1": {"continua": True, "validas": 8, "total": 8},
                 "dc1": {"continua": True, "validas": 8, "total": 8},
                 "estado_tanda": "no_pasa", "comparacion": {
                     "modo": "vip_mismo_reloj", "identidad_vips": {"estado": "valido"},
                     "continuidad_relojes_comprobada": True,
                     "intervalo_sin_deriva_ms": [-.3, .2],
                     "incertidumbre_separacion_temporal_ms": .001,
                     "par_elegido": {"dc1_i": 2}}}
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            for n, t in ((1, 100), (2, 50)):
                (base / f"a{n}.json").write_text(json.dumps(audit))
                (base / f"d{n}.json").write_text(json.dumps({
                    "muestras": [{"i": i, "mitad_local_epoch": t + i}
                                 for i in range(8)]}))
            man = base / "manifiesto.json"
            man.write_text(json.dumps({"tandas": [
                {"auditoria": "a1.json", "dc1": "d1.json"},
                {"auditoria": "a2.json", "dc1": "d2.json"}]}))
            r = anclas_mod.preparar(man)
            self.assertEqual([x["t_dc1_epoch"] for x in r["anclas"]], [52, 102])
            self.assertEqual({x["estado_puerta_original"] for x in r["anclas"]},
                             {"no_pasa"})


if __name__ == "__main__":
    unittest.main()
