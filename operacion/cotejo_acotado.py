"""Ejecuta un cotejo particionado acotado; no abre conexiones de laboratorio."""
import argparse
import fcntl
import json
import os
from pathlib import Path
import resource
import shutil
import subprocess
import sys
import time

LOCK = Path(__file__).with_name("cierre-temporales.lock")

def ejecutar(raiz, cuota, reserva, registro, orden, cuota_fs=False, montaje_reserva=None):
    raiz = Path(raiz).resolve(strict=True)
    registro = Path(registro)
    def rechazo(rc,motivo):
        if not cuota_fs:return rc  # preservar contrato historico; paso() registra el RC
        with registro.open("a",encoding="utf-8") as f:
            print(json.dumps(dict(rc=rc,motivo=motivo,raiz=str(raiz),cuota_bytes=cuota,
                                  cuota_agregada_fs=cuota_fs,orden_iniciada=False,
                                  instante=time.time())),file=f)
        return rc
    if cuota < 3 * 4096 * 16 or reserva < 0:
        raise ValueError("cuota o reserva invalida")
    # Inodo comun instalado: todas las identidades pueden leer/bloquear, nunca reescribirlo.
    with LOCK.open("rb") as candado:
        try:
            fcntl.flock(candado, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            return rechazo(75,"cotejo_concurrente")
        usados = sum(p.stat().st_size for p in raiz.rglob("*") if p.is_file())
        restante = cuota - usados
        if cuota_fs:
            # El limite agregado lo impone un FS dedicado, no RLIMIT_FSIZE.
            st = os.statvfs(raiz)
            if not os.path.ismount(raiz) or st.f_blocks * st.f_frsize > cuota:
                return rechazo(74,"cuota_o_reserva_no_disponible")
            if montaje_reserva is None or shutil.disk_usage(montaje_reserva).free < reserva:
                return rechazo(74,"cuota_o_reserva_no_disponible")
            if os.stat(montaje_reserva).st_dev == os.stat(raiz).st_dev:
                return rechazo(74,"cuota_o_reserva_no_disponible")
            restante = st.f_bavail * st.f_frsize
            if restante < 16 * 4096:
                return rechazo(74,"cuota_o_reserva_no_disponible")
            limite = (restante // 4096) * 4096
        else:
            # Compatibilidad de ensayos/historicos: limite conservador por fichero.
            if restante < 3 * 4096 * 16 or shutil.disk_usage(raiz).free < reserva + restante:
                return rechazo(74,"cuota_o_reserva_no_disponible")
            limite = (restante // (3 * 4096)) * 4096
        env = dict(os.environ, CF_SQLITE_MAX_BYTES=str(limite), TMPDIR=str(raiz),
                   SQLITE_TMPDIR=str(raiz), PYTHONDONTWRITEBYTECODE="1")
        def limites():
            resource.setrlimit(resource.RLIMIT_FSIZE, (limite, limite))
            resource.setrlimit(resource.RLIMIT_AS, (4_000_000 * 1024,) * 2)
        t0 = time.time()
        # No shell y no reintento. El modulo conserva SQLite parcial si falla.
        try:
            p = subprocess.run([*orden, "--temporales", str(raiz)], env=env, preexec_fn=limites, timeout=1800)
            codigo = p.returncode if p.returncode >= 0 else 128 - p.returncode
        except subprocess.TimeoutExpired:
            codigo = 124
        despues = sum(p.stat().st_size for p in raiz.rglob("*") if p.is_file())
        fila = dict(inicio=t0, fin=time.time(), rc=codigo,
                    cuota_bytes=cuota, retenido_antes_bytes=usados,
                    limite_por_fichero_bytes=limite, retenido_despues_bytes=despues,
                    concurrencia_maxima=1, raiz=str(raiz), cuota_agregada_fs=cuota_fs)
        with registro.open("a", encoding="utf-8") as f:
            print(json.dumps(fila), file=f)
        return codigo

def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--montaje-reserva", type=Path)
    ap.add_argument("--cuota-fs", action="store_true", help="exige filesystem dedicado con cota agregada")
    ap.add_argument("--raiz", type=Path, required=True)
    ap.add_argument("--cuota-bytes", type=int, required=True)
    ap.add_argument("--reserva-bytes", type=int, required=True)
    ap.add_argument("--registro", type=Path, required=True)
    ap.add_argument("orden", nargs=argparse.REMAINDER)
    a = ap.parse_args()
    orden = a.orden[1:] if a.orden[:1] == ["--"] else a.orden
    if not orden:
        ap.error("falta orden")
    try:
        return ejecutar(a.raiz, a.cuota_bytes, a.reserva_bytes, a.registro, orden, a.cuota_fs, a.montaje_reserva)
    except (OSError, ValueError) as e:
        print(str(e), file=sys.stderr)
        return 74

if __name__ == "__main__":
    raise SystemExit(main())
