"""Prueba el calendario contra la guarda real y la asignación de metadatos."""
import json
import sys
import unittest
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "programas"))
import auditar_anclas
import generar_programas as gp


class TestPilotoExtraccion(unittest.TestCase):
    def test_historico_sin_anclas_y_nuevo_con_anclas_en_cada_condicion(self):
        viejo = json.loads((RAIZ / "evidencias/bloque4/piloto-guardas-2026-11-28/"
                            "piloto-30min-historico.json").read_text(encoding="utf-8"))
        anterior = auditar_anclas.auditar(viejo)
        self.assertEqual(anterior["min_anclas"], 0)
        self.assertTrue(all(f["anclas_max"] == 0 for f in anterior["por_bloque_perfil_nivel"]))

        nuevo = auditar_anclas.auditar(gp.piloto())
        self.assertEqual(nuevo["guarda_e1_s"], 230)
        self.assertEqual(nuevo["paso_s"], 10)
        self.assertEqual(len(nuevo["por_bloque_perfil_nivel"]), 114)
        # Incluye las fases 0..9 respecto al reloj absoluto y las fronteras de 14 bloques.
        self.assertGreaterEqual(nuevo["min_anclas"], 6)
        self.assertGreaterEqual(nuevo["min_p6_on"], 1)
        self.assertEqual(gp.captura()["duracion_s"], 176400)


if __name__ == "__main__":
    unittest.main()
