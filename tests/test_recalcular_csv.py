"""La reproducción registra redondeos mínimos sin admitir cambios semánticos."""
import unittest

from operacion.recalcular_desde_capturas import comparar_filas_features


class RecalcularCsvTest(unittest.TestCase):
    def test_un_ulp_se_registra_sin_perder_la_comparacion(self):
        cab = [["ejecucion", "ip", "ventana_fin", "n_paquetes_ventana", "http_method_entropy_60s"]]
        a = [["ID", "10.10.20.24", "2026-11-29T21:50:20+00:00", "3", "0.9975025463691152"]]
        b = [["ID", "10.10.20.24", "2026-11-29T21:50:20+00:00", "3", "0.9975025463691153"]]
        errores, redondeos = comparar_filas_features("filas.csv", cab, a, b)
        self.assertEqual(errores, [])
        self.assertEqual(len(redondeos), 1)
        self.assertEqual(redondeos[0]["columna"], "http_method_entropy_60s")
        self.assertEqual(redondeos[0]["laboratorio"], a[0][-1])
        self.assertEqual(redondeos[0]["recalculado"], b[0][-1])

    def test_cambio_material_y_control_siguen_fallando(self):
        cab = [["ventana_id", "n_paquetes_ventana", "http_method_entropy_60s"]]
        a = [["ID|ip|t", "3", "0.9975025463691152"]]
        for b in ([["ID|ip|t", "3", "0.9975035463691152"]],
                  [["ID|ip|t", "4", "0.9975025463691152"]],
                  [["ID|otra|t", "3", "0.9975025463691152"]]):
            with self.subTest(b=b):
                errores, redondeos = comparar_filas_features("entradas_if.csv", cab, a, b)
                self.assertTrue(errores)
                self.assertFalse(redondeos)

    def test_fila_ausente_no_se_tolera(self):
        cab = [["ventana_id", "http_method_entropy_60s"]]
        errores, redondeos = comparar_filas_features("entradas_if.csv", cab, [["ID|ip|t", "0.1"]], [])
        self.assertTrue(errores)
        self.assertFalse(redondeos)


if __name__ == "__main__":
    unittest.main()
