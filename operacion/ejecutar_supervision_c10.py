#!/usr/bin/env python3
"""Sondas NTP y vigilantes para una futura hora diagnóstica autorizada.

No genera tráfico V2. Se inicia antes del lanzador; conserva cada salida y
termina con fallo al primer problema. vigia_v2 consume control.json y los
registros para detener el generador si aparece un fallo tras su arranque.
"""
import argparse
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


def verificar_scripts(base):
    propios = Path(__file__).resolve().parent
    filas = []
    for host, remoto in ((SENSOR, REMOTE_SENSOR), (DC1, REMOTE_DC1)):
        for nombre in ("sondar_ntp_kernel.py", "vigilar_reloj_c10.py"):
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


def ultima_linea(ruta):
    lineas = ruta.read_text(encoding="utf-8-sig").splitlines()
    dato = json.loads(lineas[-1])
    if not isinstance(dato, dict):
        raise ValueError("objeto JSON requerido")
    return dato


def vigilantes_sanos(procesos, base, ahora, permitir_inicio=False):
    for nombre, proc in procesos.items():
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


def esperar(epoch, procesos, base):
    while time.time() < epoch:
        vigilantes_sanos(procesos, base, time.time(), permitir_inicio=True)
        time.sleep(min(.5, max(.05, epoch - time.time())))


def tanda(base, previsto, procesos, referencia, referencia_dc1=None,
          modo="misma_ip"):
    # El SSH de ambos hosts debe estar listo antes del ancla UTC. Si se lanza
    # al llegar a ella, sus arranques desiguales impiden formar pares de 20 ms.
    esperar(previsto - 5, procesos, base)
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
                    "--muestras", "8", "--intervalo", "4", "--inicio-epoch", str(previsto)),
                stdin=subprocess.DEVNULL, stdout=f, stderr=e)
        for nombre, proc in procesos_sonda.items():
            try:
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
        # El último corte debe quedar después de la última muestra de la tanda.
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
            resultado = auditar_ntp_kernel.auditar(
                s, d, modo=modo, evidencia_vips=identidad)
            guardar(auditoria, resultado)
            if resultado["estado_tanda"] == "precision_condicionada":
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


def verificar_serie(base, desde, hasta, salida, modo="misma_ip"):
    tandas = []
    for t in range(int(desde), int(hasta) + 1, 60):
        tandas.append({"previsto_epoch": t,
                       "sensor1": json.loads((base / f"tanda-{t}-sensor.json").read_text()),
                       "dc1": json.loads((base / f"tanda-{t}-dc1.json").read_text())})
    leer_vig = lambda nombre: [json.loads(x) for x in
        (base / f"vigilante-{nombre}.jsonl").read_text().splitlines() if x.strip()]
    resultado = auditar_serie_ntp_c10.auditar_serie(
        tandas, leer_vig("sensor"), leer_vig("dc1"), desde, hasta,
        modo=modo, vigilancia_vips=leer_vig("vips") if modo == "vip_mismo_reloj" else None)
    guardar(base / salida, resultado)
    if resultado["estado"] != "condicionada_no_certifica":
        raise RuntimeError(f"serie_no_conforme:{salida}:{resultado.get('problemas')}")


def ejecutar(base, desde, hasta, preflight_desde, referencia):
    if base.exists():
        raise ValueError("directorio de evidencia ya existe; no se sobrescribe")
    if (int(desde) != desde or int(hasta) != hasta or int(preflight_desde) != preflight_desde
            or desde % 60 or preflight_desde % 60 or hasta - desde != 3600
            or preflight_desde + 3 * 60 + 32 > desde - 30
            or preflight_desde < time.time() + 3):
        raise ValueError("plan UTC inválido o sin margen de preflight")
    base.mkdir(parents=True)
    procesos = {}
    archivos = []
    try:
        capturar_instantaneas(base, "inicio")
        verificar_scripts(base)
        for nombre, host, remoto in (("sensor", SENSOR, REMOTE_SENSOR),
                                      ("dc1", DC1, REMOTE_DC1)):
            out = (base / f"vigilante-{nombre}.jsonl").open("x", encoding="utf-8", newline="\n")
            err = (base / f"vigilante-{nombre}.stderr.txt").open("x", encoding="utf-8", newline="\n")
            archivos.extend((out, err))
            procesos[nombre] = subprocess.Popen(
                ssh(host, "python3", f"{remoto}/vigilar_reloj_c10.py", "-",
                    "--hasta-epoch", str(hasta + 32)), stdin=subprocess.DEVNULL,
                stdout=out, stderr=err)
        guardar(base / "control.json", {"desde_epoch": desde, "hasta_epoch": hasta,
               "periodo_s": 60, "duracion_tanda_s": 32,
               "preflight_desde_epoch": preflight_desde, "referencia": referencia,
               "pid_supervisor": __import__("os").getpid(),
               "pid_vigilante_sensor": procesos["sensor"].pid,
               "pid_vigilante_dc1": procesos["dc1"].pid})
        evento(base, "inicio", desde_epoch=desde, hasta_epoch=hasta)
        for t in (preflight_desde, preflight_desde + 60, preflight_desde + 120):
            tanda(base, t, procesos, referencia)
            capturar_instantaneas(base, f"tanda-{int(t)}")
        # La última lectura requerida es a +32 s, no al terminar la octava consulta (+28 s).
        esperar(preflight_desde + 120 + 33, procesos, base)
        verificar_serie(base, preflight_desde, preflight_desde + 120,
                        "serie-preflight.json")
        guardar(base / "preflight-aprobado.json",
                {"estado": "aprobado", "tandas": 3, "ultima_epoch": preflight_desde + 120})
        evento(base, "preflight_aprobado")
        for t in range(int(desde), int(hasta) + 1, 60):
            tanda(base, t, procesos, referencia)
            capturar_instantaneas(base, f"tanda-{int(t)}")
        for proc in procesos.values():
            if proc.wait(timeout=12) != 0:
                raise RuntimeError("vigilante finalizó con código no cero")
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
            guardar(base / "fallo.json", {"motivo": motivo,
                    "detalle": str(exc)[:500], "epoch": time.time()})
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
    a = p.parse_args()
    sys.exit(ejecutar(a.directorio, a.desde_epoch, a.hasta_epoch,
                     a.preflight_desde_epoch, a.referencia))
