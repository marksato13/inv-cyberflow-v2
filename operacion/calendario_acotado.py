"""Contrato prospectivo exclusivo de la comprobacion, nunca de una hora."""
import math
import time

TIPO = 'comprobacion_acotada_v1'
REGLA = 'diagnostico_adquisicion_v3'
MAXIMO = 240
CAPTURA = (8, 200)
NTP = tuple(range(48, 161, 16))
DNS = tuple(range(48, 173, 4))
FIN_TANDA = 168
CIERRE = 210
TARDANZA = .05  # presupuesto de despacho; no es cota fisica ni umbral C10

def finitos(xs):
    return all(type(x) in (int, float) and math.isfinite(x) for x in xs)

def validar(plan):
    if (plan.get('tipo') != TIPO or plan.get('regla') != REGLA or
        plan.get('maximo_s') != MAXIMO or plan.get('captura_s') != list(CAPTURA) or
        plan.get('ntp_s') != list(NTP) or plan.get('dns_s') != list(DNS) or
        plan.get('fin_tanda_s') != FIN_TANDA or plan.get('cierre_s') != CIERRE or
        plan.get('tardanza_max_s') != TARDANZA or plan.get('reintentos') != 0 or
        plan.get('perfiles') is not False or plan.get('continuar_hora') is not False or
        not finitos([plan.get('t0')])):
        raise ValueError('contrato_acotado_invalido')
    a,b=CAPTURA
    if len(DNS)<30 or DNS[0]>a+(b-a)/4 or DNS[-1]<a+3*(b-a)/4:
        raise ValueError('cobertura_dns_planificada_insuficiente')
    return plan

class Reloj:
    def __init__(self, wall=None, mono=None, dormir=None):
        self.wall=wall or time.time; self.mono=mono or time.monotonic
        self.dormir=dormir or time.sleep
        self.w0=self.wall(); self.m0=self.mono()

    def esperar(self, epoch, limite):
        if not finitos([epoch,limite]) or epoch>=limite:
            raise ValueError('slot_fuera_de_plazo')
        while True:
            w,m=self.wall(),self.mono()
            if w>=limite or m-self.m0>=limite-self.w0:
                raise TimeoutError('plazo_absoluto_agotado')
            if abs((w-self.w0)-(m-self.m0))>TARDANZA:
                raise RuntimeError('reloj_calendario_discrepante')
            if w>=epoch:
                if w-epoch>TARDANZA:raise TimeoutError('slot_perdido_sin_recuperacion')
                return w
            self.dormir(min(.01,epoch-w))
