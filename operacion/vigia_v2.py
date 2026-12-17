#!/usr/bin/env python3
"""Vigía del bastión: permiso, fin dinámico y supervisión."""
from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import re
import shlex
import subprocess
import sys
import tempfile
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import suricata_stats  # noqa: E402
import control_temporal_c10  # noqa: E402

CONDICIONES = {
    "PARADA": ("archivador_no_ok", "latido_viejo", "estado_inaccesible", "enlace_invalido", "espacio", "aislamiento_v1"),
    "INVALIDACION": {"output_drops": "perdida_antes_sensor",
                     "kernel_drops": "perdida_en_sensor", "reinicio_suricata": "perdida_en_sensor",
                     "hueco_eve": "perdida_en_sensor",
                     "hueco_pcap": "perdida_en_sensor", "desfase_reloj": "desfase_reloj",
                     "aislamiento_v1": "contaminacion_v1",
                     "tiempo_c10": "diagnostico_temporal_invalido"},
}


def ejecutar(orden: list[str]) -> str:
    if orden and orden[0] == "ssh":
        orden = ["ssh", "-n", "-o", "BatchMode=yes", "-o", "StrictHostKeyChecking=yes", "-o", "ConnectTimeout=8"] + orden[1:]
    r = subprocess.run(orden, capture_output=True, text=True, timeout=20)
    if r.returncode:
        raise RuntimeError("%s: %s" % (r.returncode, r.stderr.strip()))
    return r.stdout


def epoch(utc: str) -> float:
    return dt.datetime.fromisoformat(utc.replace("Z", "+00:00")).timestamp()


def leer_stats(raw: str) -> dict:
    """Último evento stats de la EVE dedicada. Distingue (nunca convierte un dato ausente en 0):
    presente (kernel_drops leído, puede ser 0), ausente (evento stats sin capture.kernel_drops) y
    sin_stats (ningún evento stats en lo leído). La lectura fallida y la obsoleta (muestra más vieja
    que suricata_stats.ANTIGUEDAD_MAXIMA_S) las registra supervision()."""
    for linea in reversed(raw.splitlines()):
        try:
            reg = json.loads(linea)
        except ValueError:
            continue
        if reg.get("event_type") != "stats":
            continue
        s = reg.get("stats") if isinstance(reg.get("stats"), dict) else {}
        cap = s.get("capture") if isinstance(s.get("capture"), dict) else {}
        kd, kp = cap.get("kernel_drops"), cap.get("kernel_packets")
        return {"kernel_drops_estado": "presente" if isinstance(kd, int) else "ausente",
                "kernel_drops": kd if isinstance(kd, int) else None,
                "kernel_packets": kp if isinstance(kp, int) else None,
                "suricata_uptime_s": s.get("uptime"), "stats_timestamp": reg.get("timestamp")}
    return {"kernel_drops_estado": "sin_stats", "kernel_drops": None}


def ultimo_kernel_drops(raw: str) -> int | None:
    return leer_stats(raw)["kernel_drops"]


def aislamiento(raw: str, campos: tuple[str, ...]) -> dict:
    """Lectura estructurada: una salida parcial deja campos desconocidos, nunca los vuelve cero."""
    return {k: (int(m.group(1)) if (m := re.search(r"^%s (\d+)$" % k, raw, re.M)) else None)
            for k in campos}


def enlace(raw: str) -> tuple[bool | None, int | None]:
    # Un destino de SPAN se ve como «is up, line protocol is down (monitoring)»: es el estado
    # normal. Inválido = interfaz caída o protocolo caído sin «(monitoring)», o no 1000 Full.
    interfaz = re.search(r"^\S+ is (up|down|administratively down)", raw, re.I | re.M)
    protocolo = re.search(r"line protocol is (up|down)( \(monitoring\))?", raw, re.I)
    velocidad = re.search(r"Full-duplex,\s*1000Mb/s", raw, re.I)
    drops = re.search(r"output drops:\s*(\d+)|(\d+)\s+output drops", raw, re.I)
    if not (interfaz and protocolo):
        valido = None
    else:
        proto_ok = protocolo.group(1).lower() == "up" or bool(protocolo.group(2))
        valido = interfaz.group(1).lower() == "up" and proto_ok and bool(velocidad)
    return valido, int(drops.group(1) or drops.group(2)) if drops else None


class Vigia:
    def __init__(self, a, ejecutor=ejecutar, reloj=time.time, dormir=time.sleep, monotono=time.monotonic):
        self.a, self.ejecutor, self.reloj, self.dormir = a, ejecutor, reloj, dormir
        self.fallos = 0
        self.detenido = False
        self.hasta_escrito = False
        self.proxima_supervision = 0
        self.previos = {}
        self.ultimo_control = None
        self.ultimo_control_temporal = None
        self.inicio_vigia = None
        self.fin_archivador = None
        self.presupuesto_fallos = {}
        self.presupuesto_remediacion = {}
        self.monotono = monotono

    def presupuesto_vivo(self, plan, resultado):
        import presupuesto_vivo as pv

        if self.inicio_vigia is None:
            self.inicio_vigia = self.reloj() - 600
            ident = getattr(self.a, "ejecucion", "")
            if re.fullmatch(r"V2-C49-[0-9]{8}T[0-9]{6}Z", ident):
                inicio = dt.datetime.strptime(ident, "V2-C49-%Y%m%dT%H%M%SZ")
                self.inicio_vigia = min(self.inicio_vigia, inicio.replace(tzinfo=dt.timezone.utc).timestamp())
        ahora = self.monotono()
        anterior = self.presupuesto_fallos
        fallos = {}
        razones = []
        alertas = resultado.setdefault("alertas", [])
        fondos = {a["montaje"] for a in alertas if a["motivo"] == "crecimiento_no_atribuido"}
        por_montaje = {razon.split(":", 1)[0]: razon for razon in resultado["razones"]}
        for m in plan["montajes"]:
            key = m["id"]
            detalle = resultado.get("montajes", {}).get(key)
            if detalle is None:
                motivo = por_montaje.get(key, key + ":medicion_ausente")
            else:
                libre, reserva = detalle["libre"], detalle["reserva"]
                motivo = None
                cerca = libre < reserva + plan["max_hueco_s"] * m["max_consumo_bytes_s"]
                if libre < reserva or ((cerca or key in fondos) and
                                       ahora - self.presupuesto_remediacion.get(key, -float("inf"))
                                       >= pv.TOLERANCIA_MEDICION_S):
                    self.presupuesto_remediacion[key] = ahora
                    try:
                        remediacion = pv.remediar(m, self.ejecutor, self.inicio_vigia)
                    except Exception as exc:
                        remediacion = dict(error=type(exc).__name__)
                    detalle["remediacion"] = remediacion
                    self.registrar("remediacion_presupuesto", montaje=key, **remediacion)
                    try:
                        libre = pv.medir_libre(m, self.ejecutor)
                    except Exception as exc:
                        motivo = key + ":medicion_posremediacion_invalida"
                        detalle["error_posremediacion"] = type(exc).__name__
                    else:
                        detalle["libre_posremediacion"] = libre
                        if libre < reserva:
                            razones.append(key + ":reserva_real_insuficiente")
            if motivo is not None:
                desde = anterior.get(key, ahora)
                fallos[key] = desde
                duracion = ahora - desde
                alertas.append(dict(montaje=key, motivo=motivo.split(":", 1)[1], duracion_s=duracion))
                if duracion > pv.TOLERANCIA_MEDICION_S:
                    razones.append(motivo)
        self.presupuesto_fallos = fallos
        resultado.update(ok=not razones, razones=razones)
        return resultado

    def control_temporal(self) -> bool:
        directorio = getattr(self.a, "control_tiempo_dir", None)
        if not directorio:
            return True
        ahora = self.reloj()
        resultado = control_temporal_c10.comprobar(Path(directorio), ahora=ahora)
        if not resultado["ok"]:
            self.registrar("control_temporal_fallido", **resultado)
            self.invalidar("tiempo_c10", self.ultimo_control_temporal or ahora, ahora,
                           motivo=resultado["motivo"], evidencia=resultado["evidencia"],
                           detalle=resultado["detalle"])
            self.parar("tiempo_c10_" + resultado["motivo"])
            return False
        if resultado.get("conforme_observacional") is False:
            self.registrar("control_temporal_pendiente", **resultado)
        self.ultimo_control_temporal = ahora
        return True

    def registrar_archivo(self, nombre: str, **datos) -> None:
        datos["utc"] = dt.datetime.fromtimestamp(self.reloj(), dt.timezone.utc).isoformat()
        with open(Path(self.a.registro).with_name(nombre), "a", encoding="utf-8") as f:
            f.write(json.dumps(datos, sort_keys=True) + "\n")

    def registrar(self, tipo: str, **datos) -> None:
        self.registrar_archivo(Path(self.a.registro).name, tipo=tipo, **datos)

    def parar(self, motivo: str) -> None:
        self.detenido = True
        orden = ["ssh", "clientes", "python3 %s parar --ejecucion %s --motivo %s" %
                 (shlex.quote(self.a.v2ctl_remoto), shlex.quote(self.a.ejecucion), shlex.quote(motivo))]
        try:
            self.ejecutor(orden)
            self.registrar("parada", motivo=motivo)
        except Exception as e:
            self.registrar("parada_fallida", motivo=motivo, error=str(e))

    def consultar_fin(self) -> None:
        if self.hasta_escrito:
            return
        try:
            raw = self.ejecutor(["ssh", "clientes", "python3 %s estado --ejecucion %s --json" %
                                 (shlex.quote(self.a.v2ctl_remoto), shlex.quote(self.a.ejecucion))])
            estado = json.loads(raw)
            if not estado.get("terminado"):
                return
            fin = epoch(estado["fin_utc"])
            hasta = fin + getattr(self.a, "margen_fin_s", 120)
            remoto = shlex.quote(getattr(self.a, "hasta_remoto",
                str(Path(self.a.estado_remoto).with_name("HASTA_EPOCH"))))
            orden = "printf '%%s\\n' %s > %s.tmp && mv %s.tmp %s" % (
                shlex.quote(str(hasta)), remoto, remoto, remoto)
            self.ejecutor(["ssh", "sensor1", orden])
            self.registrar("fin_generador_real", fin_epoch=fin, estado=estado.get("estado"))
            self.registrar("hasta_escrito", hasta_epoch=hasta)
            self.hasta_escrito = True
        except Exception as e:
            self.registrar("fin_pendiente", error=str(e))

    def invalidar(self, condicion: str, desde: float, hasta: float, **datos) -> None:
        self.registrar_archivo("invalidaciones.jsonl", condicion=condicion,
            categoria=CONDICIONES["INVALIDACION"][condicion], desde_epoch=desde,
            hasta_epoch=hasta, **datos)

    def supervision(self, estado: dict, *, revision_c13=None) -> bool:
        # Entrada solo desde el banco de revisión. No seleccionable por el lanzador.
        if revision_c13 is not None and type(self) is not VigiaRevisionC13:
            raise ValueError("revisión fuera del banco")
        ahora = self.reloj()
        if ahora < self.proxima_supervision:
            return True
        self.proxima_supervision = ahora + getattr(self.a, "supervision_cada_s", 300)
        desde = self.ultimo_control if self.ultimo_control is not None else ahora
        self.ultimo_control = ahora
        reg = {"desde_epoch": desde, "hasta_epoch": ahora}
        try:
            reg["enlace_valido"], reg["output_drops"] = enlace(
                self.ejecutor(["ssh", "sw-core-stack", "show interfaces GigabitEthernet2/0/19"]))
        except Exception as e:
            reg["enlace_error"] = str(e)
        try:
            # Se filtra EN Sensor1 y solo viaja la última línea stats: traer 2000 líneas (~1 MB)
            # al bastión cruza el cortafuegos, el espejo la ve dos veces y desbordaba Gi2/0/19
            # (prueba B1 del 25-nov: R1 sin filtrar 4/5 con descartes; R2 filtrada 0/5).
            reg.update(leer_stats(self.ejecutor(
                ["ssh", "sensor1", "tail -n 2000 /var/log/suricata/v2/eve.json"
                 " | grep -F '\"event_type\":\"stats\"' | tail -n 1"])))
        except Exception as e:
            reg["eve_error"] = str(e)
            reg["kernel_drops_estado"] = "lectura_fallida"
            reg["kernel_drops"] = None
        # Antigüedad: la última muestra debe tener como mucho ANTIGUEDAD_MAXIMA_S (2 intervalos de
        # stats + latencia). Más vieja = la salida de stats se detuvo: el valor no describe el
        # presente y no se usa (queda en kernel_drops_leido), nunca se toma como «sin descartes».
        if reg.get("kernel_drops_estado") == "presente" and reg.get("stats_timestamp"):
            try:
                edad = ahora - suricata_stats.epoch(reg["stats_timestamp"])
            except ValueError:
                edad = None
            reg["stats_antiguedad_s"] = None if edad is None else round(edad, 3)
            if edad is None or edad > suricata_stats.ANTIGUEDAD_MAXIMA_S:
                reg["kernel_drops_leido"] = reg["kernel_drops"]
                reg["kernel_drops_estado"], reg["kernel_drops"] = "obsoleta", None
        # Sin uptime no se puede verificar la continuidad (un reinicio podría ocultar descartes): la
        # lectura no completa la supervisión. Un aumento de kernel_drops sigue siendo pérdida
        # demostrada y se invalida abajo con kernel_drops_leido.
        if reg.get("kernel_drops_estado") == "presente" and not isinstance(reg.get("suricata_uptime_s"), (int, float)):
            reg["kernel_drops_leido"] = reg["kernel_drops"]
            reg["kernel_drops_estado"], reg["kernel_drops"] = "sin_uptime", None
        # Continuidad: entre dos lecturas el uptime debe avanzar lo que avanzan sus marcas de tiempo.
        up, ts = reg.get("suricata_uptime_s"), reg.get("stats_timestamp")
        up0, ts0 = self.previos.get("suricata_uptime_s"), self.previos.get("stats_timestamp")
        salto = False
        if isinstance(up, (int, float)) and isinstance(up0, (int, float)) and ts and ts0:
            try:
                salto = abs((up - up0) - (suricata_stats.epoch(ts) - suricata_stats.epoch(ts0))) > suricata_stats.TOLERANCIA_UPTIME_S
            except ValueError:
                salto = False
        # Reinicio de Suricata: uptime o kernel_packets retroceden y los contadores vuelven a 0. Se
        # invalida el tramo (pérdida no cuantificable) y la base de comparación pasa a la lectura
        # nueva: sin esto, descartes posteriores por debajo del valor previo quedarían ocultos.
        up, kp = reg.get("suricata_uptime_s"), reg.get("kernel_packets")
        up0, kp0 = self.previos.get("suricata_uptime_s"), self.previos.get("kernel_packets")
        if salto or (up is not None and up0 is not None and up < up0) or (kp is not None and kp0 is not None and kp < kp0):
            reg["suricata_reinicio"] = True
            self.invalidar("reinicio_suricata", desde, ahora, uptime_anterior=up0, uptime_nuevo=up,
                           kernel_packets_anterior=kp0, kernel_packets_nuevo=kp)
            self.previos.pop("kernel_drops", None)
        for k in ("suricata_uptime_s", "kernel_packets", "stats_timestamp"):
            if reg.get(k) is not None:
                self.previos[k] = reg[k]
        reg["libre_gb"] = estado.get("libre_gb")
        for host in ("sensor1", "clientes"):
            try:
                antes = self.reloj()
                remoto = float(self.ejecutor(["ssh", host, "date +%s.%N"]).strip())
                despues = self.reloj()
                reg["desfase_" + host + "_s"] = remoto - (antes + despues) / 2
            except Exception as e:
                reg["reloj_" + host + "_error"] = str(e)
        reg["eve_huecos"] = estado.get("eve_huecos")
        reg["pcap_huecos"] = estado.get("pcap_huecos")
        # C13 prolongado: las instantáneas inicial y final no detectan un cambio transitorio.
        # Estas consultas son de solo lectura, pequeñas y se hacen con la supervisión de 300 s.
        if revision_c13 is not None:
            import revision_c13 as banco
            plan, serie = revision_c13
            decision = banco.evaluar(plan, serie, "vigia")
            reg["revision_c13"] = dict(decision=decision, recibo=serie[-1] if serie else None)
            self.registrar_archivo("supervision.jsonl", **reg)
            if decision["estado"] != "compatible":
                if decision["fallos"]:
                    self.invalidar("aislamiento_v1", desde, ahora, detalle=decision)
                self.parar("c13_" + decision["estado"])
                return False
            return True
        if getattr(self, "c13_sha", None):
            import c13_operativo
            try:
                acuse = c13_operativo.tomar(Path(self.a.registro).parent, self.a.ejecucion,
                                             self.c13_sha, "vigia", self.ejecutor)
            except Exception as exc:
                acuse = c13_operativo.estado([type(exc).__name__], [])
            reg["c13_operativo"] = acuse
            if acuse["estado"] != "compatible":
                self.registrar_archivo("supervision.jsonl", **reg)
                if acuse["fallos"]:
                    self.invalidar("aislamiento_v1", desde, ahora, detalle=acuse)
                self.parar("aislamiento_v1" if acuse["fallos"] else "c13_no_verificado")
                return False
            aislamiento_v1 = {}
        elif getattr(self.a, "contencion_v10", False):
            import aislamiento_c13
            aislamiento_v1, reg["recibos_c13"] = aislamiento_c13.recoger(self.ejecutor)
        else:
            # Conservar el tratamiento de los modos históricos.
            aislamiento_v1 = {}
            try:
                raw = self.ejecutor(["ssh", "srvdmz",
                    'for s in limitados bloqueados; do x=$(sudo -n nft list set inet cyberflow_dmz "$s") || exit 1; '
                    'echo "srvdmz_$s $(printf %s "$x" | grep -c elements)"; done; '
                    'x=$(systemctl cat ppi-enforce-agent-v2-dmz) || exit 1; '
                    'echo "agente_aplicar $(printf %s "$x" | grep "^ExecStart=/" | grep -c -- --aplicar)"'])
                aislamiento_v1.update(aislamiento(raw, ("srvdmz_limitados", "srvdmz_bloqueados", "agente_aplicar")))
            except Exception as e:
                reg["aislamiento_srvdmz_error"] = str(e)
            try:
                raw = self.ejecutor(["ssh", "dcadmin@10.10.10.20",
                                     'x=$(sudo -n nft list ruleset) || exit 1; '
                                     'if [ -z "$x" ]; then echo "dc1_nft_lineas 0"; '
                                     'else echo "dc1_nft_lineas $(printf "%s\n" "$x" | wc -l)"; fi'])
                aislamiento_v1.update(aislamiento(raw, ("dc1_nft_lineas",)))
            except Exception as e:
                reg["aislamiento_dc1_error"] = str(e)
        if "c13_operativo" not in reg:
            reg["aislamiento_v1"] = aislamiento_v1
        self.registrar_archivo("supervision.jsonl", **reg)
        if any(isinstance(v, int) and v > 0 for v in aislamiento_v1.values()):
            self.invalidar("aislamiento_v1", desde, ahora, valores=aislamiento_v1)
            self.parar("aislamiento_v1")
            return False
        for campo, condicion in (("output_drops", "output_drops"), ("kernel_drops", "kernel_drops"),
                                 ("eve_huecos", "hueco_eve"), ("pcap_huecos", "hueco_pcap")):
            valor, anterior = reg.get(campo), self.previos.get(campo)
            if anterior is None and campo in ("eve_huecos", "pcap_huecos"):
                anterior = 0
            if valor is not None and anterior is not None and valor > anterior:
                self.invalidar(condicion, desde, ahora, anterior=anterior, nuevo=valor)
            if valor is not None:
                self.previos[campo] = valor
        leido, anterior = reg.get("kernel_drops_leido"), self.previos.get("kernel_drops")
        if reg.get("kernel_drops_estado") == "sin_uptime" and leido is not None:
            if anterior is not None and leido > anterior:
                self.invalidar("kernel_drops", desde, ahora, anterior=anterior, nuevo=leido, sin_uptime=True)
            self.previos["kernel_drops"] = leido
        for host in ("sensor1", "clientes"):
            desfase = reg.get("desfase_" + host + "_s")
            if desfase is not None and abs(desfase) > 1:
                self.invalidar("desfase_reloj", desde, ahora, host=host, desfase_s=desfase)
        if reg.get("enlace_valido") is False:
            self.parar("enlace_invalido")
            return False
        if (not getattr(self.a, "contencion_v10", False) and reg["libre_gb"] is not None
                and reg["libre_gb"] < getattr(self.a, "libre_minimo_gb", 4)):
            self.parar("espacio")
            return False
        return True

    def drenaje_presupuesto(self, plan):
        maximo = plan["drenaje_max_s"]
        paso = min(getattr(self.a, "cada", 10), maximo)
        limite = self.reloj() + maximo
        intentos = max(1, int(maximo / paso) + 1)
        for _ in range(intentos):
            try:
                estado = json.loads(self.ejecutor(["ssh", "sensor1", "cat " + shlex.quote(self.a.estado_remoto)]))
                if estado.get("estado") in ("terminado", "fallo"):
                    ruta = str(Path(self.a.estado_remoto).with_name("manifiesto.json"))
                    manifiesto = json.loads(self.ejecutor(["ssh", "sensor1", "cat " + shlex.quote(ruta)]))
                    if manifiesto.get("ejecucion") != self.a.ejecucion or manifiesto.get("estado") not in ("completa","incompleta"):
                        raise ValueError("manifiesto_ajeno_o_invalido")
                    if getattr(self.a,"contencion_v10",False):
                        ruta = str(Path(self.a.estado_remoto).with_name("contencion.json"))
                        recibo = json.loads(self.ejecutor(["ssh","sensor1","cat "+shlex.quote(ruta)]))
                        if (recibo.get("ejecucion")!=self.a.ejecucion or recibo.get("confirmado") is not True
                                or type(recibo.get("rc")) is not int):
                            raise ValueError("fin_sin_confirmar")
                        self.registrar_archivo("drenaje-presupuesto.jsonl",recibo=recibo)
                    self.registrar_archivo("drenaje-presupuesto.jsonl", finalizado=True,
                                           estado=manifiesto.get("estado"), motivo=manifiesto.get("motivo"))
                    return True
                import presupuesto_vivo as pv
                actual,r = pv.ciclo(plan,self.ejecutor,getattr(self,"presupuesto_previo",None),self.reloj)
                self.presupuesto_previo = actual
                self.registrar_archivo("drenaje-presupuesto.jsonl", finalizado=False, **r)
            except Exception as e:
                self.registrar_archivo("drenaje-presupuesto.jsonl", finalizado=False, error=type(e).__name__)
            if self.reloj() >= limite:
                break
            self.dormir(paso)
        self.registrar("drenaje_no_confirmado", plazo_s=maximo)
        return False

    def presupuesto(self):
        ruta = getattr(self.a, "presupuesto_plan", None)
        v10 = getattr(self.a,"contencion_v10",False)
        if not ruta and not v10:
            return True  # historicos: el lanzador definitivo exige plan antes de cualquier efecto
        import presupuesto_vivo as pv
        actual = {}
        plan = None
        try:
            import hashlib
            raw = Path(ruta).read_bytes()
            esperado = getattr(self.a, "presupuesto_sha256", None)
            if v10 and not esperado:
                raise ValueError("falta_huella_v10")
            if esperado and hashlib.sha256(raw).hexdigest() != esperado:
                raise ValueError("plan_cambiado")
            plan = pv.validar(json.loads(raw))
            if v10:
                import fases_v2
                fases_v2.contrato(plan,fases_v2.PROGRAMA)
                if "c13" in plan:
                    if (plan.get("ejecucion") != self.a.ejecucion or plan.get("autoriza_captura") is not True
                            or getattr(self.a, "supervision_cada_s", 300) != fases_v2.POLITICA_C13["periodo_s"]):
                        raise ValueError("contrato_c13")
                    self.c13_sha = esperado
            if v10:
                actual,r = pv.ciclo(plan,self.ejecutor,getattr(self,"presupuesto_previo",None),self.reloj,vivo=True)
                r = self.presupuesto_vivo(plan, r)
            else:
                actual,r = pv.ciclo(plan,self.ejecutor,getattr(self,"presupuesto_previo",None),self.reloj)
        except Exception as e:
            r = dict(ok=False, razones=["medicion_o_plan_ausente:" + type(e).__name__])
        self.presupuesto_previo = actual
        self.registrar_archivo("presupuesto.jsonl", **r)
        for alerta in r.get("alertas", []):
            self.registrar("alerta_presupuesto", **alerta)
        if r["ok"]:
            return True
        motivo = "presupuesto:" + ",".join(r["razones"])
        # Primero generacion; aun con fallo de transporte se solicita conservar el archivo.
        self.parar(motivo)
        generacion_confirmada = False
        # Sin canal de parada, el supervisor deja de recibir permiso. No cerrar
        # el archivador antes de confirmar que cesaron TODOS los generadores.
        espera = plan.get("generacion_confirmacion_s", 150) if plan else 150
        intervalo = min(getattr(self.a, "cada", 10), espera)
        for intento in range(max(1, int(espera / intervalo) + 1)):
            try:
                orden_estado = "python3 %s estado --ejecucion %s --json" % (
                    shlex.quote(self.a.v2ctl_remoto), shlex.quote(self.a.ejecucion))
                estado_fin = json.loads(self.ejecutor(["ssh", "clientes", orden_estado]))
                generacion_confirmada = estado_fin.get("terminado") is True
                if generacion_confirmada:
                    break
            except Exception as e:
                self.registrar("parada_generacion_no_confirmada", error=type(e).__name__)
            if intento < int(espera / intervalo):
                self.dormir(intervalo)
        parada_archivo = False
        try:
            ruta_parar = str(Path(self.a.estado_remoto).with_name("PARAR"))
            if generacion_confirmada:
                self.ejecutor(["ssh", "sensor1", "touch " + shlex.quote(ruta_parar)])
                parada_archivo = True
            else:
                self.registrar("archivo_conservado_activo", motivo="generacion_sin_confirmar; intervencion_requerida")
        except Exception as e:
            self.registrar("parada_archivo_fallida", error=type(e).__name__)
        archivo_finalizado = self.drenaje_presupuesto(plan) if plan is not None and parada_archivo else False
        self.registrar_archivo("parada-presupuesto.jsonl", motivo=motivo, archivo_finalizado=archivo_finalizado,
                               archivo_solicitado=parada_archivo,
                               generacion_confirmada=generacion_confirmada,
                               nota="Solicitud no equivale a confirmacion de parada; conservar manifiestos y comprobar procesos")
        return False

    def paso(self) -> bool:
        if self.detenido:
            return False
        if not self.presupuesto():
            return False
        if getattr(self.a,"contencion_v10",False):
            ref = Path(self.a.registro).with_name("referencias.jsonl")
            try:
                viable = (not ref.with_name("referencia-fallida").exists()
                          and 0 <= self.reloj()-ref.stat().st_mtime <= 90)
            except OSError:
                viable = False
            if not viable:
                self.parar("referencias_fuera_de_alcance")
                return False
        try:
            estado = json.loads(self.ejecutor(
                ["ssh", "sensor1", "cat %s" % shlex.quote(self.a.estado_remoto)]))
            self.fallos = 0
        except Exception as e:
            self.fallos += 1
            self.registrar("lectura_fallida", consecutivas=self.fallos, error=str(e))
            if self.fallos >= self.a.max_fallos:
                self.parar("estado_inaccesible")
                return False
            return True
        if not self.control_temporal():
            return False
        self.consultar_fin()
        if estado.get("estado") == "terminado":
            self.fin_archivador = epoch(estado["utc"])
            self.registrar("archivador_terminado")
            return False
        if estado.get("estado") != "ok":
            self.parar("archivador_%s_%s" % (estado.get("estado", "desconocido"), estado.get("motivo", "")))
            return False
        try:
            latido = epoch(estado["utc"])
        except (KeyError, ValueError):
            self.parar("latido_invalido")
            return False
        if self.reloj() - latido > self.a.latido_max_s:
            self.parar("latido_viejo")
            return False
        if not self.supervision(estado):
            return False
        if getattr(self.a, "contencion_v10", False):
            try:
                permiso = str(Path(self.a.estado_remoto).with_name("PERMISO_ARCHIVO"))
                self.ejecutor(["ssh", "sensor1", "touch " + shlex.quote(permiso)])
            except Exception:
                self.parar("canal_archivo_perdido")
                return False
        if not self.hasta_escrito:
            try:
                self.ejecutor(["ssh", "clientes", "touch %s" % shlex.quote(self.a.permiso_remoto)])
                self.registrar("permiso_renovado", libre_gb=estado.get("libre_gb"))
            except Exception as e:
                self.registrar("permiso_fallido", error=str(e))
                self.parar("permiso_inaccesible")
                return False
        return True

    def correr(self) -> int:
        while self.paso():
            self.dormir(self.a.cada)
        return 1 if self.detenido else 0


def recibo_fin(directorio, a, rc, fin_archivador):
    datos = dict(ejecucion=a.ejecucion, pid=os.getpid(), compromiso=a.presupuesto_sha256,
                 rc=rc, fin_archivador=fin_archivador, epoch=time.time())
    with tempfile.NamedTemporaryFile(mode="w", dir=directorio, delete=False) as f:
        temporal = Path(f.name)
        try:
            json.dump(datos, f)
            f.flush()
            os.fsync(f.fileno())
            os.link(temporal, directorio/"fin-vigia-c49.json")
        finally:
            temporal.unlink()


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--presupuesto-sha256")
    p.add_argument("--contencion-v10", action="store_true")
    p.add_argument("--atender-aborto",action="store_true")
    p.add_argument("--presupuesto-plan", help="plan inmutable por montaje, obligatorio para captura definitiva")
    p.add_argument("--ejecucion", required=True)
    p.add_argument("--estado-remoto")
    p.add_argument("--hasta-remoto")
    p.add_argument("--permiso-remoto")
    p.add_argument("--v2ctl-remoto", default="/home/adminclientes/cyberflow-v2/codigo/operacion/v2ctl.py")
    p.add_argument("--registro", default="vigia.jsonl")
    p.add_argument("--cada", type=float, default=10.0)
    p.add_argument("--latido-max-s", type=float, default=60.0)
    p.add_argument("--max-fallos", type=int, default=3)
    p.add_argument("--margen-fin-s", type=float, default=120.0)
    p.add_argument("--supervision-cada-s", type=float, default=300.0)
    p.add_argument("--libre-minimo-gb", type=float, default=4.0)
    p.add_argument("--control-tiempo-dir", help="evidencia temporal obligatoria para diagnóstico C10")
    a = p.parse_args()
    a.estado_remoto = a.estado_remoto or "/home/m4rk/cyberflow-v2/capturas/%s/estado.json" % a.ejecucion
    a.hasta_remoto = a.hasta_remoto or str(Path(a.estado_remoto).with_name("HASTA_EPOCH"))
    a.permiso_remoto = a.permiso_remoto or "/home/adminclientes/cyberflow-v2/ejecuciones/%s/PERMISO_CAPTURA" % a.ejecucion
    if a.atender_aborto:
        import atencion_aborto
        directorio=Path("/srv/cf-datos/ejecuciones")/a.ejecucion
        if (not a.contencion_v10 or not a.presupuesto_sha256 or
                Path(a.registro)!=directorio/"vigia.jsonl" or
                Path(a.presupuesto_plan)!=directorio/"presupuesto-plan.json"):
            p.error("entorno_de_atencion_invalido")
    vigia = Vigia(a)
    rc = vigia.correr()
    if a.atender_aborto and rc:
        # Como el vigía, se ejecuta en la sesión desacoplada del lanzador.
        atencion_aborto.atender(directorio,a.ejecucion,a.presupuesto_sha256,
                                Path.home()/"cyberflow-v2/CAPTURA_EN_CURSO")
    if a.atender_aborto:
        recibo_fin(directorio, a, rc, vigia.fin_archivador)
    return rc


class VigiaRevisionC13(Vigia):
    """Supervisión aislada. Los demás equipos y el actuador están desconectados."""
    def __init__(self, carpeta, reloj=time.time):
        from types import SimpleNamespace
        args = SimpleNamespace(registro=str(Path(carpeta)/"vigia-revision.jsonl"))
        super().__init__(args, ejecutor=lambda _: "", reloj=reloj)

    def parar(self, motivo):
        self.detenido = True
        self.registrar("parada_simulada", motivo=motivo)


if __name__ == "__main__":
    raise SystemExit(main())
