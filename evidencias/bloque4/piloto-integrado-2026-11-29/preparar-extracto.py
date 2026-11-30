#!/usr/bin/env python3
"""Prepara fuera del árbol de originales un extracto publicable del piloto.

Ejecutar solo después de terminar captura y cierre. La clave HMAC queda privada;
el paquete contiene texto saneado y PCAP/EVE limitados al experimento.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import secrets
import shutil
import sys
from pathlib import Path


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--base", type=Path, required=True)
    p.add_argument("--codigo", type=Path, required=True)
    p.add_argument("--id", required=True)
    p.add_argument("--salida", type=Path, required=True)
    p.add_argument("--clave-privada", type=Path, required=True)
    a = p.parse_args()
    for sub in ("operacion", "captura", "extraccion"):
        sys.path.insert(0, str(a.codigo / sub))
    import extracto_experimento as filtro
    import extracto_saneado as texto
    import extraer_v2 as extractor

    cap, pruebas = a.base / "capturas" / a.id, a.base / "pruebas" / a.id
    if not (cap / "manifiesto.json").is_file() or not (pruebas / "criterios.json").is_file():
        raise SystemExit("captura o cierre ausentes; no se prepara el paquete")
    if a.salida.exists():
        raise SystemExit("salida ya existe; conservar el intento anterior")
    a.clave_privada.parent.mkdir(parents=True, exist_ok=True)
    if not a.clave_privada.exists():
        fd = os.open(a.clave_privada, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        with os.fdopen(fd, "wb") as f:
            f.write(secrets.token_bytes(32))
    clave = a.clave_privada.read_bytes()
    if len(clave) != 32:
        raise SystemExit("la clave privada debe tener 32 bytes")

    # Son puertas de enlace de la topología experimental, ya presentes en el
    # contrato público. La comparación de calidad_copias necesita sus valores
    # exactos; no son direcciones de terceros ni datos personales.
    puertas_laboratorio = ("10.10.10.1", "10.10.20.1", "10.10.30.1",
                          "10.10.60.1", "10.10.99.1")
    texto.extraer(pruebas, cap, a.salida, permitidas=puertas_laboratorio)
    poblacion = [f"10.10.20.{i}" for i in range(21, 27)]
    servidores = ["10.10.30.10", "10.10.10.20"]
    p0, c0 = a.salida / "pruebas" / a.id, a.salida / "capturas" / a.id
    (p0 / "registros").mkdir(parents=True, exist_ok=True)
    (c0 / "pcap").mkdir(parents=True)
    (c0 / "eve").mkdir(parents=True, exist_ok=True)
    (a.salida / "informes-filtrado").mkdir()

    inv = {}
    primer_p = next(iter(extractor.leer_contextos_crudos(extractor.rutas_pcap(cap), inv)), None)
    primer_e = next(iter(extractor.leer_eve(cap)), None)
    valores = [x for x in (primer_p.packet.timestamp if primer_p else None,
                          primer_e[0] if primer_e else None) if x is not None]
    if not valores:
        raise SystemExit("captura original sin primer paquete IPv4 ni EVE")
    (a.salida / "informes-filtrado" / "inicio-captura.json").write_text(
        json.dumps({"inicio_epoch": min(valores), "procedencia": "primer paquete IPv4 o EVE original"},
                   indent=2) + "\n", encoding="utf-8")

    informes = []
    fallos = []
    pcap = sorted((cap / "pcap").glob("live-*.pcap*"))
    if not pcap:
        fallos.append("sin PCAP archivado")
    for origen in pcap:
        destino = c0 / "pcap" / origen.name
        try:
            r = filtro.filtrar_pcap(origen, destino, poblacion, servidores, clave)
            informes.append(r)
            if {"cabecera_truncada", "trama_truncada"} & set(r["descartadas_por_motivo"]):
                fallos.append("truncado: " + origen.name)
        except (OSError, ValueError, EOFError) as e:
            fallos.append(f"{origen.name}: {e}")
    for nombre in (f"extremo-{a.id}.pcap", f"dns-{a.id}.pcap"):
        origen, destino = pruebas / "registros" / nombre, p0 / "registros" / nombre
        if not origen.exists():
            fallos.append("ausente: " + nombre)
            continue
        try:
            r = filtro.filtrar_pcap(origen, destino, poblacion, servidores, clave)
            informes.append(r)
        except (OSError, ValueError, EOFError) as e:
            fallos.append(f"{nombre}: {e}")
    eve = cap / "eve" / f"eve-{a.id}.json"
    if eve.exists():
        informes.append(filtro.filtrar_eve(eve, c0 / "eve" / eve.name, poblacion, servidores))
    else:
        fallos.append("EVE archivada ausente")
    with (a.salida / "informes-filtrado" / "archivos.jsonl").open("w", encoding="utf-8") as f:
        for r in informes:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    original = pruebas / "SHA256SUMS"
    if original.exists():
        shutil.copyfile(original, a.salida / "SHA256SUMS-privados.txt")
    else:
        fallos.append("SHA256SUMS de originales ausente")
    (a.salida / "EXTRACTO.json").write_text(json.dumps(
        {"ejecucion": a.id, "pcap_ficheros": len(pcap), "informes": len(informes),
         "fallos": fallos, "clave_hmac": "privada; no incluida"}, indent=2,
        ensure_ascii=False) + "\n", encoding="utf-8")
    sumas = [f"{sha256(f)}  {f.relative_to(a.salida).as_posix()}" for f in sorted(a.salida.rglob("*"))
             if f.is_file() and f.name != "MANIFIESTO-PAQUETE.sha256"]
    (a.salida / "MANIFIESTO-PAQUETE.sha256").write_text("\n".join(sumas) + "\n", encoding="utf-8")
    print(json.dumps({"pcap_ficheros": len(pcap), "fallos": fallos,
                      "ficheros_paquete": len(sumas)}, ensure_ascii=False))
    return 2 if fallos else 0


if __name__ == "__main__":
    raise SystemExit(main())
