"""Corte posterior. Conserva todos los picos y la reserva del contrato ensayado."""
import json
from pathlib import Path
import sys
from contrato_campo import construir,serial

base=Path(__file__).resolve().parent

def calcular():
    ultima=json.loads((base/'ultima.json').read_bytes())
    entradas=json.loads((base/'lecturas.json').read_bytes())
    assert not entradas["cuota"]["verificada"]
    assert not ultima["sensor1"]["cuota_montada"] and not ultima["sensor1"]["cuota_directorio"]
    plan,presupuesto=construir(entradas)
    medidas={k:m for r in ultima.values() for k,m in r["montajes"].items()}
    assert set(medidas)==set(presupuesto)
    valores={}
    for m in plan["montajes"]:
        k=m["id"]
        x=medidas[k]
        p=presupuesto[k]
        assert x["dispositivo"]==m["dispositivo"]
        assert p["reserva"]==m["reserva_minima"] and p["libre"]==m["libre_inicial"]
        assert p["pico"]==sum(m[n] for n in ("restante","temporales","drenaje","imagen_pagada"))
        delta=x["libre"]-p["libre"]
        # Atribuir a fondo todo el descenso es una comprobación adicional de la foto.
        # Se conservan íntegras las provisiones en el saldo, sin liberar este importe.
        fondo=m["fondo_no_atribuido"]
        consumo=max(0,-delta)
        saldo=x["libre"]-p["pico"]-p["reserva"]
        valores[k]=dict(libre_inicial=p["libre"],libre_actual=x["libre"],delta_libre=delta,
          dispositivo=x["dispositivo"],pico_completo=p["pico"],reserva_congelada=p["reserva"],
          saldo=saldo,fondo=fondo,descenso_sin_descontar=consumo,
          espacio_suficiente=saldo>=0 and consumo<=fondo,
          umbral_cierre=p["reserva"]+60*m["max_consumo_bytes_s"])
    return valores

if __name__=="__main__":
    if not __debug__: raise SystemExit("Se requieren aserciones")
    b=serial(calcular())
    salida=base/"saldo.json"
    if sys.argv[1:]==["--crear"]:
        with salida.open("xb") as f:f.write(b)
    else:
        assert b==salida.read_bytes()
    print(b.decode())
