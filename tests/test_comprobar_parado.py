"""La parada V2 distingue ausencia, presencia y errores de inspección."""

import json
import os
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path


SCRIPT = Path(__file__).resolve().parents[1] / "operacion" / "comprobar_parado.sh"


@unittest.skipUnless(os.name != "nt" and shutil.which("bash"), "requiere bash")
class ComprobarParadoTest(unittest.TestCase):
    def ejecutar(self, local="ninguno", clientes="ninguno", sensor="ninguno", dc1="ninguno", sensor_servicios="activos", esxi="apagada"):
        with tempfile.TemporaryDirectory() as tmp:
            (Path(tmp) / "cyberflow-v2").mkdir()
            binario = Path(tmp) / "bin"
            binario.mkdir()
            ssh = binario / "ssh"
            ssh.write_text(
                "#!/bin/sh\n"
                "case \" $* \" in\n"
                "  *' sensor1 '*)\n"
                "    case \"$*\" in\n"
                "      *pgrep*)\n"
                "        case \"$CF_TEST_SENSOR\" in\n"
                "          error) echo 'pgrep: inspección fallida' >&2; exit 2;;\n"
                "          activo) echo '123 archivar_v2'; exit 0;;\n"
                "          *) exit 1;;\n"
                "        esac;;\n"
                "      *'is-active'*)\n"
                "        if [ \"$CF_TEST_SENSOR_SERVICIOS\" = error ]; then echo 'systemctl: D-Bus inaccesible' >&2; exit 255; fi\n"
                "        printf 'active\\nactive\\nactive\\n';;\n"
                "      *'python3 -c'*) echo 0;;\n"
                "      *'systemctl show'*) echo not-found;;\n"
                "      *'cat '~*) echo VERSION;;\n"
                "      *) exit 2;;\n"
                "    esac;;\n"
                "  *' esxi-hv-datos '*)\n"
                "    case \"$*\" in\n"
                "      *'vmsvc/getallvms'*)\n"
                "        case \"$CF_TEST_ESXI\" in\n"
                "          inventario_error) echo 'SSH al ESXi falló' >&2; exit 255;;\n"
                "          ausente) echo 'Vmid Name File'; echo '7 OTRA [datastore1] OTRA/OTRA.vmx ubuntu64Guest';;\n"
                "          ambiguo) echo 'Vmid Name File'; echo '42 ---LAB-CLIENTES [datastore1] LAB-CLIENTES/LAB-CLIENTES.vmx ubuntu64Guest'; echo '43 LAB-CLIENTES [datastore2] LAB-CLIENTES/LAB-CLIENTES.vmx ubuntu64Guest';;\n"
                "          vmx_errado) echo 'Vmid Name File'; echo '42 ---LAB-CLIENTES [datastore1] OTRA/OTRA.vmx ubuntu64Guest';;\n"
                "          nombre_errado) echo 'Vmid Name File'; echo '42 OTRA [datastore1] LAB-CLIENTES/LAB-CLIENTES.vmx ubuntu64Guest';;\n"
                "          ilegible) echo 'LAB-CLIENTES sin tabla interpretable';;\n"
                "          *) echo 'Vmid Name File'; echo '42 ---LAB-CLIENTES [datastore1] LAB-CLIENTES/LAB-CLIENTES.vmx ubuntu64Guest';;\n"
                "        esac;;\n"
                "      *'vmsvc/power.getstate '*)\n"
                "        case \"$CF_TEST_ESXI\" in\n"
                "          energia_error) echo 'consulta de energía falló' >&2; exit 255;;\n"
                "          energia_ilegible) printf 'Retrieved runtime info\\nUnknown\\n';;\n"
                "          encendida) printf 'Retrieved runtime info\\nPowered on\\n';;\n"
                "          *) printf 'Retrieved runtime info\\nPowered off\\n';;\n"
                "        esac;;\n"
                "      *) exit 2;;\n"
                "    esac;;\n"
                "  *' clientes '*)\n"
                "    case \"$CF_TEST_CLIENTES\" in\n"
                "      inaccesible) echo 'No route to host' >&2; exit 255;;\n"
                "      error) echo 'pgrep: fallo interno' >&2; exit 2;;\n"
                "      activo) echo '123 clientes_lab_v2'; exit 0;;\n"
                "      *) exit 1;;\n"
                "    esac;;\n"
                "  *' srvdmz '*) exit 1;;\n"
                "  *' dcadmin@10.10.10.20 '*)\n"
                "    if [ \"$CF_TEST_DC1\" = error ]; then echo 'systemctl: fallo D-Bus' >&2; exit 1; fi;;\n"
                "  *) exit 2;;\n"
                "esac\n"
            )
            ssh.chmod(0o755)
            pgrep = binario / "pgrep"
            pgrep.write_text(
                "#!/bin/sh\n"
                "case \"$CF_TEST_LOCAL\" in\n"
                "  error) echo 'pgrep: /proc inaccesible' >&2; exit 2;;\n"
                "  activo) echo '321 lanzar_v2'; exit 0;;\n"
                "  *) exit 1;;\n"
                "esac\n"
            )
            pgrep.chmod(0o755)
            env = os.environ.copy()
            env.update(
                HOME=tmp,
                PATH=f"{binario}:{env['PATH']}",
                CF_TEST_LOCAL=local,
                CF_TEST_CLIENTES=clientes,
                CF_TEST_SENSOR=sensor,
                CF_TEST_DC1=dc1,
                CF_TEST_SENSOR_SERVICIOS=sensor_servicios,
                CF_TEST_ESXI=esxi,
            )
            result = subprocess.run(["bash", str(SCRIPT)], env=env, text=True, capture_output=True)
            rows = [json.loads(line) for line in result.stdout.splitlines()]
            return result.returncode, {row.get("comprobacion", "global"): row for row in rows}

    def test_ningun_proceso(self):
        rc, rows = self.ejecutar(clientes="inaccesible")
        self.assertEqual(rc, 0)
        self.assertEqual(rows["bastion_procesos"]["resultado"], "ok")
        self.assertIn("VMID=42", rows["clientes_esxi"]["detalle"])
        self.assertEqual(rows["clientes_procesos"]["resultado"], "ok")
        self.assertIn("VM apagada", rows["clientes_procesos"]["detalle"])
        self.assertEqual(rows["global"]["parado"], "si")

    def test_encendida_sin_procesos(self):
        rc, rows = self.ejecutar(esxi="encendida")
        self.assertEqual(rc, 0)
        self.assertIn("Powered on", rows["clientes_esxi"]["detalle"])
        self.assertEqual(rows["clientes_procesos"]["resultado"], "ok")
        self.assertEqual(rows["global"]["parado"], "si")

    def test_encendida_con_proceso(self):
        rc, rows = self.ejecutar(esxi="encendida", clientes="activo")
        self.assertNotEqual(rc, 0)
        self.assertEqual(rows["clientes_procesos"]["resultado"], "fallo")
        self.assertEqual(rows["global"]["parado"], "no")

    def test_proceso_presente(self):
        rc, rows = self.ejecutar(local="activo")
        self.assertNotEqual(rc, 0)
        self.assertEqual(rows["bastion_procesos"]["resultado"], "fallo")
        self.assertEqual(rows["global"]["parado"], "no")

    def test_error_local_no_es_ausencia(self):
        rc, rows = self.ejecutar(local="error")
        self.assertNotEqual(rc, 0)
        self.assertEqual(rows["bastion_procesos"]["resultado"], "no_verificado")
        self.assertIn("/proc inaccesible", rows["bastion_procesos"]["detalle"])
        self.assertEqual(rows["global"]["parado"], "indeterminado")

    def test_fallo_demostrado_prevalece_sobre_no_verificado(self):
        rc, rows = self.ejecutar(local="activo", esxi="encendida", clientes="inaccesible")
        self.assertNotEqual(rc, 0)
        self.assertEqual(rows["bastion_procesos"]["resultado"], "fallo")
        self.assertEqual(rows["clientes_procesos"]["resultado"], "no_verificado")
        self.assertEqual(rows["global"]["parado"], "no")
        self.assertEqual(rows["global"]["no_verificados"], 1)

    def test_error_remoto_pgrep_no_es_ausencia(self):
        rc, rows = self.ejecutar(esxi="encendida", clientes="error", sensor="error")
        self.assertNotEqual(rc, 0)
        self.assertEqual(rows["clientes_procesos"]["resultado"], "no_verificado")
        self.assertEqual(rows["sensor1_procesos_v2"]["resultado"], "no_verificado")
        self.assertEqual(rows["global"]["parado"], "indeterminado")

    def test_esxi_sin_acceso_con_fallo_demostrado(self):
        rc, rows = self.ejecutar(local="activo", esxi="inventario_error")
        self.assertNotEqual(rc, 0)
        self.assertEqual(rows["clientes_esxi"]["resultado"], "no_verificado")
        self.assertNotIn("clientes_procesos", rows)
        self.assertEqual(rows["global"]["parado"], "no")
        self.assertEqual(rows["global"]["fallos"], 1)
        self.assertEqual(rows["global"]["no_verificados"], 1)

    def test_identidad_ausente_ambigua_o_discordante(self):
        for caso in ("ausente", "ambiguo", "vmx_errado", "nombre_errado", "ilegible"):
            with self.subTest(caso=caso):
                rc, rows = self.ejecutar(esxi=caso)
                self.assertNotEqual(rc, 0)
                self.assertEqual(rows["clientes_esxi"]["resultado"], "no_verificado")
                self.assertNotIn("clientes_procesos", rows)
                self.assertEqual(rows["global"]["parado"], "indeterminado")

    def test_energia_inaccesible_o_ilegible(self):
        for caso in ("energia_error", "energia_ilegible"):
            with self.subTest(caso=caso):
                rc, rows = self.ejecutar(esxi=caso)
                self.assertNotEqual(rc, 0)
                self.assertEqual(rows["clientes_esxi"]["resultado"], "no_verificado")
                self.assertNotIn("clientes_procesos", rows)
                self.assertEqual(rows["global"]["parado"], "indeterminado")

    def test_error_systemctl_dc1_no_es_ausencia(self):
        rc, rows = self.ejecutar(dc1="error")
        self.assertNotEqual(rc, 0)
        self.assertEqual(rows["dc1_registro_dns"]["resultado"], "no_verificado")
        self.assertEqual(rows["global"]["parado"], "indeterminado")

    def test_error_systemctl_sensor_no_es_fallo_demostrado(self):
        rc, rows = self.ejecutar(sensor_servicios="error")
        self.assertNotEqual(rc, 0)
        self.assertEqual(rows["sensor1_v1_servicios"]["resultado"], "no_verificado")
        self.assertEqual(rows["global"]["parado"], "indeterminado")


if __name__ == "__main__":
    unittest.main()
