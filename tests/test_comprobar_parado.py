"""El comprobador no interpreta una máquina inaccesible como ausencia de V2."""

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
    def ejecutar(self, clientes):
        with tempfile.TemporaryDirectory() as tmp:
            binario = Path(tmp) / "bin"
            binario.mkdir()
            ssh = binario / "ssh"
            ssh.write_text(
                "#!/bin/sh\n"
                "case \" $* \" in\n"
                "  *' sensor1 '*) printf 'NINGUNO\\n--\\nactive active active \\nnot-found\\n0\\nVERSION\\n';;\n"
                "  *' clientes '*)\n"
                "    case \"$CF_TEST_CLIENTES\" in\n"
                "      inaccesible) echo 'No route to host' >&2; exit 255;;\n"
                "      activo) echo '123 clientes_lab_v2';;\n"
                "      *) echo NINGUNO;;\n"
                "    esac;;\n"
                "  *' srvdmz '*) echo NINGUNO;;\n"
                "  *' dcadmin@10.10.10.20 '*) echo 0;;\n"
                "  *) exit 2;;\n"
                "esac\n"
            )
            ssh.chmod(0o755)
            pgrep = binario / "pgrep"
            pgrep.write_text("#!/bin/sh\nexit 1\n")
            pgrep.chmod(0o755)
            env = os.environ.copy()
            env.update(HOME=tmp, PATH=f"{binario}:{env['PATH']}", CF_TEST_CLIENTES=clientes)
            result = subprocess.run(["bash", str(SCRIPT)], env=env, text=True, capture_output=True)
            rows = [json.loads(line) for line in result.stdout.splitlines()]
            return result.returncode, {row.get("comprobacion", "global"): row for row in rows}

    def test_inaccesible_es_indeterminado(self):
        rc, rows = self.ejecutar("inaccesible")
        self.assertNotEqual(rc, 0)
        self.assertEqual(rows["clientes_procesos"]["resultado"], "no_verificado")
        self.assertEqual(rows["global"]["parado"], "indeterminado")
        self.assertEqual(rows["global"]["no_verificados"], 1)

    def test_accesible_sin_v2(self):
        rc, rows = self.ejecutar("limpio")
        self.assertEqual(rc, 0)
        self.assertEqual(rows["clientes_procesos"]["resultado"], "ok")
        self.assertEqual(rows["global"]["parado"], "si")

    def test_proceso_demostrado_falla(self):
        rc, rows = self.ejecutar("activo")
        self.assertNotEqual(rc, 0)
        self.assertEqual(rows["clientes_procesos"]["resultado"], "fallo")
        self.assertEqual(rows["global"]["parado"], "no")


if __name__ == "__main__":
    unittest.main()
