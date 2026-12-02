#!/usr/bin/env python3
"""Puerta temporal del diagnóstico: falla cerrada y conserva la causa."""
import argparse
import json
import os
import signal
import time
from pathlib import Path


def _leer(ruta):
    dato = json.loads(ruta.read_text(encoding="utf-8-sig"))
    if not isinstance(dato, dict):
        raise ValueError("objeto JSON requerido")
    return dato


def _vivo(pid):
    if not isinstance(pid, int) or pid <= 0:
        return False
    try:
        os.kill(pid, 0)
        estado = Path(f"/proc/{pid}/stat")
        return not estado.exists() or estado.read_text().split()[2] != "Z"
    except (OSError, ValueError, IndexError):
        return False


def _fallo(motivo, evidencia, detalle=""):
    return {"ok": False, "motivo": motivo, "evidencia": str(evidencia),
            "detalle": str(detalle)[:300]}


def comprobar(base: Path, ahora=None, vivo=_vivo, solo_preflight=False):
    ahora = time.time() if ahora is None else ahora
    ruta = base / "control.json"
    try:
        cfg = _leer(ruta)
        desde, hasta = float(cfg["desde_epoch"]), float(cfg["hasta_epoch"])
        duracion_tanda = float(cfg["duracion_tanda_s"])
        regla = cfg.get("regla", "historica_025")
        if hasta <= desde or int(cfg["periodo_s"]) != 60 or not 0 < duracion_tanda <= 60:
            raise ValueError("intervalo o periodo inválido")
        if regla not in ("historica_025", "prospectiva_v1") or (
                regla == "prospectiva_v1" and cfg.get("modo") != "vip_mismo_reloj"):
            raise ValueError("regla o modo temporal inválido")
    except (OSError, ValueError, KeyError, TypeError) as exc:
        return _fallo("control_ilegible", ruta, exc)
    fallo = base / "fallo.json"
    if fallo.exists():
        try:
            dato = _leer(fallo)
            return _fallo(dato.get("motivo", "fallo_sin_motivo"), fallo,
                          dato.get("detalle", ""))
        except (OSError, ValueError) as exc:
            return _fallo("evidencia_ilegible", fallo, exc)
    pre = base / "preflight-aprobado.json"
    try:
        p = _leer(pre)
        if p.get("estado") != "aprobado" or p.get("tandas") != 3:
            return _fallo("preflight_temporal_no_aprobado", pre)
    except FileNotFoundError:
        return _fallo("preflight_temporal_ausente", pre)
    except (OSError, ValueError) as exc:
        return _fallo("evidencia_ilegible", pre, exc)
    serie_pre = base / "serie-preflight.json"
    try:
        esperado = ("apta_para_diagnostico" if regla == "prospectiva_v1"
                    else "condicionada_no_certifica")
        if _leer(serie_pre).get("estado") != esperado:
            return _fallo("preflight_temporal_no_aprobado", serie_pre)
    except FileNotFoundError:
        return _fallo("preflight_temporal_ausente", serie_pre)
    except (OSError, ValueError) as exc:
        return _fallo("evidencia_ilegible", serie_pre, exc)
    fin_control = hasta + duracion_tanda + 15
    fin = base / "fin.json"
    if fin.exists():
        try:
            if _leer(fin).get("estado") != "completo":
                return _fallo("supervision_incompleta", fin)
        except (OSError, ValueError) as exc:
            return _fallo("evidencia_ilegible", fin, exc)
        serie_hora = base / "serie-hora.json"
        try:
            if _leer(serie_hora).get("estado") != esperado:
                return _fallo("supervision_incompleta", serie_hora)
        except FileNotFoundError:
            return _fallo("supervision_ausente", serie_hora)
        except (OSError, ValueError) as exc:
            return _fallo("evidencia_ilegible", serie_hora, exc)
    elif ahora > fin_control:
        return _fallo("supervision_ausente", fin)
    if not fin.exists() and ahora <= hasta + duracion_tanda + 2:
        for nombre in (("sensor", "dc1", "vips") if regla == "prospectiva_v1"
                       else ("sensor", "dc1")):
            path = base / f"vigilante-{nombre}.jsonl"
            try:
                lineas = path.read_text(encoding="utf-8-sig").splitlines()
                dato = json.loads(lineas[-1])
                if not isinstance(dato, dict):
                    raise ValueError("objeto JSON requerido")
                marca = float(dato["wall_ns"]) / 1e9
                if dato.get("alerta"):
                    return _fallo("alerta_reloj", path, dato["alerta"])
                if marca > ahora + 2 or ahora - marca > 3:
                    return _fallo("vigilante_sin_progreso", path, f"última={marca}")
            except FileNotFoundError:
                return _fallo("vigilante_ausente", path)
            except (OSError, ValueError, IndexError, KeyError, TypeError) as exc:
                return _fallo("evidencia_ilegible", path, exc)
    if not fin.exists():
        vivos = [("supervisor", cfg.get("pid_supervisor"))]
        if ahora <= hasta + duracion_tanda + 2:
            vivos += [("vigilante_sensor", cfg.get("pid_vigilante_sensor")),
                      ("vigilante_dc1", cfg.get("pid_vigilante_dc1"))]
            if regla == "prospectiva_v1":
                vivos.append(("vigilante_vips", cfg.get("pid_vigilante_vips")))
        for nombre, pid in vivos:
            if not vivo(pid):
                return _fallo("proceso_muerto", ruta, nombre)
    if solo_preflight and ahora < desde:
        return {"ok": True, "estado": "preflight_aprobado", "desde_epoch": desde,
                "hasta_epoch": hasta}
    ultimo = None
    t = desde
    while t <= hasta + 1e-6 and t + duracion_tanda + 8 <= ahora:
        n = int(t)
        ruta = base / f"tanda-{n}-estado.json"
        try:
            estado = _leer(ruta)
            if any(estado.get(k) != 0 for k in ("rc_sensor", "rc_dc1", "rc_auditoria")):
                return _fallo("salida_no_cero", ruta, estado)
            for prefijo in ("sensor", "dc1", "auditoria"):
                evidencia = base / f"tanda-{n}-{prefijo}.json"
                try:
                    _leer(evidencia)
                except (OSError, ValueError) as exc:
                    return _fallo("evidencia_ilegible", evidencia, exc)
            if regla == "prospectiva_v1":
                operativa = base / f"tanda-{n}-operativa.json"
                if (_leer(operativa).get("estado") != "apta_para_diagnostico" or
                        estado.get("estado_operativo") != "apta_para_diagnostico"):
                    return _fallo("tanda_no_conforme", operativa)
            elif _leer(base / f"tanda-{n}-auditoria.json").get("estado_tanda") != "precision_condicionada":
                return _fallo("tanda_no_conforme", base / f"tanda-{n}-auditoria.json")
        except FileNotFoundError:
            return _fallo("tanda_ausente", ruta)
        except (OSError, ValueError) as exc:
            return _fallo("evidencia_ilegible", ruta, exc)
        ultimo = n
        t += 60
    return {"ok": True, "estado": "vigilando" if ahora <= fin_control else "completo",
            "ultima_tanda_comprobada": ultimo, "desde_epoch": desde,
            "hasta_epoch": hasta}


def cancelar(base: Path, motivo: str):
    cfg = _leer(base / "control.json")
    ruta = base / "cancelacion.json"
    if not ruta.exists():
        ruta.write_text(json.dumps({"motivo": motivo, "epoch": time.time()}) + "\n",
                        encoding="utf-8")
    for k in ("pid_vigilante_sensor", "pid_vigilante_dc1",
              "pid_vigilante_vips", "pid_supervisor"):
        pid = cfg.get(k)
        if _vivo(pid):
            os.kill(pid, signal.SIGTERM)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("accion", choices=("comprobar", "cancelar"))
    p.add_argument("directorio", type=Path)
    p.add_argument("--solo-preflight", action="store_true")
    p.add_argument("--motivo", default="cancelacion")
    a = p.parse_args()
    if a.accion == "cancelar":
        cancelar(a.directorio, a.motivo)
    else:
        resultado = comprobar(a.directorio, solo_preflight=a.solo_preflight)
        print(json.dumps(resultado, ensure_ascii=False))
        raise SystemExit(0 if resultado["ok"] else 3)
