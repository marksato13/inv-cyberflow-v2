#!/usr/bin/env python3
"""Sondas NTP y vigilantes para una futura hora diagnÃ³stica autorizada.

No genera trÃ¡fico V2. Se inicia antes del lanzador; conserva cada salida y
termina con fallo al primer problema. vigia_v2 consume control.json y los
registros para detener el generador si aparece un fallo tras su arranque.
"""
import argparse
import os
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
import subprocess
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import auditar_ntp_kernel  # noqa: E402
import auditar_serie_ntp_c10  # noqa: E402
import regla_temporal_prospectiva  # noqa: E402
from comprimir_cierre import abrir  # noqa: E402

SENSOR = "sensor1"
DC1 = "dcadmin@10.10.10.20"
REMOTE_SENSOR = "/home/m4rk/cyberflow-v2/codigo/operacion"
REMOTE_DC1 = "/home/dcadmin/cyberflow-v2/codigo/operacion"


def guardar(ruta, dato):
    with ruta.open("x", encoding="utf-8", newline="\n") as f:
        json.dump(dato, f, ensure_ascii=False, indent=2)
        f.write("\n")


def evento(base, tipo, **datos):
    with (base / "registro.jsonl").open("a", encoding="utf-8", newline="\n") as f:
        f.write(json.dumps({"epoch": time.time(), "tipo": tipo, **datos},
                           ensure_ascii=False) + "\n")


def ssh(host, *args):
    return ["ssh", "-n", "-o", "BatchMode=yes", "-o", "ConnectTimeout=8",
            host, *args]


def capturar_instantaneas(base, etiqueta):
    """Conserva fuente y reloj, incluso si una tanda obliga a parar."""
    consultas = (
        ("sensor", SENSOR, "date -u +%FT%TZ && timedatectl show -p NTPSynchronized && timedatectl timesync-status --no-pager"),
        ("dc1", DC1, "date -u +%FT%TZ && chronyc -n sources && chronyc -n tracking"),
        ("a", "admin@10.10.10.2", "date -u +%FT%TZ && ntpq -c rv && ntpq -pn"),
    )

    def leer(fila):
        nombre, host, orden = fila
        try:
            r = subprocess.run(ssh(host, orden), stdin=subprocess.DEVNULL,
                               capture_output=True, text=True, timeout=15)
            return {"equipo": nombre, "rc": r.returncode,
                    "stdout": r.stdout, "stderr": r.stderr}
        except subprocess.TimeoutExpired as exc:
            return {"equipo": nombre, "rc": 124, "stdout": str(exc.stdout or ""),
                    "stderr": "timeout"}
        except Exception as exc:
            return {"equipo": nombre, "rc": None, "stdout": "",
                    "stderr": str(exc)}

    with ThreadPoolExecutor(max_workers=3) as pool:
        filas = list(pool.map(leer, consultas))
    guardar(base / f"instantanea-{etiqueta}.json",
            {"epoch_bastion": time.time(), "consultas": filas})
    fallidos = [x["equipo"] for x in filas if x["rc"] != 0]
    if fallidos:
        raise RuntimeError("instantanea_incompleta:" + ",".join(fallidos))


def verificar_scripts(base, regla="historica_025"):
    propios = Path(__file__).resolve().parent
    filas = []
    for host, remoto in ((SENSOR, REMOTE_SENSOR), (DC1, REMOTE_DC1)):
        for nombre in ((("diagnostico_ntp.py",) if regla == "diagnostico_adquisicion_v3" else ()) + (("sondar_ntp_kernel.py", "vigilar_reloj_c10.py", "observacion_intervalos.py", "adquirir_reloj.py") if regla in ("observacion_intervalos_v2", "diagnostico_adquisicion_v3") else ("sondar_ntp_kernel.py", "vigilar_reloj_c10.py"))):
            esperado = hashlib.sha256((propios / nombre).read_bytes()).hexdigest()
            ruta = f"{remoto}/{nombre}"
            r = subprocess.run(ssh(host, "sha256sum", ruta), stdin=subprocess.DEVNULL,
                               capture_output=True, text=True, timeout=20)
            leido = r.stdout.split()[0] if r.returncode == 0 and r.stdout.split() else None
            filas.append({"host": host, "ruta": ruta, "esperado": esperado,
                          "observado": leido, "rc": r.returncode})
    guardar(base / "hashes-remotos.json", {"scripts": filas})
    if any(x["observado"] != x["esperado"] for x in filas):
        raise RuntimeError("hash remoto de sonda/vigilante ausente o distinto")


def _cola(ruta, bloque=65536):
    """Final de ruta con la ultima fila completa entera, sin cargar el fichero (10-dic, 49 h).

    Devuelve lo mismo que read_text(encoding="utf-8-sig") a efectos de ultima_linea: si hace falta leer
    hasta el principio, el texto completo; si no, desde el salto anterior a la ultima fila completa."""
    with Path(ruta).open("rb") as f:
        tam = f.seek(0, 2)
        n = bloque
        while True:
            ini = max(0, tam - n)
            f.seek(ini)
            datos = f.read(tam - ini)
            fin = datos.rfind(b"\n")                       # fin de la ultima fila completa
            previo = datos.rfind(b"\n", 0, fin) if fin > 0 else -1
            if ini == 0:
                return datos.decode("utf-8-sig")
            if previo >= 0:
                return datos[previo + 1:].decode("utf-8")
            n *= 4

def ultima_linea(ruta):
    texto = _cola(ruta)
    # Un fragmento sin salto final es una escritura en curso: se usa la ultima
    # fila completa. Sin ninguna fila completa sigue siendo ilegible.
    lineas = texto.split("\n")[:-1] if "\n" in texto else texto.splitlines()
    dato = json.loads(lineas[-1])
    if not isinstance(dato, dict):
        raise ValueError("objeto JSON requerido")
    return dato


def vigilantes_sanos(procesos, base, ahora, permitir_inicio=False):
    cfg = base / "control.json"
    config = json.loads(cfg.read_text()) if cfg.exists() else {}
    regla = config.get("regla")
    observaciones = {}
    if regla in ("observacion_intervalos_v2", "diagnostico_adquisicion_v3"):
        from observacion_intervalos import comprobar_archivo, ErrorObservacion
        for nombre in ("sensor", "dc1"):
            r = comprobar_archivo(base / f"vigilante-{nombre}.jsonl", ahora)
            proc = procesos.get(nombre)
            if proc is None or proc.poll() is not None:
                r = {**r, "ok": False, "motivo": "proceso_muerto"}
            path = base / f"vigilante-{nombre}.jsonl"
            if (permitir_inicio and proc is not None and proc.poll() is None
                    and 0 <= ahora-config.get("iniciado_epoch", 0) < 3
                    and not r["fallos"]
                    and r["insuficiencias"] == ["comparaciones_ausentes"]
                    and ((r["lecturas"] == 0 and path.exists() and path.stat().st_size == 0)
                         or (r["lecturas"] == 1 and r["motivo"] == "vigilancia_no_conforme"))):
                r = {**r, "ok": True, "estado": "pendiente", "permiso": "solo_observar"}
            observaciones[nombre] = r
        if any(not r["ok"] for r in observaciones.values()):
            raise ErrorObservacion(observaciones)
    for nombre, proc in procesos.items():
        if regla in ("observacion_intervalos_v2", "diagnostico_adquisicion_v3") and nombre in ("sensor", "dc1"):
            continue
        ruta = base / f"vigilante-{nombre}.jsonl"
        try:
            dato = ultima_linea(ruta)
        except (OSError, ValueError, IndexError, TypeError) as exc:
            if proc.poll() is not None:
                raise RuntimeError(f"vigilante_{nombre}_muerto:rc={proc.returncode}") from exc
            if permitir_inicio and ahora - base.stat().st_mtime < 3:
                continue
            raise RuntimeError(f"vigilante_{nombre}_ilegible:{exc}") from exc
        if dato.get("alerta"):
            raise RuntimeError(f"vigilante_{nombre}_alerta:{dato['alerta']}")
        if proc.poll() is not None:
            raise RuntimeError(f"vigilante_{nombre}_muerto:rc={proc.returncode}")
        if ahora - float(dato["wall_ns"]) / 1e9 > 3:
            raise RuntimeError(f"vigilante_{nombre}_sin_progreso")

    return observaciones


def inicializar_vigilantes(procesos, base):
    iniciado = json.loads((base / "control.json").read_text())["iniciado_epoch"]
    while True:
        ahora = time.time()
        if ahora - iniciado >= 3:
            raise RuntimeError("plazo_inicio_vencido")
        observaciones = vigilantes_sanos(procesos, base, ahora, permitir_inicio=True)
        evento(base, "inicializacion", observaciones=observaciones)
        if all(r["ok"] and r["estado"] != "pendiente" for r in observaciones.values()):
            evento(base, "inicializacion_completa")
            return
        time.sleep(.2)


def esperar(epoch, procesos, base):
    while time.time() < epoch:
        vigilantes_sanos(procesos, base, time.time(), permitir_inicio=True)
        time.sleep(min(.5, max(.05, epoch - time.time())))


def tanda(base, previsto, procesos, referencia, referencia_dc1=None,
          modo="misma_ip", regla="historica_025"):
    # El SSH de ambos hosts debe estar listo antes del ancla UTC. Si se lanza
    # al llegar a ella, sus arranques desiguales impiden formar pares de 20 ms.
    esperar(previsto - 5, procesos, base)
    # Una espera de arranque no autoriza lanzar sondas con una sola lectura.
    if regla in ("observacion_intervalos_v2", "diagnostico_adquisicion_v3"):
        vigilantes_sanos(procesos, base, time.time())
    n = int(previsto)
    salidas = {}
    procesos_sonda = {}
    rc = {}
    try:
        for nombre, host, remoto in (("sensor", SENSOR, REMOTE_SENSOR),
                                      ("dc1", DC1, REMOTE_DC1)):
            destino = referencia_dc1 if nombre == "dc1" and referencia_dc1 else referencia
            out = base / f"tanda-{n}-{nombre}.json"
            err = base / f"tanda-{n}-{nombre}.stderr.txt"
            f, e = out.open("x", encoding="utf-8", newline="\n"), err.open(
                "x", encoding="utf-8", newline="\n")
            salidas[nombre] = (f, e, out)
            procesos_sonda[nombre] = subprocess.Popen(
                ssh(host, "python3", f"{remoto}/sondar_ntp_kernel.py", destino,
                    "--muestras", "8", "--intervalo", "4", "--inicio-epoch", str(previsto),
                    *(["--regla", regla] if regla == "diagnostico_adquisicion_v3" else [])),
                stdin=subprocess.DEVNULL, stdout=f, stderr=e)
        for nombre, proc in procesos_sonda.items():
            try:
                if regla in ("observacion_intervalos_v2", "diagnostico_adquisicion_v3"):
                    limite = time.monotonic() + 40
                    while proc.poll() is None:
                        vigilantes_sanos(procesos, base, time.time())
                        if time.monotonic() >= limite:
                            raise subprocess.TimeoutExpired(proc.args if hasattr(proc, "args") else nombre, 40)
                        time.sleep(.2)
                    rc[nombre] = proc.returncode
                else:
                    rc[nombre] = proc.wait(timeout=40)
            except subprocess.TimeoutExpired:
                proc.kill()
                rc[nombre] = 124
    finally:
        for proc in procesos_sonda.values():
            if proc.poll() is None:
                proc.terminate()
                proc.wait(timeout=5)
        for f, e, _ in salidas.values():
            f.close()
            e.close()
    auditoria = base / f"tanda-{n}-auditoria.json"
    identidad = None
    if modo == "vip_mismo_reloj":
        # El Ãºltimo corte debe quedar despuÃ©s de la Ãºltima muestra de la tanda.
        esperar(previsto + 34, procesos, base)
        lecturas = auditar_serie_ntp_c10.leer_jsonl(base / "vigilante-vips.jsonl")
        identidad = auditar_serie_ntp_c10.cargar_validador_vips().validar(
            lecturas, previsto, previsto + 30)
    estado = {"previsto_epoch": previsto, "rc_sensor": rc["sensor"],
              "rc_dc1": rc["dc1"], "rc_auditoria": 3}
    if rc["sensor"] == 0 and rc["dc1"] == 0:
        try:
            s = json.loads(salidas["sensor"][2].read_text(encoding="utf-8-sig"))
            d = json.loads(salidas["dc1"][2].read_text(encoding="utf-8-sig"))
            if regla == "diagnostico_adquisicion_v3":
                from diagnostico_ntp import auditar
                resultado = auditar(s, d, identidad, modo)
            else:
                resultado = auditar_ntp_kernel.auditar(
                    s, d, modo=modo, evidencia_vips=identidad)
            guardar(auditoria, resultado)
            if regla in ("prospectiva_v1", "observacion_intervalos_v2", "diagnostico_adquisicion_v3"):
                operativa = regla_temporal_prospectiva.evaluar_tanda(resultado, s, d, regla)
                guardar(base / f"tanda-{n}-operativa.json", operativa)
                estado["estado_operativo"] = operativa["estado"]
                conforme = operativa["estado"] == regla_temporal_prospectiva.estado_apto(regla)
            elif regla == "historica_025":
                conforme = resultado["estado_tanda"] == "precision_condicionada"
            else:
                raise ValueError("regla temporal desconocida")
            if conforme:
                estado["rc_auditoria"] = 0
            else:
                estado["motivo"] = "tanda_no_conforme"
        except (OSError, ValueError, KeyError, TypeError) as exc:
            estado["motivo"] = "evidencia_ilegible"
            estado["detalle"] = str(exc)[:300]
    else:
        estado["motivo"] = "salida_no_cero"
    guardar(base / f"tanda-{n}-estado.json", estado)
    evento(base, "tanda", **estado)
    if any(estado[k] != 0 for k in ("rc_sensor", "rc_dc1", "rc_auditoria")):
        raise RuntimeError(f"{estado.get('motivo', 'tanda_fallida')}:{n}")
    vigilantes_sanos(procesos, base, time.time())


def verificar_serie(base, desde, hasta, salida, modo="misma_ip",
                   regla="historica_025", eventos=None):
    tandas = []
    for t in range(int(desde), int(hasta) + 1, 60):
        tandas.append({"previsto_epoch": t,
                       "sensor1": json.loads((base / f"tanda-{t}-sensor.json").read_text()),
                       "dc1": json.loads((base / f"tanda-{t}-dc1.json").read_text())})
    def leer_vig(nombre):
        ruta = base / f"vigilante-{nombre}.jsonl"
        if regla in ("observacion_intervalos_v2", "diagnostico_adquisicion_v3") and nombre != "vips":
            def filas():
                with abrir(ruta) as f:
                    for linea in f:
                        if linea.strip():
                            yield json.loads(linea)
            return filas()
        with abrir(ruta) as f:   # original o, tras comprimir al cierre, <ruta>.gz
            return [json.loads(x) for x in f.read().splitlines() if x.strip()]
    if regla in ("prospectiva_v1", "observacion_intervalos_v2", "diagnostico_adquisicion_v3"):
        tandas_prospectivas = []
        for t in tandas:
            n = int(t["previsto_epoch"])
            tandas_prospectivas.append({**t, "auditoria": json.loads(
                (base / f"tanda-{n}-auditoria.json").read_text(encoding="utf-8-sig"))})
        resultado = regla_temporal_prospectiva.evaluar_serie(
            tandas_prospectivas, leer_vig("sensor"), leer_vig("dc1"),
            leer_vig("vips"), eventos, desde, hasta, regla,
            exigir_cierre=regla in ("observacion_intervalos_v2", "diagnostico_adquisicion_v3") and salida == "serie-hora.json")
    elif regla == "historica_025":
        resultado = auditar_serie_ntp_c10.auditar_serie(
            tandas, leer_vig("sensor"), leer_vig("dc1"), desde, hasta,
            modo=modo, vigilancia_vips=leer_vig("vips") if modo == "vip_mismo_reloj" else None)
    else:
        raise ValueError("regla temporal desconocida")
    guardar(base / salida, resultado)
    esperado = regla_temporal_prospectiva.estado_apto(regla) if regla in ("prospectiva_v1", "observacion_intervalos_v2", "diagnostico_adquisicion_v3") else "condicionada_no_certifica"
    if resultado["estado"] != esperado:
        motivos = resultado.get("problemas", []) + resultado.get("fallos", []) + resultado.get("insuficiencias", [])
        raise RuntimeError(f"serie_no_conforme:{salida}:{motivos}")


def ejecutar(base, desde, hasta, preflight_desde, referencia,
            modo="misma_ip", regla="historica_025"):
    if regla not in ("historica_025", "prospectiva_v1", "observacion_intervalos_v2", "diagnostico_adquisicion_v3") or (
            regla in ("prospectiva_v1", "observacion_intervalos_v2", "diagnostico_adquisicion_v3") and (modo != "vip_mismo_reloj" or
                                          referencia != "10.10.60.1")):
        raise ValueError("regla prospectiva requiere Sensor1â†’VIP60 y DC1â†’VIP10")
    if regla in ("observacion_intervalos_v2", "diagnostico_adquisicion_v3") and os.environ.get("CF_ADQUIRENTE_RELOJ") != "nativo":
        raise ValueError("observacion_intervalos_v2 requiere CF_ADQUIRENTE_RELOJ=nativo")
    if base.exists():
        raise ValueError("directorio de evidencia ya existe; no se sobrescribe")
    if (int(desde) != desde or int(hasta) != hasta or int(preflight_desde) != preflight_desde
            or desde % 60 or preflight_desde % 60 or hasta - desde != 3600
            or preflight_desde + 3 * 60 + 32 > desde - 30
            or preflight_desde < time.time() + 3):
        raise ValueError("plan UTC invÃ¡lido o sin margen de preflight")
    base.mkdir(parents=True)
    procesos = {}
    archivos = []
    try:
        capturar_instantaneas(base, "inicio")
        verificar_scripts(base, regla)
        if regla in ("prospectiva_v1", "observacion_intervalos_v2", "diagnostico_adquisicion_v3"):
            import ejecutar_tres_tandas_ntp as tres
            tres.preflight_dos_vip(base)
            eventos_inicio = tres.capturar_marcadores(base, "inicio")
        for nombre, host, remoto in (("sensor", SENSOR, REMOTE_SENSOR),
                                      ("dc1", DC1, REMOTE_DC1)):
            out = (base / f"vigilante-{nombre}.jsonl").open("x", encoding="utf-8", newline="\n")
            err = (base / f"vigilante-{nombre}.stderr.txt").open("x", encoding="utf-8", newline="\n")
            archivos.extend((out, err))
            procesos[nombre] = subprocess.Popen(
                ssh(host, "python3", f"{remoto}/vigilar_reloj_c10.py", "-",
                    "--hasta-epoch", str(hasta + (36 if regla in ("observacion_intervalos_v2", "diagnostico_adquisicion_v3") else 32)), "--adquirente", os.environ.get("CF_ADQUIRENTE_RELOJ", "python"),
                    *(["--regla", "observacion_intervalos_v2", "--desde-epoch", str(preflight_desde)] if regla in ("observacion_intervalos_v2", "diagnostico_adquisicion_v3") else [])), stdin=subprocess.DEVNULL,
                stdout=out, stderr=err)
        if regla in ("prospectiva_v1", "observacion_intervalos_v2", "diagnostico_adquisicion_v3"):
            out = (base / "vigilante-vips.jsonl").open("x", encoding="utf-8", newline="\n")
            err = (base / "vigilante-vips.stderr.txt").open("x", encoding="utf-8", newline="\n")
            archivos.extend((out, err))
            procesos["vips"] = subprocess.Popen(
                [sys.executable, str(Path(__file__).with_name("validar_reloj_vips.py")),
                 "--hasta-epoch", str(hasta + (36 if regla in ("observacion_intervalos_v2", "diagnostico_adquisicion_v3") else 32))], stdin=subprocess.DEVNULL,
                stdout=out, stderr=err)
        guardar(base / "control.json", {"desde_epoch": desde, "hasta_epoch": hasta,
               "periodo_s": 60, "duracion_tanda_s": 32, "iniciado_epoch": time.time(),
               "preflight_desde_epoch": preflight_desde, "referencia": referencia,
               "referencia_dc1": "10.10.10.1" if regla in ("prospectiva_v1", "observacion_intervalos_v2", "diagnostico_adquisicion_v3") else referencia,
               "modo": modo, "regla": regla,
               "pid_supervisor": __import__("os").getpid(),
               "pid_vigilante_sensor": procesos["sensor"].pid,
               "pid_vigilante_dc1": procesos["dc1"].pid,
               "pid_vigilante_vips": procesos["vips"].pid if regla in ("prospectiva_v1", "observacion_intervalos_v2", "diagnostico_adquisicion_v3") else None})
        evento(base, "inicio", desde_epoch=desde, hasta_epoch=hasta)
        if regla in ("observacion_intervalos_v2", "diagnostico_adquisicion_v3"):
            inicializar_vigilantes(procesos, base)
        for t in (preflight_desde, preflight_desde + 60, preflight_desde + 120):
            if regla in ("prospectiva_v1", "observacion_intervalos_v2", "diagnostico_adquisicion_v3"):
                tanda(base, t, procesos, referencia, "10.10.10.1", modo, regla)
            else:
                tanda(base, t, procesos, referencia)
            capturar_instantaneas(base, f"tanda-{int(t)}")
            if regla in ("prospectiva_v1", "observacion_intervalos_v2", "diagnostico_adquisicion_v3"):
                tres.fuentes_vigentes(base, f"tanda-{int(t)}")
        # La Ãºltima lectura requerida es a +32 s, no al terminar la octava consulta (+28 s).
        esperar(preflight_desde + 120 + 33, procesos, base)
        if regla in ("prospectiva_v1", "observacion_intervalos_v2", "diagnostico_adquisicion_v3"):
            delta = tres.leer_eventos(base, eventos_inicio, "preflight-fin")
            revision = tres.verificar_eventos(delta)
            guardar(base / "eventos-evaluados-preflight.json", revision)
            if any(x["eventos"] for x in revision.values()):
                raise RuntimeError("evento_carp_ntpd_preflight")
            verificar_serie(base, preflight_desde, preflight_desde + 120,
                            "serie-preflight.json", modo, regla, revision)
            eventos_hora = tres.capturar_marcadores(base, "hora-inicio")
        else:
            verificar_serie(base, preflight_desde, preflight_desde + 120,
                            "serie-preflight.json")
        guardar(base / "preflight-aprobado.json",
                {"estado": "aprobado", "tandas": 3, "regla": regla,
                 "ultima_epoch": preflight_desde + 120})
        evento(base, "preflight_aprobado")
        for t in range(int(desde), int(hasta) + 1, 60):
            if regla in ("prospectiva_v1", "observacion_intervalos_v2", "diagnostico_adquisicion_v3"):
                tanda(base, t, procesos, referencia, "10.10.10.1", modo, regla)
            else:
                tanda(base, t, procesos, referencia)
            capturar_instantaneas(base, f"tanda-{int(t)}")
            if regla in ("prospectiva_v1", "observacion_intervalos_v2", "diagnostico_adquisicion_v3"):
                tres.fuentes_vigentes(base, f"tanda-{int(t)}")
        for proc in procesos.values():
            if proc.wait(timeout=12) != 0:
                raise RuntimeError("vigilante finalizÃ³ con cÃ³digo no cero")
        if regla in ("prospectiva_v1", "observacion_intervalos_v2", "diagnostico_adquisicion_v3"):
            delta = tres.leer_eventos(base, eventos_hora, "hora-fin")
            revision = tres.verificar_eventos(delta)
            guardar(base / "eventos-evaluados-hora.json", revision)
            if any(x["eventos"] for x in revision.values()):
                raise RuntimeError("evento_carp_ntpd_hora")
            verificar_serie(base, desde, hasta, "serie-hora.json", modo, regla, revision)
        else:
            verificar_serie(base, desde, hasta, "serie-hora.json")
        guardar(base / "fin.json", {"estado": "completo", "epoch": time.time()})
        evento(base, "fin", estado="completo")
        return 0
    except Exception as exc:
        if not (base / "fallo.json").exists():
            detalle = str(exc)
            motivo = ("alerta_reloj" if "_alerta:" in detalle else
                      "proceso_muerto" if "_muerto:" in detalle else
                      "evidencia_ilegible" if "_ilegible:" in detalle else
                      "salida_no_cero" if "salida_no_cero:" in detalle else
                      "tanda_no_conforme" if "tanda_no_conforme:" in detalle or
                          "serie_no_conforme:" in detalle else "supervision_temporal_fallida")
            from observacion_intervalos import ErrorObservacion
            guardar(base / "fallo.json", {"motivo": "observacion_no_conforme" if isinstance(exc, ErrorObservacion) else motivo,
                    "detalle": str(exc)[:500], "epoch": time.time(),
                    **({"observaciones": exc.resultados} if isinstance(exc, ErrorObservacion) else {})})
        evento(base, "fallo", detalle=str(exc)[:500])
        try:
            capturar_instantaneas(base, "aborto")
        except Exception as instantanea_error:
            evento(base, "instantanea_aborto_fallida",
                   detalle=str(instantanea_error)[:500])
        return 3
    finally:
        for proc in procesos.values():
            if proc.poll() is None:
                proc.terminate()
        for f in archivos:
            f.close()


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("directorio", type=Path)
    p.add_argument("--desde-epoch", type=float, required=True)
    p.add_argument("--hasta-epoch", type=float, required=True)
    p.add_argument("--preflight-desde-epoch", type=float, required=True)
    p.add_argument("--referencia", default="10.10.10.1")
    p.add_argument("--modo", choices=("misma_ip", "vip_mismo_reloj"), default="misma_ip")
    p.add_argument("--regla", choices=("historica_025", "prospectiva_v1", "observacion_intervalos_v2", "diagnostico_adquisicion_v3"),
                   default="historica_025")
    a = p.parse_args()
    sys.exit(ejecutar(a.directorio, a.desde_epoch, a.hasta_epoch,
                     a.preflight_desde_epoch, a.referencia, a.modo, a.regla))
