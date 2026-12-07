#!/usr/bin/env python3
"""Sonda NTP diagnÃƒÂ³stica con marcas TX_SCHED/RX del kernel Linux."""
import argparse
import json
import socket
import struct
import time

NTP_EPOCH = 2208988800
SO_TIMESTAMPING = 37
TX_SCHED = 1 << 8
RX_SOFTWARE = 1 << 3
SOFTWARE = 1 << 4


def ntp_sello(ns):
    s, n = divmod(ns, 1_000_000_000)
    return struct.pack("!II", s + NTP_EPOCH, (n << 32) // 1_000_000_000)


def ntp_leer(raw):
    s, f = struct.unpack("!II", raw)
    return s - NTP_EPOCH + f / 2**32


def kernel_sello(anc):
    for level, tipo, data in anc:
        if level == socket.SOL_SOCKET and tipo == SO_TIMESTAMPING and len(data) >= 48:
            ts = struct.unpack("@llllll", data[:48])
            if ts[0]:
                return ts[0] * 1_000_000_000 + ts[1]
    return None


def comparar_adquisiciones(a, b):
    lo = b[0] - a[2]
    hi = b[2] - a[0]
    wall = b[1] - a[1]
    residual = [wall-hi, wall-lo]
    # Conserva umbral histÃ³rico de 50 us; no inventa una cota fÃ­sica de deriva.
    estado = ("discontinuidad_demostrada" if residual[0] > 50_000 or residual[1] < -50_000
              else "insuficiente" if lo <= 0 or a[2]-a[0] > 50_000 or b[2]-b[0] > 50_000
              or residual[0] < -50_000 or residual[1] > 50_000 else "valida")
    return dict(estado=estado,delta_raw_intervalo_ns=[lo,hi],delta_realtime_ns=wall,
                residual_intervalo_ns=residual,limite_ns=50_000,
                deriva_fisica_justificada_ppm=None, salto_fisico_demostrado=None,
                alcance="exceso del umbral operativo no demuestra un salto fisico")


class Rechazo(ValueError):
    def __init__(self, motivo, evidencia):
        super().__init__(motivo)
        self.evidencia = evidencia


def una(s, ip, i, adquirir=None, regla="historica"):
    evidencia = {"i": i}
    try:
        return _una(s, ip, i, adquirir, evidencia, regla)
    except Exception as exc:
        evidencia['error_tipo'] = type(exc).__name__
        raise Rechazo(str(exc), evidencia) from exc


def recoger_tx(s, peticion, evidencia):
    """V3: drena una cola acotada; nunca atribuye por orden de llegada.

    Se conserva cada mensaje, incluido el de consultas anteriores. Mas de una
    marca para la misma peticion es ambigua (TX_SCHED puede marcar varias capas).
    No se vacia ni descarta la cola antes del envio. No modifica modos historicos.
    """
    filas = evidencia.setdefault("cola_tx", [])
    candidatos = []
    espera = s.gettimeout() if hasattr(s, "gettimeout") else .8
    vacia = False
    try:
        s.setblocking(False)
        for _ in range(50):
            try:
                paquete, anc, flags, origen = s.recvmsg(
                    512, 512, socket.MSG_ERRQUEUE | socket.MSG_DONTWAIT)
            except BlockingIOError:
                vacia = True
                if candidatos:
                    break
                time.sleep(.001)
                continue
            vacia = False
            coincide = len(paquete) >= len(peticion) and paquete.endswith(peticion)
            fila = dict(paquete_tx_hex=paquete.hex(), flags_tx=flags,
                        tx_kernel_ns=None, origen=None if origen is None else list(origen),
                        ancilares=[dict(nivel=a,tipo=b,datos_hex=c.hex()) for a,b,c in anc] if isinstance(anc,list) else anc,
                        consulta_actual=coincide)
            filas.append(fila)
            fila['tx_kernel_ns'] = kernel_sello(anc)
            if coincide:
                candidatos.append(fila)
        if not vacia:
            evidencia["asociacion_tx"] = "cola_no_agotada"
        elif len(candidatos) != 1:
            evidencia["asociacion_tx"] = "ambigua" if candidatos else "ausente"
        elif candidatos[0]["flags_tx"] & (socket.MSG_TRUNC | socket.MSG_CTRUNC):
            evidencia["asociacion_tx"] = "truncada"
        elif candidatos[0]["tx_kernel_ns"] is None:
            evidencia["asociacion_tx"] = "sin_marca"
        else:
            evidencia["asociacion_tx"] = "unica_por_peticion"
            evidencia.update({k: candidatos[0][k] for k in
                              ("paquete_tx_hex", "flags_tx", "tx_kernel_ns")})
    except OSError as exc:
        evidencia["asociacion_tx"] = "error_cola"
        evidencia["error_cola_tx"] = str(exc)
    finally:
        s.settimeout(espera)
    if evidencia.get("asociacion_tx") != "unica_por_peticion":
        evidencia["tx_kernel_ns"] = None


def _una(s, ip, i, adquirir, evidencia, regla):
    p = bytearray(48)
    p[0] = 0x23
    if adquirir is None:
        from adquirir_reloj import cargar, leer
        lib, fn = cargar()
        adquirir = lambda: leer(fn)
    antes = adquirir()
    antes_ns, antes_mono = antes[1], (antes[0]+antes[2])//2
    evidencia["adquisicion_inicio_ns"] = list(antes)
    p[40:48] = ntp_sello(antes_ns)
    evidencia.update(consulta_hex=bytes(p).hex(), destino=[ip,123], adquirente="nativo")
    evidencia["envio_bytes"] = s.sendto(p, (ip, 123))
    if regla == "diagnostico_adquisicion_v3":
        error_rx = None
        try:
            respuesta, anc_rx, flags_rx, origen = s.recvmsg(512, 512)
            evidencia.update(flags_rx=flags_rx, respuesta_hex=respuesta.hex(),
                             origen=None if origen is None else list(origen),
                             ancilares_rx=[dict(nivel=a,tipo=b,datos_hex=c.hex()) for a,b,c in anc_rx] if isinstance(anc_rx,list) else anc_rx)
            evidencia['rx_kernel_ns'] = kernel_sello(anc_rx)
            despues = adquirir()
            evidencia["adquisicion_fin_ns"] = list(despues)
        except Exception as exc:
            error_rx = exc
            evidencia['error_adquisicion'] = dict(tipo=type(exc).__name__,mensaje=str(exc))
        try:
            recoger_tx(s, bytes(p), evidencia)
        except Exception as exc:
            evidencia['error_recogida_tx'] = dict(tipo=type(exc).__name__,mensaje=str(exc))
            if error_rx is None:raise
        if error_rx is not None:raise error_rx
        despues_ns, despues_mono = despues[1], (despues[0]+despues[2])//2
    else:
        respuesta, anc_rx, flags_rx, origen = s.recvmsg(512, 512)
        evidencia["flags_rx"] = flags_rx
        evidencia["rx_kernel_ns"] = kernel_sello(anc_rx)
        evidencia.update(respuesta_hex=respuesta.hex(), origen=list(origen))
        despues = adquirir()
        despues_ns, despues_mono = despues[1], (despues[0]+despues[2])//2
        evidencia.update(adquisicion_fin_ns=list(despues),respuesta_hex=respuesta.hex(),
                         origen=list(origen),consulta_hex=bytes(p).hex())
    if regla == "diagnostico_adquisicion_v3":
        tx = evidencia.get("tx_kernel_ns")
    else:
        tx = None
        s.setblocking(False)
        try:
            for _ in range(50):
                try:
                    paquete_tx, anc_tx, flags_tx, _ = s.recvmsg(512, 512, socket.MSG_ERRQUEUE | socket.MSG_DONTWAIT)
                    evidencia.update(paquete_tx_hex=paquete_tx.hex(), flags_tx=flags_tx)
                    tx = kernel_sello(anc_tx)
                    evidencia["tx_kernel_ns"] = tx
                    if tx is not None:
                        break
                except BlockingIOError:
                    time.sleep(0.001)
        finally:
            s.settimeout(.8)
    rx = evidencia["rx_kernel_ns"]
    evidencia.update(t1_usuario_ns=antes_ns,t4_usuario_ns=despues_ns,
                     t1_raw_ns=antes_mono,t4_raw_ns=despues_mono,
                     bracket_inicio_ns=antes[2]-antes[0],bracket_fin_ns=despues[2]-despues[0],
                     diferencia_nominal_ns=(despues_ns-antes_ns)-(despues_mono-antes_mono),
                     tx_kernel_ns=tx,rx_kernel_ns=rx,
                     comparacion_relojes=comparar_adquisiciones(antes, despues))
    if regla == "diagnostico_adquisicion_v3":
        from diagnostico_ntp import validar, APTO
        resultado = validar(evidencia, ip)
        evidencia.update(resultado)
        if resultado['estado_adquisicion'] != APTO:
            raise ValueError(';'.join(resultado['motivos']))
        return resultado
    if regla != "historica":
        raise ValueError("regla de sonda desconocida")
    if tx is None or rx is None:
        raise ValueError("marca TX=%s RX=%s software ausente" %
                         (tx is None, rx is None))
    if evidencia["comparacion_relojes"]["estado"] != "valida":
        raise ValueError("comparacion_relojes:" + evidencia["comparacion_relojes"]["estado"])
    if not (antes_ns <= tx <= rx <= despues_ns):
        raise ValueError("orden de marcas local invÃƒÂ¡lido")
    if origen[0] != ip or len(respuesta) < 48 or respuesta[0] & 7 != 4:
        raise ValueError("respuesta NTP invÃƒÂ¡lida")
    if respuesta[1] == 0:
        raise ValueError("KoD NTP %s" % respuesta[12:16].decode("ascii", "replace"))
    if respuesta[0] >> 6 == 3 or not 1 <= respuesta[1] <= 15:
        raise ValueError("leap/stratum NTP invÃƒÂ¡lido")
    if respuesta[24:32] != p[40:48]:
        raise ValueError("originate no coincide")
    if respuesta[32:40] == bytes(8) or respuesta[40:48] == bytes(8):
        raise ValueError("receive/transmit ausente")
    t2, t3 = ntp_leer(respuesta[32:40]), ntp_leer(respuesta[40:48])
    t1, t4 = tx / 1e9, rx / 1e9
    if t3 < t2 or t3-t2 > .1:
        raise ValueError("procesamiento NTP invÃƒÂ¡lido")
    rtt = (t4-t1)-(t3-t2)
    if rtt < 0 or rtt > .8:
        raise ValueError("retardo NTP invÃƒÂ¡lido")
    lower, upper = (t3-t4)*1000, (t2-t1)*1000
    return {**evidencia, "i": i, "t1_kernel": t1, "t2": t2, "t3": t3, "t4_kernel": t4,
            "t1_usuario": antes_ns/1e9, "t4_usuario": despues_ns/1e9,
            "t1_usuario_ns": antes_ns, "t1_raw_ns": antes_mono,
            "t4_usuario_ns": despues_ns, "t4_raw_ns": despues_mono,
            "mitad_local_epoch": (t1+t4)/2,
            "intervalo_offset_ms": [lower, upper],
            "offset_servidor_menos_cliente_ms": (lower+upper)/2,
            "retardo_red_ms": rtt*1000, "incertidumbre_red_ms": rtt*500,
            "stratum": respuesta[1], "leap": respuesta[0] >> 6,
            "refid_hex": respuesta[12:16].hex()}


def medir(host, n, intervalo, espera, inicio_epoch=None, regla="historica"):
    ip = socket.gethostbyname(host)
    muestras = []
    if inicio_epoch is not None:
        demora = inicio_epoch-time.time()
        if demora > 0:
            time.sleep(demora)
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
        s.settimeout(espera)
        s.setsockopt(socket.SOL_SOCKET, SO_TIMESTAMPING,
                     TX_SCHED | RX_SOFTWARE | SOFTWARE)
        for i in range(n):
            try:
                muestras.append(una(s, ip, i, regla=regla))
            except (OSError, ValueError) as exc:
                fila = {**getattr(exc, "evidencia", {}), "i": i, "error": str(exc)}
                muestras.append(fila)
                q = bytes.fromhex(fila.get("respuesta_hex", ""))
                if (regla == "diagnostico_adquisicion_v3" and len(q) >= 16
                        and q[1] == 0 and q[12:16] == b"RATE"):
                    # No seguir a la misma tasa tras KoD. El plan no se reduce:
                    # los slots restantes quedan explicitamente sin adquirir.
                    muestras.extend({"i": j, "error": "no_adquirida_tras_RATE",
                                     "regla": regla, "adquirida": False}
                                    for j in range(i+1, n))
                    break
            if i+1 < n:
                time.sleep(intervalo)
    validas = [x for x in muestras if "error" not in x]
    return {"origen": socket.gethostname(), "referencia": ip,
            "metodo": "NTP t1 TX_SCHED y t4 RX_SOFTWARE, SO_TIMESTAMPING; sin ajuste",
            "muestras": muestras, "validas": len(validas),
            "mejor_retardo": min(validas, key=lambda x: x["retardo_red_ms"]) if validas else None}


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("host")
    p.add_argument("--muestras", type=int, default=8)
    p.add_argument("--intervalo", type=float, default=1.1)
    p.add_argument("--espera", type=float, default=.8)
    p.add_argument("--inicio-epoch", type=float)
    p.add_argument("--regla", choices=("historica", "diagnostico_adquisicion_v3"), default="historica")
    a = p.parse_args()
    print(json.dumps(medir(a.host, a.muestras, a.intervalo, a.espera,
                          a.inicio_epoch, a.regla), indent=2))
