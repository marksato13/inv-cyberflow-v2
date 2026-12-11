#!/usr/bin/env python3
"""Audita tandas NTP y vigilancia continua; jamás certifica sola C10."""
import argparse
import importlib.util
import json
import sys
from pathlib import Path


def cargar_auditor():
    ruta = Path(__file__).with_name("auditar_ntp_kernel.py")
    spec = importlib.util.spec_from_file_location("auditar_ntp_kernel", ruta)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def cargar_validador_vips():
    ruta = Path(__file__).with_name("validar_reloj_vips.py")
    spec = importlib.util.spec_from_file_location("validar_reloj_vips", ruta)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def cargar_vigilante():
    ruta = Path(__file__).with_name("vigilar_reloj_c10.py")
    spec = importlib.util.spec_from_file_location("vigilar_reloj_c10", ruta)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def continuidad_entre_tandas(muestras, desde, hasta, max_gap_s=1.2,
                              max_ppm=100, max_bracket_ns=50_000, regla="historica"):
    if regla == "observacion_intervalos_v2":
        from observacion_intervalos import auditar
        return auditar(muestras, desde, hasta, exigir_cierre=True)
    if regla != "historica":
        raise ValueError("regla desconocida")
    problemas = []
    if len(muestras) < 2:
        return {"ok": False, "problemas": ["menos de dos lecturas"]}
    if any(not isinstance(x, dict) for x in muestras):
        return {"ok": False, "problemas": ["evidencia de reloj insuficiente"],
                "lecturas": len(muestras)}
    if (not isinstance(muestras[0].get("wall_ns"), int)
            or not isinstance(muestras[-1].get("wall_ns"), int)
            or muestras[0]["wall_ns"] / 1e9 > desde
            or muestras[-1]["wall_ns"] / 1e9 < hasta):
        problemas.append("cobertura temporal incompleta")
    equipos = {x.get("equipo") for x in muestras}
    if len(equipos) != 1 or None in equipos:
        problemas.append("equipo ausente o cambiante")
    if any(x.get("alerta") for x in muestras):
        problemas.append("alerta del vigilante")
    max_gap = 0.0
    max_ppm_observado = 0.0
    evaluar = cargar_vigilante().evaluar_lectura
    problemas.extend(evaluar(muestras[0], max_bracket_ns=max_bracket_ns)["alertas"])
    for a, b in zip(muestras, muestras[1:]):
        evaluacion = evaluar(b, a, max_gap_s, max_ppm, max_bracket_ns)
        problemas.extend(evaluacion["alertas"])
        if evaluacion["estado"] == "insuficiente" and not evaluacion["alertas"]:
            problemas.append("evidencia de reloj insuficiente")
        try:
            raw = b["raw_ns"] - a["raw_ns"]
            wall = b["wall_ns"] - a["wall_ns"]
        except (KeyError, TypeError):
            continue
        if raw > 0 and wall > 0:
            max_gap = max(max_gap, raw / 1e9)
            max_ppm_observado = max(max_ppm_observado,
                                   abs(wall - raw) * 1_000_000 / raw)
    return {"ok": not problemas, "problemas": sorted(set(problemas)),
            "lecturas": len(muestras), "max_gap_s": max_gap,
            "equipo": next(iter(equipos)) if len(equipos) == 1 else None,
            "max_ppm_observado": max_ppm_observado,
            "max_ppm_admitido": max_ppm}


def auditar_serie(tandas, vig_sensor, vig_dc, desde, hasta, periodo_s=60,
                  muestras_por_tanda=8, duracion_tanda_s=32,
                  modo="misma_ip", vigilancia_vips=None):
    auditor = cargar_auditor()
    if modo not in ("misma_ip", "vip_mismo_reloj"):
        raise ValueError("modo NTP desconocido")
    identidad = (cargar_validador_vips().validar(vigilancia_vips or [], desde,
                 hasta + duracion_tanda_s) if modo == "vip_mismo_reloj" else None)
    vs = continuidad_entre_tandas(vig_sensor, desde, hasta + duracion_tanda_s)
    vd = continuidad_entre_tandas(vig_dc, desde, hasta + duracion_tanda_s)
    esperados = []
    t = desde
    while t <= hasta + 1e-6:
        esperados.append(t)
        t += periodo_s
    problemas = []
    if len(tandas) != len(esperados):
        problemas.append("número de tandas distinto del programa")
    resultados = []
    fallos_de_tanda = []
    referencias = set()
    strata = set()
    refids = set()
    for i, tanda in enumerate(tandas):
        if i >= len(esperados) or abs(tanda["previsto_epoch"] - esperados[i]) > .001:
            problemas.append("tanda ausente, duplicada o fuera de secuencia")
        try:
            s, d = tanda["sensor1"], tanda["dc1"]
            if len(s["muestras"]) != muestras_por_tanda or len(d["muestras"]) != muestras_por_tanda:
                problemas.append("cantidad de muestras distinta del programa")
            for datos in (s, d):
                validas = [x for x in datos["muestras"] if "error" not in x]
                if not validas or any(not tanda["previsto_epoch"] - 1 <=
                                      x["mitad_local_epoch"] <=
                                      tanda["previsto_epoch"] + duracion_tanda_s
                                      for x in validas):
                    problemas.append("muestras fuera de la tanda prevista")
                refids.update(x.get("refid_hex") for x in validas)
            resultado = auditor.auditar(s, d, modo=modo, evidencia_vips=identidad)
        except (KeyError, TypeError, ValueError) as exc:
            problemas.append("tanda malformada: " + str(exc))
            continue
        referencias.add(s["referencia"])
        referencias.add(d["referencia"])
        strata.update(x["stratum"] for datos in (s, d)
                      for x in datos["muestras"] if "error" not in x)
        resultados.append({"previsto_epoch": tanda["previsto_epoch"],
                           "estado": resultado["estado_tanda"],
                           "estado_comparacion": resultado["comparacion"]["estado"],
                           "incertidumbre_total_ms": resultado["comparacion"].get(
                               "incertidumbre_total_ms"),
                           "sensor1_validas": resultado["sensor1"].get("validas"),
                           "dc1_validas": resultado["dc1"].get("validas")})
        if resultado["estado_tanda"] != "precision_condicionada":
            problemas.append("tanda sin precisión íntegra")
            fallos_de_tanda.append(resultado["comparacion"]["estado"])
    referencias_esperadas = ({"10.10.60.1", "10.10.10.1"} if
                            modo == "vip_mismo_reloj" else None)
    if ((referencias != referencias_esperadas if referencias_esperadas else len(referencias) != 1)
            or len(strata) != 1 or len(refids) != 1 or None in refids):
        problemas.append("referencia, stratum o refid ausente/cambiante")
    if identidad and identidad["estado"] != "valido":
        problemas.append("identidad/continuidad de VIP no acreditada")
    if not vs["ok"] or not vd["ok"]:
        problemas.append("vigilancia local insuficiente o con fallo")
    if vs.get("equipo") == vd.get("equipo"):
        problemas.append("vigilancias no independientes")
    solo_identidad_insuficiente = (modo == "vip_mismo_reloj" and identidad["estado"] == "indeterminado"
        and set(problemas) <= {"tanda sin precisión íntegra", "identidad/continuidad de VIP no acreditada"}
        and all(x == "indeterminado" for x in fallos_de_tanda))
    estado = ("condicionada_no_certifica" if not problemas else
              "indeterminado" if solo_identidad_insuficiente else "no_pasa")
    return {"estado": estado,
            "problemas": sorted(set(problemas)), "tandas_esperadas": len(esperados),
            "tandas_observadas": len(tandas), "tandas": resultados,
            "vigilancia": {"sensor1": vs, "dc1": vd},
            "identidad_vips": identidad, "modo": modo,
            "limite": "no detecta todos los cambios del servidor ni prueba precisión entre sondas; C10 se evalúa aparte"}


def leer_jsonl(ruta):
    from comprimir_cierre import abrir
    with abrir(ruta, encoding="utf-8-sig") as f:
        return [json.loads(line) for line in f if line.strip()]



if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("manifiesto", type=Path, help="JSON con tandas: previsto_epoch, sensor1, dc1 (rutas)")
    p.add_argument("vig_sensor", type=Path)
    p.add_argument("vig_dc", type=Path)
    p.add_argument("salida", type=Path)
    p.add_argument("--desde-epoch", type=float, required=True)
    p.add_argument("--hasta-epoch", type=float, required=True)
    p.add_argument("--periodo-s", type=float, default=60)
    p.add_argument("--muestras-por-tanda", type=int, default=8)
    p.add_argument("--duracion-tanda-s", type=float, default=32)
    p.add_argument("--modo", choices=("misma_ip", "vip_mismo_reloj"), default="misma_ip")
    p.add_argument("--vigilancia-vips", type=Path)
    p.add_argument("--exigir-cobertura", action="store_true",
                   help="sale 3 si falta evidencia; éxito sigue siendo condicional")
    a = p.parse_args()
    if (a.periodo_s <= 0 or a.muestras_por_tanda < 2 or
            not 0 < a.duracion_tanda_s <= a.periodo_s or
            a.hasta_epoch <= a.desde_epoch):
        p.error("periodo y rango temporal inválidos")
    base = a.manifiesto.parent
    entradas = json.loads(a.manifiesto.read_text(encoding="utf-8-sig"))["tandas"]
    tandas = [{"previsto_epoch": e["previsto_epoch"],
               "sensor1": json.loads((base / e["sensor1"]).read_text(encoding="utf-8-sig")),
               "dc1": json.loads((base / e["dc1"]).read_text(encoding="utf-8-sig"))}
              for e in entradas]
    resultado = auditar_serie(tandas, leer_jsonl(a.vig_sensor),
                              leer_jsonl(a.vig_dc), a.desde_epoch,
                              a.hasta_epoch, a.periodo_s, a.muestras_por_tanda,
                              a.duracion_tanda_s, a.modo,
                              leer_jsonl(a.vigilancia_vips) if a.vigilancia_vips else None)
    a.salida.write_text(json.dumps(resultado, ensure_ascii=False, indent=2) + "\n",
                        encoding="utf-8")
    if a.exigir_cobertura and resultado["estado"] == "no_pasa":
        sys.exit(3)
