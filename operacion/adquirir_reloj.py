"""Carga explícita del adquirente nativo; sin fallback ni selección de muestras."""
import ctypes
from pathlib import Path


def cargar():
    lib = ctypes.CDLL(str(Path(__file__).with_name('adquirir_reloj.so')), use_errno=True)
    fn = lib.cf_clock_read
    fn.argtypes = [ctypes.POINTER(ctypes.c_int64)]
    fn.restype = ctypes.c_int
    return lib, fn


def leer(fn):
    valores = (ctypes.c_int64 * 3)()
    if fn(valores) != 0:
        raise OSError(ctypes.get_errno(), 'clock_gettime nativo falló')
    return tuple(valores)
