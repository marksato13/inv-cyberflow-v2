# Reproducción de la revisión C10

Los originales de los intentos 1–17 están en `evidencias/bloque4/ntp-c10-preparacion-2026-11-30/`; esta carpeta contiene **solo salidas nuevas**. Las tandas no se repitieron.

Desde un clon limpio del commit de esta revisión:

```bash
python3 operacion/reevaluar_ntp_conservado.py \
  evidencias/bloque4/ntp-c10-preparacion-2026-11-30 /tmp/cf-reevaluacion
for f in /tmp/cf-reevaluacion/*.json; do
  cmp "$f" "evidencias/bloque4/ntp-c10-seleccion-supervision-2026-11-30/$(basename "$f")"
done
python3 -m pytest -q tests/test_ntp_comun.py tests/test_c10_componentes.py
sha256sum -c evidencias/bloque4/ntp-c10-seleccion-supervision-2026-11-30/MANIFIESTO-SHA256.txt
```

Para el diagnóstico independiente del piloto, descargar `cf-piloto-v4a-extracto-v2.tgz` de la [release aprobada](https://github.com/marksato13/inv-cyberflow-v2/releases/tag/piloto-v4a-2026-11-29). En Linux con `gh`, comprobar el paquete SHA-256 `76cde7d1d6ae5a2e1931e5c46a256c40d1e951261cf023c4b06611c365bf5b58` y extraer **solo** el contraste, SHA-256 `999840ac27fedeb70debd6beb60207712d777cb637160a9218b1c7d348095ac6`:

```bash
mkdir -p /tmp/cf-c10-release
gh release download piloto-v4a-2026-11-29 --repo marksato13/inv-cyberflow-v2 \
  --pattern cf-piloto-v4a-extracto-v2.tgz --dir /tmp/cf-c10-release
echo '76cde7d1d6ae5a2e1931e5c46a256c40d1e951261cf023c4b06611c365bf5b58  /tmp/cf-c10-release/cf-piloto-v4a-extracto-v2.tgz' | sha256sum -c -
tar -xzf /tmp/cf-c10-release/cf-piloto-v4a-extracto-v2.tgz -C /tmp/cf-c10-release \
  V2-PILOTO-20261129T204311Z/pruebas/V2-PILOTO-20261129T204311Z/calidad-contraste-dns.json
echo '999840ac27fedeb70debd6beb60207712d777cb637160a9218b1c7d348095ac6  /tmp/cf-c10-release/V2-PILOTO-20261129T204311Z/pruebas/V2-PILOTO-20261129T204311Z/calidad-contraste-dns.json' | sha256sum -c -
python3 operacion/diagnosticar_c10_componentes.py \
  /tmp/cf-c10-release/V2-PILOTO-20261129T204311Z/pruebas/V2-PILOTO-20261129T204311Z/calidad-contraste-dns.json \
  evidencias/bloque4/piloto-integrado-2026-11-29/c10-bloques-piloto.json \
  /tmp/c10-componentes-piloto.json
cmp /tmp/c10-componentes-piloto.json \
  evidencias/bloque4/ntp-c10-seleccion-supervision-2026-11-30/c10-componentes-piloto.json
```

`vigilante-smoke-*` contiene únicamente 8 s de prueba técnica de reloj, con sus códigos, hashes y auditoría. `estado-relojes-y-marcas.txt` es una lectura puntual posterior al piloto; no forma parte de sus marcas originales. Los intentos fallidos de las pruebas se conservan con su explicación en el informe.
