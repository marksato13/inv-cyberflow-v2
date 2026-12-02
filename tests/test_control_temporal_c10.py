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
