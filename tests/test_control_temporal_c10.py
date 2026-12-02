"""Fallos de la puerta C10 y parada coordinada; no inicia tráfico V2."""
import json
import tempfile
import unittest
from unittest.mock import patch
from pathlib import Path
from types import SimpleNamespace
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "operacion"))
import control_temporal_c10 as ct  # noqa: E402
import ejecutar_supervision_c10 as supervisor  # noqa: E402
import ejecutar_tres_tandas_ntp as tres_tandas  # noqa: E402
import vigia_v2 as vg  # noqa: E402


class TestControlTemporal(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.base = Path(self.temp.name)
        self.ahora = 1041.0
        self.ordenes = []
        self.guardar("control.json", {"desde_epoch": 1000, "hasta_epoch": 4600,
             "periodo_s": 60, "duracion_tanda_s": 32,
             "pid_supervisor": 11, "pid_vigilante_sensor": 12,
             "pid_vigilante_dc1": 13})
        self.guardar("preflight-aprobado.json", {"estado": "aprobado", "tandas": 3})
        self.guardar("serie-preflight.json", {"estado": "condicionada_no_certifica"})
        for host in ("sensor", "dc1"):
            (self.base / f"vigilante-{host}.jsonl").write_text(
                json.dumps({"wall_ns": int(self.ahora * 1e9)}) + "\n")
        self.tanda()

    def guardar(self, nombre, dato):
        (self.base / nombre).write_text(json.dumps(dato) + "\n", encoding="utf-8")

    def tanda(self):
        self.guardar("tanda-1000-estado.json", {"rc_sensor": 0, "rc_dc1": 0,
                                               "rc_auditoria": 0})
        for h in ("sensor", "dc1"):
            self.guardar(f"tanda-1000-{h}.json", {"equipo": h})
        self.guardar("tanda-1000-auditoria.json",
                     {"estado_tanda": "precision_condicionada"})

    def comprobar(self, vivo=lambda _: True):
        return ct.comprobar(self.base, ahora=self.ahora, vivo=vivo)

    def test_sano(self):
        self.assertTrue(self.comprobar()["ok"])

    def test_preflight_obligatorio(self):
        (self.base / "preflight-aprobado.json").unlink()
        r = ct.comprobar(self.base, ahora=999, vivo=lambda _: True,
                        solo_preflight=True)
        self.assertFalse(r["ok"])
        self.assertEqual(r["motivo"], "preflight_temporal_ausente")

    def test_regla_prospectiva_exige_vip_y_conserva_tanda_historica_fallida(self):
        control = json.loads((self.base / "control.json").read_text())
        control.update(regla="prospectiva_v1", modo="vip_mismo_reloj",
                       pid_vigilante_vips=14)
        self.guardar("control.json", control)
        self.guardar("serie-preflight.json", {"estado": "apta_para_diagnostico"})
        self.guardar("tanda-1000-auditoria.json", {"estado_tanda": "no_pasa"})
        self.guardar("tanda-1000-estado.json", {"rc_sensor": 0, "rc_dc1": 0,
                     "rc_auditoria": 0, "estado_operativo": "apta_para_diagnostico"})
        self.guardar("tanda-1000-operativa.json", {"estado": "apta_para_diagnostico",
                     "estado_puerta_025_original": "no_pasa"})
        self.guardar("vigilante-vips.jsonl", {"wall_ns": int(self.ahora * 1e9)})
        self.assertTrue(self.comprobar()["ok"])
        (self.base / "vigilante-vips.jsonl").unlink()
        self.assertEqual(self.comprobar()["motivo"], "vigilante_ausente")

    def test_alerta_prevalece_sobre_muerte_del_vigilante(self):
        self.guardar("vigilante-sensor.jsonl",
                     {"wall_ns": int(self.ahora * 1e9), "alerta": ["salto"]})
        self.assertEqual(self.comprobar(lambda pid: pid != 12)["motivo"], "alerta_reloj")

    def test_supervisor_detecta_alerta_antes_de_rc(self):
        self.guardar("vigilante-sensor.jsonl",
                     {"wall_ns": int(self.ahora * 1e9), "alerta": ["salto"]})
        muerto = SimpleNamespace(poll=lambda: 3, returncode=3)
        with self.assertRaisesRegex(RuntimeError, "vigilante_sensor_alerta"):
            supervisor.vigilantes_sanos({"sensor": muerto}, self.base, self.ahora)

    def test_sondas_se_lanzan_antes_del_ancla_utc(self):
        ordenes = []

        def proceso(orden, **kwargs):
            ordenes.append(orden)
            kwargs["stdout"].write("{}\n")
            kwargs["stdout"].flush()
            return SimpleNamespace(wait=lambda timeout: 0, poll=lambda: 0)

        procesos = {"sensor": object(), "dc1": object()}
        with patch.object(supervisor, "esperar") as esperar, \
             patch.object(supervisor.subprocess, "Popen", side_effect=proceso), \
             patch.object(supervisor.auditar_ntp_kernel, "auditar",
                          return_value={"estado_tanda": "precision_condicionada"}), \
             patch.object(supervisor, "vigilantes_sanos"):
            supervisor.tanda(self.base, 300, procesos, "10.10.10.1")
        esperar.assert_called_once_with(295, procesos, self.base)
        self.assertEqual(len(ordenes), 2)
        self.assertTrue(all(orden[-2:] == ["--inicio-epoch", "300"] for orden in ordenes))

    def test_modo_dos_vip_usa_destinos_distintos_y_exige_identidad(self):
        ordenes = []

        def proceso(orden, **kwargs):
            ordenes.append(orden)
            kwargs["stdout"].write("{}\n")
            kwargs["stdout"].flush()
            return SimpleNamespace(wait=lambda timeout: 0, poll=lambda: 0)

        (self.base / "vigilante-vips.jsonl").write_text(
            json.dumps({"equipo": "vips", "wall_ns": 300 * 10**9}) + "\n")
        identidad = {"estado": "indeterminado", "problemas": [],
                     "insuficiencias": ["sin identidad"]}
        with patch.object(supervisor, "esperar"), \
             patch.object(supervisor.subprocess, "Popen", side_effect=proceso), \
             patch.object(supervisor.auditar_serie_ntp_c10, "cargar_validador_vips") as validador, \
             patch.object(supervisor.auditar_ntp_kernel, "auditar") as auditar:
            validador.return_value.validar.return_value = identidad
            auditar.return_value = {"estado_tanda": "no_pasa"}
            with self.assertRaisesRegex(RuntimeError, "tanda_no_conforme"):
                supervisor.tanda(self.base, 300, {"sensor": object(), "dc1": object()},
                                 "10.10.60.1", "10.10.10.1", "vip_mismo_reloj")
        self.assertEqual(ordenes[0][9], "10.10.60.1")
        self.assertEqual(ordenes[1][9], "10.10.10.1")
        self.assertEqual(auditar.call_args.kwargs["evidencia_vips"], identidad)
        self.assertEqual(json.loads((self.base / "tanda-300-estado.json").read_text())
                         ["motivo"], "tanda_no_conforme")

    def test_eventos_carp_ntpd_bloquean(self):
        delta = {n: {t: {"stdout": "línea ordinaria\n"}
                     for t in ("system", "ntpd")} for n in ("a", "b")}
        self.assertFalse(any(x["eventos"] for x in tres_tandas.verificar_eventos(
            delta).values()))
        delta["a"]["system"]["stdout"] = "carp: cambio\n"
        self.assertIn("carp: cambio", tres_tandas.verificar_eventos(delta)
                      ["a"]["eventos"])

    def test_fuente_efectiva_se_comprueba_despues_de_cada_tanda(self):
        ruta = self.base / "instantanea-tanda-1.json"
        dato = {"consultas": [
            {"equipo": "sensor", "stdout": "Server: 10.10.60.1 x"},
            {"equipo": "dc1", "stdout": "^* 10.10.10.1  2"},
            {"equipo": "a", "stdout": "sync_ntp leap_none"}]}
        self.guardar(ruta.name, dato)
        tres_tandas.fuentes_vigentes(self.base, "tanda-1")
        dato["consultas"][1]["stdout"] = "^* 10.10.10.9  2"
        self.guardar(ruta.name, dato)
        with self.assertRaisesRegex(RuntimeError, "dc1_fuente_distinta"):
            tres_tandas.fuentes_vigentes(self.base, "tanda-1")

    def test_instantaneas_registran_error_de_consulta(self):
        with patch.object(supervisor.subprocess, "run", side_effect=OSError("sin SSH")):
            with self.assertRaisesRegex(RuntimeError, "instantanea_incompleta"):
                supervisor.capturar_instantaneas(self.base, "prueba")
        dato = json.loads((self.base / "instantanea-prueba.json").read_text())
        self.assertEqual({x["equipo"] for x in dato["consultas"]},
                         {"sensor", "dc1", "a"})
        self.assertTrue(all(x["rc"] is None and "sin SSH" in x["stderr"]
                            for x in dato["consultas"]))

    def test_tres_tandas_abortan_y_guardan_instantanea_sin_perder_motivo(self):
        base = self.base / "tres-tandas"
        orden = []

        def instantanea(ruta, etiqueta):
            if etiqueta == "aborto":
                motivo = json.loads((ruta / "fallo.json").read_text())["motivo"]
                self.assertIn("tanda_no_conforme", motivo)
            orden.append(etiqueta)
            supervisor.guardar(ruta / f"instantanea-{etiqueta}.json", {"consultas": []})

        proc = SimpleNamespace(poll=lambda: None, terminate=lambda: None,
                               wait=lambda timeout: 0)
        with patch.object(tres_tandas.time, "time", return_value=0), \
             patch.object(supervisor, "capturar_instantaneas", side_effect=instantanea), \
             patch.object(supervisor, "verificar_scripts"), \
             patch.object(tres_tandas.subprocess, "Popen", return_value=proc), \
             patch.object(supervisor, "tanda", side_effect=RuntimeError("tanda_no_conforme:300")):
            self.assertEqual(tres_tandas.ejecutar(base, 300), 3)
        self.assertEqual(orden, ["inicio", "aborto"])
        self.assertTrue((base / "instantanea-aborto.json").exists())
        self.assertEqual(len(list(base.glob("tanda-*-estado.json"))), 0)

    def test_hora_prospectiva_prepara_vip_y_control_sin_trafico(self):
        base = self.base / "hora-prospectiva"
        proc = SimpleNamespace(pid=123, poll=lambda: 0, wait=lambda timeout: 0,
                               terminate=lambda: None)
        eventos = {"a": {"eventos": []}, "b": {"eventos": []}}
        with patch.object(supervisor.time, "time", return_value=0), \
             patch.object(supervisor, "capturar_instantaneas"), \
             patch.object(supervisor, "verificar_scripts"), \
             patch.object(supervisor, "esperar"), \
             patch.object(supervisor.subprocess, "Popen", return_value=proc), \
             patch.object(tres_tandas, "preflight_dos_vip"), \
             patch.object(tres_tandas, "fuentes_vigentes"), \
             patch.object(tres_tandas, "capturar_marcadores", return_value={}), \
             patch.object(tres_tandas, "leer_eventos", return_value={}), \
             patch.object(tres_tandas, "verificar_eventos", return_value=eventos), \
             patch.object(supervisor, "tanda") as tanda, \
             patch.object(supervisor, "verificar_serie") as serie:
            rc = supervisor.ejecutar(base, 600, 4200, 300, "10.10.60.1",
                                    "vip_mismo_reloj", "prospectiva_v1")
        self.assertEqual(rc, 0)
        self.assertEqual(tanda.call_count, 64)
        self.assertEqual(tanda.call_args_list[0].args[3:],
                         ("10.10.60.1", "10.10.10.1", "vip_mismo_reloj", "prospectiva_v1"))
        self.assertEqual(serie.call_args_list[0].args[4:6],
                         ("vip_mismo_reloj", "prospectiva_v1"))
        self.assertEqual(json.loads((base / "control.json").read_text())["regla"],
                         "prospectiva_v1")
        self.assertEqual(json.loads((base / "preflight-aprobado.json").read_text())["tandas"], 3)

    def test_supervisor_hora_registra_aborto_tras_fallo(self):
        base = self.base / "hora"
        orden = []

        def instantanea(ruta, etiqueta):
            if etiqueta == "aborto":
                self.assertEqual(json.loads((ruta / "fallo.json").read_text())["motivo"],
                                 "tanda_no_conforme")
            orden.append(etiqueta)

        proc = SimpleNamespace(pid=10, poll=lambda: None, terminate=lambda: None)
        with patch.object(supervisor.time, "time", return_value=0), \
             patch.object(supervisor, "capturar_instantaneas", side_effect=instantanea), \
             patch.object(supervisor, "verificar_scripts"), \
             patch.object(supervisor.subprocess, "Popen", return_value=proc), \
             patch.object(supervisor, "tanda", side_effect=RuntimeError("tanda_no_conforme:900")):
            self.assertEqual(supervisor.ejecutar(base, 1200, 4800, 900, "10.10.10.1"), 3)
        self.assertEqual(orden, ["inicio", "aborto"])

    def test_error_de_instantanea_en_aborto_no_tapa_fallo_original(self):
        base = self.base / "aborto-sin-ssh"

        def instantanea(_ruta, etiqueta):
            if etiqueta == "aborto":
                raise RuntimeError("instantanea_incompleta:dc1")

        proc = SimpleNamespace(poll=lambda: None, terminate=lambda: None,
                               wait=lambda timeout: 0)
        with patch.object(tres_tandas.time, "time", return_value=0), \
             patch.object(supervisor, "capturar_instantaneas", side_effect=instantanea), \
             patch.object(supervisor, "verificar_scripts"), \
             patch.object(tres_tandas.subprocess, "Popen", return_value=proc), \
             patch.object(supervisor, "tanda", side_effect=RuntimeError("tanda_no_conforme:300")):
            self.assertEqual(tres_tandas.ejecutar(base, 300), 3)
        self.assertEqual(json.loads((base / "fallo.json").read_text())["motivo"],
                         "tanda_no_conforme:300")
        self.assertIn("instantanea_aborto_fallida", (base / "registro.jsonl").read_text())

    def test_fallos_invalidan_y_paran_sin_trafico(self):
        for caso, motivo in (("alerta", "alerta_reloj"),
                             ("muerto", "proceso_muerto"),
                             ("ausente", "tanda_ausente"),
                             ("salida", "salida_no_cero"),
                             ("ilegible", "evidencia_ilegible")):
            with self.subTest(caso=caso):
                self.setUp_caso()
                vivo = lambda _: True
                if caso == "alerta":
                    self.guardar("vigilante-sensor.jsonl",
                                 {"wall_ns": int(self.ahora * 1e9), "alerta": ["salto"]})
                elif caso == "muerto":
                    vivo = lambda pid: pid != 12
                elif caso == "ausente":
                    (self.base / "tanda-1000-estado.json").unlink()
                elif caso == "salida":
                    self.guardar("tanda-1000-estado.json",
                                 {"rc_sensor": 4, "rc_dc1": 0, "rc_auditoria": 0})
                else:
                    (self.base / "tanda-1000-auditoria.json").write_text("{ilegible")
                resultado = self.comprobar(vivo)
                self.assertEqual(resultado["motivo"], motivo)
                self.assertTrue(resultado["evidencia"])
                a = SimpleNamespace(ejecucion="V2-C10-PRUEBA", estado_remoto="/estado.json",
                    permiso_remoto="/PERMISO", v2ctl_remoto="/v2ctl.py",
                    registro=str(self.base / "vigia.jsonl"), max_fallos=3,
                    latido_max_s=60, control_tiempo_dir=str(self.base))
                def ejecutar(orden):
                    self.ordenes.append(orden)
                    if orden[1] == "sensor1" and orden[2].startswith("cat "):
                        return json.dumps({"estado": "ok", "utc": "1970-01-01T00:17:19Z"})
                    return ""
                original = ct.comprobar
                try:
                    ct.comprobar = lambda base, ahora: original(base, ahora, vivo=vivo)
                    vigia = vg.Vigia(a, ejecutor=ejecutar, reloj=lambda: self.ahora)
                    self.assertFalse(vigia.paso())
                finally:
                    ct.comprobar = original
                self.assertTrue(vigia.detenido)
                self.assertEqual(len([o for o in self.ordenes if o[1] == "clientes" and " parar " in o[2]]), 1)
                inval = json.loads((self.base / "invalidaciones.jsonl").read_text().splitlines()[-1])
                self.assertEqual(inval["motivo"], motivo)
                self.assertEqual(inval["evidencia"], resultado["evidencia"])
                self.assertIn("control_temporal_fallido", (self.base / "vigia.jsonl").read_text())

    def setUp_caso(self):
        self.ordenes.clear()
        self.tanda()
        self.guardar("vigilante-sensor.jsonl", {"wall_ns": int(self.ahora * 1e9)})
        for nombre in ("vigia.jsonl", "invalidaciones.jsonl"):
            (self.base / nombre).unlink(missing_ok=True)


if __name__ == "__main__":
    unittest.main()
