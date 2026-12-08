"""Pruebas de vinculo_temporal_v1 (calendario, inicio real, tramos y guardas)."""
import datetime as dt
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'operacion'))
import vinculo_temporal as V  # noqa: E402

D = 1796686680
PROG = dict(duracion_s=3600, bloques=[dict(id='B', inicio_s=0, fin_s=3600)],
            analisis_c10=[dict(id=f'T{i + 1}', inicio_s=720 * i, fin_s=720 * (i + 1)) for i in range(5)])


def utc(e):
    return dt.datetime.fromtimestamp(e, dt.timezone.utc).isoformat().replace('+00:00', 'Z')


class Vinculo(unittest.TestCase):
    def test_caso_historico_retraso_de_3_7_s(self):
        t0 = {'P4': D + 3.685}
        tx = [dict(perfil='P4', inicio_utc=utc(D + 3603.2))]        # t=3599.5 del generador
        r = V.vincular(D, PROG, t0, tx, D + 3600 + 3.7 + 130, D + 3604.1)
        self.assertTrue(r['ok'])
        self.assertEqual(r['perfil_tramo_real'], {'P4/T5': 1})
        self.assertEqual(r['perfil_tramo_si_se_usara_d'], {'P4/fuera': 1})

    def test_arranque_antes_de_d_o_tarde(self):
        self.assertFalse(V.vincular(D, PROG, {'P1': D - 1}, [], D + 4000, D + 3599)['guardas']['arranque_no_antes_de_d'])
        self.assertFalse(V.vincular(D, PROG, {'P1': D + 31}, [], D + 4000, D + 3631)['guardas']['arranque_en_plazo'])

    def test_dispersion_y_transaccion_tardia(self):
        r = V.vincular(D, PROG, {'P1': D + 1, 'P2': D + 4}, [dict(perfil='P1', inicio_utc=utc(D + 1 + 3600.2))],
                       D + 4000, D + 3604)
        self.assertFalse(r['guardas']['dispersion_perfiles'])
        self.assertFalse(r['guardas']['ninguna_transaccion_tras_duracion'])
        self.assertFalse(r['ok'])

    def test_captura_corta(self):
        r = V.vincular(D, PROG, {'P1': D + 1}, [], D + 3601 + 60, D + 3601)
        self.assertFalse(r['guardas']['captura_cubre_fin'])
        self.assertFalse(V.vincular(D, PROG, {'P1': D + 1}, [], None, D + 3601)['guardas']['captura_cubre_fin'])


if __name__ == '__main__':
    unittest.main()
