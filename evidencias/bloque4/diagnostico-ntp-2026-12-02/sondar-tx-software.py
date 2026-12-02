#!/usr/bin/env python3
"""Una sola consulta para comprobar disponibilidad de TX_SOFTWARE; no modifica la sonda vigente."""
import importlib.util
import json
import sys
from pathlib import Path

spec = importlib.util.spec_from_file_location("sonda", sys.argv[1])
sonda = importlib.util.module_from_spec(spec)
spec.loader.exec_module(sonda)
sonda.TX_SCHED = 1 << 1  # SOF_TIMESTAMPING_TX_SOFTWARE
resultado = sonda.medir(sys.argv[2], 1, 0, .8)
print(json.dumps({"host": resultado["origen"], "referencia": resultado["referencia"],
                  "validas": resultado["validas"],
                  "error": resultado["muestras"][0].get("error"),
                  "metodo_solicitado": "TX_SOFTWARE/RX_SOFTWARE, una solicitud"}))
