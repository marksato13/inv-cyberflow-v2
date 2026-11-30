# CyberFlow V2: recolección de tráfico legítimo

Repositorio independiente de CyberFlow V2: la nueva evaluación pedida en la revisión mayor del artículo 20267855 (IJIES).

Los repositorios y las evidencias de V1 se mantienen intactos:

- `marksato13/inv-cyberflow-sistema`
- `marksato13/inv-cyberflow-tesis-evidencias-2026`

V2 vuelve a capturar los datos y vuelve a entrenar el escalador y el IF, a calibrar y a fijar los umbrales. El código que reutiliza de V1 indica su repositorio, su commit y los cambios hechos (`docs/PROCEDENCIA.md`). V2 no usa los datos, el modelo, el umbral ni los resultados de V1.

**Repositorio:** https://github.com/marksato13/inv-cyberflow-v2

**Estado al 30-nov-2026:** se ejecutó **un solo piloto integrado** de 10 080 s
programados y se completó V4-a. El dictamen formal `piloto_final` fue aprobado;
la [auditoría adicional de anclas](docs/BLOQUE4-PILOTO-V4A-RESULTADO-2026-11-30.md)
observó 106/114 mínimos previstos y limita la representatividad por combinación.
La [matriz B1–B4 vigente](docs/MATRIZ-B1-B4-V4A-2026-11-30.md) distingue lo
comprobado de lo que solo se podrá medir en 49 h. La captura definitiva, ataques
y campañas A/B **no se iniciaron**. El laboratorio quedó detenido para V2.

La [revisión posterior del piloto](docs/BLOQUE4-REVISION-POSPILOTO-2026-11-30.md)
reproduce cuatro medianas C10 abreviadas >5 ms sin cambiar el dictamen formal,
explica cada discrepancia de anclas y detecta **capacidad local insuficiente en
srv-dmz** bajo máximos por minuto. Propone una prueba temporal dirigida, todavía
sin ejecutar, antes de decidir las 49 h. Los [comandos para repetir el análisis](evidencias/bloque4/piloto-integrado-2026-11-29/REPRODUCCION-POSPILOTO.md)
usan solo el clon y la release saneada.

**Actualización posterior:** [la ampliación y el protocolo C10](docs/BLOQUE4-PREPARACION-DIAGNOSTICO-C10-2026-11-30.md)
registran el disco local de srv-dmz ampliado a 36 GiB, ext4/LVM verificados,
hash de la referencia original intacto y holgura positiva bajo máximos por
patrón y globales. El programa de 60 min tiene semillas y tramos congelados,
pero la medición NTP común preliminar excede su objetivo diagnóstico de
0,25 ms; la prueba dirigida requiere mejorar esa medición y autorización
separada. El [registro de intervalos y conteos](evidencias/bloque4/piloto-integrado-2026-11-29/registro-intervalos-conteos.json)
del piloto es reproducible desde el extracto publicado. V2 permanece detenido.

La [revisión NTP con marcas del kernel](docs/BLOQUE4-NTP-KERNEL-C10-2026-11-30.md)
mejoró dos tandas por debajo de 0,25 ms, pero otras superaron el objetivo o
perdieron respuestas. Publica intentos y reevaluaciones; la puerta temporal
de 60 minutos **sigue sin aprobarse**. El piloto histórico no se repitió.

La [revisión de selección, vigilancia y causa C10](docs/BLOQUE4-C10-SELECCION-SUPERVISION-2026-11-30.md)
corrige la puntuación NTP sin cambiar los pares conservados. Un vigilante de
reloj funcionó 8 s en Sensor1 y DC1; la precisión de una hora queda pendiente.
El extracto del piloto indica discrepancia de relojes/marcas y diferencia de
recorrido/marcado, sin permitir repartir retrospectivamente el desfase C10.

El extracto técnico del piloto está en la release
[`piloto-v4a-2026-11-29`](https://github.com/marksato13/inv-cyberflow-v2/releases/tag/piloto-v4a-2026-11-29).
Incluye PCAP/EVE filtrados, textos saneados, hashes y procedencia; los originales
completos permanecen privados. La [guía de reproducción](evidencias/bloque4/piloto-integrado-2026-11-29/publicacion-v2/REPRODUCCION.md)
explica los comandos probados desde un clon limpio, el primer intento fallido
y los dos redondeos numéricos visibles. El código operativo del piloto fue
`9232741`; `4ec2aee` y `078d3bf` son correcciones posteriores verificadas.

**Paquetes reproducibles del Bloque 1:**

- revisión 4 (vigente):
  https://github.com/marksato13/inv-cyberflow-v2/releases/tag/bloque1-r4-2026-11-26. Contiene VD2,
  VD3, VD4 y VD6 con el anillo, el EVE, srv-dmz y DC1 filtrados al tráfico experimental. Sus sha256
  están en `evidencias/bloque1/entradas-r4/SHA256SUMS-bloque1-r4.txt`;
- anterior: https://github.com/marksato13/inv-cyberflow-v2/releases/tag/bloque1-cierre-2026-11-26.

**Estado (28-nov-2026): Bloques 1–3 preparados y código integrado desplegado; Bloque 4 en preparación.**

- El piloto final y las 49 h definitivas, los ataques y las campañas A/B **no se han iniciado**.
- Estado del Bloque 1:
  - `docs/BLOQUE1-REVISION-7-2026-11-26.md`: Suricata por intervalos (pérdida atribuible frente a no localizada, el fallo manda sobre la falta de evidencia), continuidad con `uptime` y paso de cierre comprobado (lo vigente);
  - `docs/BLOQUE1-REVISION-8-2026-11-27.md`: fallo de la suite de r7 (no recuperable, registro completo desde r8), pruebas del sondeo estables con carga, «tcpdump-ring» aclarado (el anillo es `ppi-motor-capture`), memoria de la lectura de la EVE en el cierre y criterios V4-a/V4-b del bloque 4;
  - `docs/BLOQUE1-BLOQUE3-INTEGRACION-2026-11-27.md`: reproducción publicada con las referencias del Bloque 3 y primera prueba técnica sintética de 49 h sobre 2,8 GB;
  - `docs/BLOQUE2-REVISION-2026-11-28.md`: matriz del Excel frente a los seis perfiles y las siete jornadas de 7 h, T1/T2 y pruebas dirigidas; las jornadas reales siguen pendientes;
  - `docs/BLOQUE4-PREPARACION-2026-11-28.md`: despliegue `268083b` con respaldos y hashes y repetición técnica de V4-b; la ampliación posterior de Sensor1 está en `docs/BLOQUE4-AMPLIACION-SENSOR1-2026-11-28.md`. V4-a (cierre completo) sigue pendiente del piloto autorizado;
  - `docs/MATRIZ-UNICA-B1-B4-2026-11-28.md`: requisitos, evidencia, versión, estado y condiciones de cierre B1–B4, clasificados antes/durante piloto y 49 h; incluye la evaluación vigente de C10 sin trasladar automáticamente el hallazgo histórico de DC1;
  - `docs/BLOQUE4-C10-PRECEDENCIA-REPRODUCCION-2026-11-29.md`: precedencia del fallo C10 sobre evidencia faltante, referencias actuales y reproducción histórica por versión; auditoría de la puerta anterior al piloto;
  - `docs/BLOQUE4-POLITICA-EVE-2026-11-29.md`: fila 77, EVE dedicada de V2 sin rotación automática, vigilancia de crecimiento/espacio/continuidad y estado final B1–B4; configuración original de solo lectura en `evidencias/bloque4/eve-politica-2026-11-29/`;
  - `docs/BLOQUE4-CRITERIOS-PROLONGADOS-2026-11-29.md`: lógica basada en evidencia para C7/C9/C11/C12/C13 de 49 h, casos técnicos, referencias versionadas y despliegue, sin ejecutar la captura;
  - `docs/BLOQUE1-REVISION-6-2026-11-26.md`: suficiencia temporal de Suricata (el periodo debe quedar acotado), C9 sin depender de C7, `dictamen_casos` sin copia recursiva, qué valores publicados deciden el dictamen, y dependencias;
  - `docs/BLOQUE1-REVISION-5-2026-11-26.md`: reproducción limpia, Suricata `kernel_drops` (sí se mide),
    conciliación de pendientes y **matriz final del Bloque 1**;
  - `docs/BLOQUE1-REVISION-4-2026-11-26.md`: publicación, reproducción y requisitos por tipo de ejecución;
  - `docs/BLOQUE1-REVISION-3-2026-11-26.md`: VD4/VD6 y C7/C9–C13;
  - `docs/BLOQUE1-REVISION-2-2026-11-26.md`;
  - `docs/BLOQUE1-POLITICA-CALIDAD.md`, `docs/PENDIENTES.md` y `docs/MATRIZ-OBSERVACIONES.md`.
- **VD6** (V2-VD6-20261126T151456Z, código 9196712) es una **verificación dirigida** `aprobada`. Lo
  está solo en los requisitos de ese tipo de ejecución: las comprobaciones de duración prolongada y
  las de otros bloques siguen pendientes aparte. VD3 se conserva como `no_aprobada`.
- **Siguen abiertos:**
  - del propio bloque: la causa interna de la pérdida en el switch;
  - del bloque 3: comprobación integrada de la deduplicación en el cierre real;
  - del bloque 4: preflight aprobado del intervalo efectivo **antes de generar tráfico**; después, cierre completo V4-a, tasas y pico temporal que permitan fijar la capacidad definitiva para 49 h, C10 de la ejecución piloto, continuidad del EVE dedicado y supervisión prolongada.

  Suricata `kernel_drops` se mide y vale 0: la afirmación anterior de «no medible» era falsa
  (REVISION-5 §2).

### Reproducir el Bloque 1 (desde un clon nuevo)

Los programas necesitan Python 3.12 o posterior, solo con la biblioteca estándar. Las pruebas necesitan además pytest (ver «Pruebas» abajo). Para descargar, `gh` o el
navegador. **En Windows**, clona en una carpeta de ruta corta (por ejemplo `C:\r4`) y con
`core.longpaths=true`: algunas rutas de `evidencias/` superan los 260 caracteres. Sin eso, el checkout
queda incompleto (primer intento, `evidencias/bloque1/entradas-r4/REPRODUCCION-CLON-LIMPIO-intento1-fallido.txt`).

```
git clone -c core.longpaths=true https://github.com/marksato13/inv-cyberflow-v2.git
cd inv-cyberflow-v2
gh release download bloque1-r4-2026-11-26 -D descargas
python -X utf8 operacion/verificar_paquetes.py descargas
python -X utf8 operacion/reproducir_dictamen.py
python -X utf8 operacion/recalcular_desde_capturas.py evidencias/bloque1/entradas-r4 --p2 evidencias/bloque1/extractos-539c48e/p2-V2-VD2-20261126T090705Z
```

Resultado esperado: cada guion termina en `GLOBAL SATISFACTORIO` (rc 0). `reproducir_dictamen.py` aplica por omisión `suricata-r5`, `suricata-r6`, `suricata-r7`, `evidencias/bloque3/deduplicacion/` y las [referencias vigentes tras la corrección C9/C12](evidencias/bloque4/referencias-prolongadas-v3-vigentes/LEEME.md), con procedencia y SHA-256 de todas las entradas y salidas. Las [referencias de entrada parcial v2](evidencias/bloque4/referencias-prolongadas-v2-vigentes/LEEME.md), las [referencias de la primera lógica prolongada](evidencias/bloque4/referencias-prolongadas-vigentes/LEEME.md), las [referencias C10 anteriores](evidencias/bloque4/referencias-c10-vigentes/LEEME.md) y las históricas permanecen en sus carpetas. Para reproducir sus **dictámenes** hay que usar también el código de su época: `b29f777` para v2, `586ce96` para la primera lógica prolongada, `e5b5de0` para C10, `906cf99` para B3 y `3755089` para r4, con el comando predeterminado de cada commit. En el código actual `--sin-complemento` selecciona las entradas r4, pero no reproduce sus criterios históricos. Para el recálculo histórico de la extracción desde paquetes filtrados se mantiene `recalcular_desde_capturas.py ... --referencia-extraccion paquete`.

### Pruebas

Además de lo anterior hace falta **pytest** (probado con Python 3.14.3 y pytest 9.0.3). `unittest discover` no recoge las pruebas escritas para pytest.

```
python -m pip install pytest
python -m pytest -q -p no:cacheprovider tests
```

Las pruebas del fragmento de `cerrar_v2.sh` y del preflight necesitan bash (en Windows, Git Bash); sin él se omiten. Cada pasada deja su registro completo (traza de cada fallo, todas las pruebas y un resumen) en `tests/_registros_pytest/<UTC>-<pid>/`, aunque la consola se recorte (REVISION-8 §1). `python tests/carga_sondeo.py --factor 3 ...` repite las pruebas con la máquina cargada. Los resultados del commit integrado están en `docs/BLOQUE1-BLOQUE3-INTEGRACION-2026-11-27.md`.

- `verificar_paquetes.py` comprueba los sha256 frente al manifiesto versionado y extrae los paquetes.
- `reproducir_dictamen.py` rehace el dictamen desde los resultados intermedios: dictamen, motivos,
  criterios y los ocho casos de VD2, VD3, VD4 y VD6 frente a la referencia del laboratorio. Usa por
  omisión los complementos de Suricata r5–r7 y la referencia de deduplicación del Bloque 3. Comprueba
  además el componente de Suricata de C9 y que cada lectura de la supervisión coincida con la EVE.
  Resultados esperados: VD2 `indeterminada`, VD3 `no_aprobada`, VD4 y VD6 `aprobada`.
- `recalcular_desde_capturas.py` rehace cobertura, extremo, DNS, copias y extracción desde los
  PCAP/EVE, y las 45 transacciones de P2.

Qué no puede rehacerse, y por qué, está en `evidencias/bloque1/entradas-r4/LEEME.md`. Comprobado desde una carpeta vacía con estos mismos comandos:

- `C:\r4` con r4: `evidencias/bloque1/entradas-r4/REPRODUCCION-CLON-LIMPIO-intento2.txt`;
- `C:\r5` con r5: `evidencias/bloque1/suricata-r5/REPRODUCCION-CLON-LIMPIO-intento3.txt`.

El primer intento falló por la longitud de las rutas, y su registro se conserva. La comprobación de la referencia integrada actual, desde un clon del commit publicado y sin ficheros locales adicionales, se registra aparte en `docs/BLOQUE1-BLOQUE3-INTEGRACION-2026-11-27.md`.

| Carpeta | Contenido |
|---|---|
| `generador/` | Generador V2: un proceso por perfil, duración finita, semillas, programa por tiempo monotónico, registro por transacción |
| `programas/` | Programa de siete jornadas de 7 h (49 h, sin ejecutar), piloto abreviado y pruebas dirigidas T1/T2, con su generador reproducible |
| `operacion/` | `v2ctl.py`: preflight, iniciar, estado y parar, con un supervisor sin reinicio automático |
| `captura/` | Archivador de PCAP y EVE fuera del anillo de V1 y cruce del registro con la captura |
| `extraccion/` | Extracción V2 (`extraer_v2`, `verificar_v2`, `metadatos_v2`) a partir de los originales |
| `tests/` | Pruebas sin red (`python -m pytest -q -p no:cacheprovider tests`; necesita pytest) |
| `docs/` | Protocolo, aclaraciones, procedencia, comandos, informe de pruebas, pendientes y matriz de observaciones |
| `manifiestos/` | Versiones y sha256 del código, los programas y la evidencia privada |

**Capturas.** Los PCAP y el EVE **completos** no se publican: contienen tráfico de gestión y de
equipos ajenos, y metadatos de aplicación de terceros. Se conservan en almacenamiento privado, y aquí
se publican sus manifiestos y hashes.

Se publican, en la release, extractos filtrados al tráfico experimental. Solo cambian las MAC, que
pasan a un seudónimo. Para P2 se publica un extracto de 6 conexiones. El criterio está en
`evidencias/bloque1/entradas-r4/LEEME.md`.

Los programas solo usan la biblioteca estándar de Python 3.12 o posterior, porque las VM del laboratorio no tienen dependencias instaladas. Las pruebas, además, pytest.
