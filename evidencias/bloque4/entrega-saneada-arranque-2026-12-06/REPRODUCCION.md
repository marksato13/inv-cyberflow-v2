# Reproduccion offline

Dependencias: Python 3.12 o posterior, solo biblioteca estandar. Sin pip, SSH, acceso al laboratorio ni generacion.

```sh
git clone https://github.com/marksato13/inv-cyberflow-v2.git
a=65c5881ada50f9b663ebd199664c1dee8c75d1a3
git -C inv-cyberflow-v2 checkout "$a"
cd inv-cyberflow-v2
python evidencias/bloque4/entrega-saneada-arranque-2026-12-06/reproducir.py
```

Sustituir COMMIT_DE_ENTREGA por el hash del enlace de entrega. Salida esperada: resultado-reproduccion.json; rc0 significa reproduccion correcta del **dictamen no aprobado**, no aprobacion del ensayo. El script verifica SHA256.json.

Recalcula las 16 comparaciones internas NTP, aristas publicadas del vigilante, integridad 7/8 frente a 8/8, medianas C10 y conteos por perfil/tramo. Recalcula motivos y no_aprobada desde manifiestos/invalidacion/criterios. Coteja la parada y estados publicados. No recalcula extraccion de PCAP/EVE ni procedencia de los emparejamientos DNS: ver limites del informe. Los campos omitidos no son sustituidos por muestras sinteticas.

El comparador aritmetico sigue operacion/sondar_ntp_kernel.py de 1dab27e; la condicion de ocho muestras sigue regla_temporal_prospectiva.py. No aplica la tolerancia de lectura lenta del vigilante a una consulta NTP fallida.

Verificacion realizada desde un clon limpio de 65c5881: rc0 y salida JSON identica a resultado-reproduccion.json. Registro: [verificacion-clon.json](verificacion-clon.json). El commit posterior agrega este registro y fija la referencia del comando; no cambia las entradas ni el calculo.
