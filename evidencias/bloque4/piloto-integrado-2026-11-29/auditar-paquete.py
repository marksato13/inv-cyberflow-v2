#!/usr/bin/env python3
"""Verifica hashes y barrido independiente de IP/MAC del extracto V4-a."""
import argparse
import gzip
import hashlib
import ipaddress
import json
import re
import socket
import struct
from pathlib import Path

POBLACION = {f"10.10.20.{i}" for i in range(21, 27)}
PERMITIDAS = POBLACION | {"10.10.30.10", "10.10.10.20"}
PUERTAS_LABORATORIO = {"10.10.10.1", "10.10.20.1", "10.10.30.1", "10.10.60.1", "10.10.99.1"}
IP = re.compile(r"(?<![\d.])(?:\d{1,3}\.){3}\d{1,3}(?![\d.])")
MAC = re.compile(r"(?i)\b(?:[0-9a-f]{2}:){5}[0-9a-f]{2}\b")


def bytes_sha(ruta):
    h = hashlib.sha256()
    with ruta.open("rb") as f:
        for trozo in iter(lambda: f.read(1 << 20), b""):
            h.update(trozo)
    return h.hexdigest()


def paquetes(ruta):
    abrir = gzip.open if ruta.suffix == ".gz" else open
    with abrir(ruta, "rb") as f:
        global_header = f.read(24)
        if len(global_header) != 24:
            raise ValueError("cabecera PCAP corta")
        magia = global_header[:4]
        if magia in (b"\xd4\xc3\xb2\xa1", b"\x4d\x3c\xb2\xa1"):
            endian = "<"
        elif magia in (b"\xa1\xb2\xc3\xd4", b"\xa1\xb2\x3c\x4d"):
            endian = ">"
        else:
            raise ValueError("magia PCAP inesperada")
        enlace = struct.unpack(endian + "I", global_header[20:24])[0]
        if enlace not in (1, 113, 276):
            raise ValueError(f"enlace inesperado {enlace}")
        while cabecera := f.read(16):
            if len(cabecera) != 16:
                raise ValueError("cabecera de trama corta")
            longitud = struct.unpack(endian + "IIII", cabecera)[2]
            trama = f.read(longitud)
            if len(trama) != longitud:
                raise ValueError("trama corta")
            if enlace == 1:
                if len(trama) < 14:
                    raise ValueError("Ethernet corto")
                for mac in (trama[:6], trama[6:12]):
                    if mac not in (b"\x00" * 6, b"\xff" * 6) and mac[0] != 2:
                        raise ValueError("MAC sin seudónimo")
                offset = 12
                tipo = struct.unpack("!H", trama[offset:offset + 2])[0]
                while tipo in (0x8100, 0x88A8):
                    offset += 4
                    tipo = struct.unpack("!H", trama[offset:offset + 2])[0]
                ip = offset + 2 if tipo == 0x0800 else None
            elif enlace == 113:
                ip = 16 if len(trama) >= 16 and trama[14:16] == b"\x08\x00" else None
                if len(trama) >= 12 and struct.unpack("!H", trama[4:6])[0] == 6:
                    mac = trama[6:12]
                    if mac not in (b"\x00" * 6, b"\xff" * 6) and mac[0] != 2:
                        raise ValueError("MAC SLL sin seudónimo")
            else:
                ip = 20 if len(trama) >= 20 and trama[:2] == b"\x08\x00" else None
                if len(trama) >= 18 and trama[11] == 6:
                    mac = trama[12:18]
                    if mac not in (b"\x00" * 6, b"\xff" * 6) and mac[0] != 2:
                        raise ValueError("MAC SLL2 sin seudónimo")
            if ip is None or len(trama) < ip + 20:
                raise ValueError("trama sin IPv4 válido")
            par = {socket.inet_ntoa(trama[ip + 12:ip + 16]),
                   socket.inet_ntoa(trama[ip + 16:ip + 20])}
            if not par & POBLACION or not par <= PERMITIDAS:
                raise ValueError(f"IP ajena {par}")
            yield 1


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--paquete", type=Path, required=True)
    p.add_argument("--salida", type=Path, required=True)
    a = p.parse_args()
    paquete = a.paquete
    manifest = (paquete / "MANIFIESTO-PAQUETE.sha256").read_text().splitlines()
    hashes = []
    for linea in manifest:
        esperado, nombre = linea.split("  ", 1)
        ruta = paquete / nombre
        if not ruta.is_file() or bytes_sha(ruta) != esperado:
            hashes.append(nombre)
    pcaps = sorted(paquete.rglob("*.pcap")) + sorted(paquete.rglob("*.pcap.gz"))
    total, errores = 0, []
    for ruta in pcaps:
        try:
            total += sum(paquetes(ruta))
        except (OSError, EOFError, ValueError, struct.error) as exc:
            errores.append({"fichero": str(ruta.relative_to(paquete)), "error": str(exc)})
    eves = sorted(paquete.rglob("eve-*.json"))
    eventos = 0
    for ruta in eves:
        for i, linea in enumerate(ruta.read_text(encoding="utf-8").splitlines(), 1):
            try:
                evento = json.loads(linea)
                par = {evento.get("src_ip"), evento.get("dest_ip")}
                if not par & POBLACION or not par <= PERMITIDAS or "ether" in evento:
                    raise ValueError(f"evento ajeno o MAC en línea {i}")
                eventos += 1
            except (ValueError, TypeError) as exc:
                errores.append({"fichero": str(ruta.relative_to(paquete)), "error": str(exc)})
    texto_ajeno, mac_ajena = set(), set()
    for ruta in paquete.rglob("*"):
        if not ruta.is_file() or ruta.suffix not in (".json", ".jsonl", ".csv", ".txt", ".log", ".md"):
            continue
        for ip in IP.findall(ruta.read_text(encoding="utf-8", errors="replace")):
            try:
                ipaddress.ip_address(ip)
            except ValueError:
                continue
            if ip in PERMITIDAS | PUERTAS_LABORATORIO or ip.startswith(("198.51.100.", "203.0.113.")) or \
                    (ip.startswith("10.10.") and ip.endswith(".0")):
                continue
            texto_ajeno.add(ip)
        for mac in MAC.findall(ruta.read_text(encoding="utf-8", errors="replace")):
            if not mac.lower().startswith(("02:", "ff:", "00:")):
                mac_ajena.add(mac)
    salida = {"manifestados": len(manifest), "hashes_distintos": hashes,
              "pcap_ficheros": len(pcaps), "tramas_experimentales": total,
              "eve_ficheros": len(eves), "eventos_eve_experimentales": eventos,
              "errores_pcap_eve": errores[:20], "ip_ajenas_texto": sorted(texto_ajeno),
              "mac_ajenas_texto": sorted(mac_ajena),
              "clave_hmac_incluida": any("clave-extracto" in x.name for x in paquete.rglob("*"))}
    a.salida.write_text(json.dumps(salida, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(salida, ensure_ascii=False))
    return int(bool(hashes or errores or texto_ajeno or mac_ajena or salida["clave_hmac_incluida"]))


if __name__ == "__main__":
    raise SystemExit(main())
