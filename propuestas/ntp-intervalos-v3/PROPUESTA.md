# Propuesta para revisión: adquisición NTP incierta

Estado: propuesta offline, NO desplegada. Base histórica bf54dd6641e8d2dd8a304e024b924312e539d2f9. La ejecución V2-ARRANQUE-D60-20261206T031336Z conserva no_aprobada, sus originales privados y su cierre. No se repite la hora ni se inician 49 h. Este modelo no rehabilita muestras históricas.

## Requisito de ocho

El requisito procede del protocolo local prerregistrado en [control temporal](../../docs/BLOQUE4-C10-CONTROL-TEMPORAL-2026-11-30.md): tres tandas previas, ocho respuestas válidas por equipo, continuidad e identidad común, incertidumbre diagnóstica menor que 0,25 ms. [Selección](../../docs/BLOQUE4-C10-SELECCION-SUPERVISION-2026-11-30.md) fija ocho consultas separadas 4 s. [Atribución prospectiva](../../docs/BLOQUE4-ATRIBUCION-C10-PROSPECTIVA-2026-12-02.md) conserva la integridad y exige justificar cotas externas. Es una puerta de completitud del diagnóstico; no se encontró una derivación de potencia estadística o garantía probabilística que haga de ocho un tamaño universal necesario o suficiente.

El filtro de ocho etapas del [RFC 5905](https://www.rfc-editor.org/rfc/rfc5905.html) no demuestra que nuestra tanda de ocho deba aprobar, ni permite reemplazar una consulta perdida. Esta propuesta conserva ocho posiciones por equipo y todas sus evidencias; ninguna media, mejor pareja o reducción a siete rescata la tanda.

## Por qué abortó la ejecución histórica

En observacion_intervalos_v2 la consulta Sensor1 i=6 tuvo bracket inicial 102315 ns y final 143 ns. Su residual acotado fue [-178,102280] ns: intersecta la región compatible y excede su borde; NO demuestra un salto. La sonda marcó comparacion_relojes:insuficiente antes de completar sus controles posteriores de protocolo. Quedaron siete consultas válidas; la puerta integral de ocho vetó la tanda. Por ello superar 50 µs no es, por sí solo, demostración de exceso. Evidencias y reproducción históricas: [entrega conservada](../../evidencias/bloque4/entrega-saneada-arranque-2026-12-06/INFORME.md). No se presume que el protocolo de esa consulta fuera correcto si no llegó a validarse.

## Tratamiento prospectivo

Separar adquisición, protocolo y aptitud comparativa. Conservar triples RAW–WALL–RAW, cuatro marcas NTP, índices, orden, procedencias y todos los motivos; validar protocolo aunque el bracket sea ambiguo. Pérdida de evidencia, orden imposible, origen/originate incorrectos, KoD, LI=3, versión/modo no admitidos, stratum inválido, marcas nulas o asociación TX ausente impiden continuar. Un exceso operativo demostrado también detiene. La ambigüedad no equivale a corrección ni se convierte en cero incertidumbre.

Una consulta incierta solo sería utilizable condicionalmente si hay un contrato externo revisado de errores de marcas, relación RAW/WALL y variación relativa servidor-cliente, con fuente, cobertura temporal y alcance hasta un ancla común. La [documentación Linux](https://docs.kernel.org/networking/timestamping.html) ubica TX_SCHED antes del planificador y RX_SOFTWARE en recepción del kernel: no son marcas de cable ni por sí mismas cotas completas. No se infiere una tasa física del vigilante de 100 ppm. Tampoco se adopta por defecto el parámetro 1000 ppm del auditor NTP histórico. Ninguna tasa observada certifica su máximo futuro.

Definición condicional, θ = reloj de referencia menos reloj local. Sean t1 TX local, t2 RX servidor, t3 TX servidor, t4 RX local; errores absolutos ui; E una cota externa de |θRX−θTX|; Z una cota para trasladar θTX al ancla común. Retardo unidireccional no negativo da θTX ≤ t2−t1 y θRX ≥ t3−t4. El intervalo exterior al ancla es:

    L = t3-u3-(t4+u4)-E-Z
    U = t2+u2-(t1-u1)+Z

El modelo añade a u1 y u4 los respectivos anchos completos de bracket convertidos mediante una cota superior RAW→WALL, redondeando hacia fuera. Es una envolvente conservadora condicionada al contrato de asociación/mapeo, no una medición de precisión del timestamp. Sin esa cota de conversión, sin E, sin Z o fuera de su cobertura no hay comparación utilizable. L>U se rechaza. El contrato debe cubrir también discontinuidades posibles, reloj servidor, posición de timestamp y separación entre equipos; no basta rellenar parámetros numéricos.

Para dos equipos, θS−θD = DC1−Sensor1: [LS−UD, US−LD]. Se proponen ocho emparejamientos por índice preasignado, todos trasladados al mismo ancla con Z documentado; sin escoger a posteriori la pareja más favorable. Cada semiancho debe ser estrictamente menor que 250000 ns. Esto cambia la selección histórica y la hace más exigente: requiere revisión previa; no es una reinterpretación del C10 formal. Si el intervalo sigue siendo demasiado ancho, hay rechazo, aunque el protocolo sea correcto. Cualquier consulta rechazada detiene la tanda, la serie de tres, el preflight y el cierre simulado.

## Alcance probado y pendiente

[modelo.py](modelo.py) acepta exclusivamente contratos etiquetados supuesto_sintetico. Los números de sus fixtures (E=1000 ns, Z=1000 ns, ui=10 ns, conversión 1:1) son supuestos algebraicos, NO cotas del laboratorio ni configuración propuesta para otra hora. Toda salida mantiene permiso_generacion_real=false. El supervisor operativo rechaza el nombre del nuevo modo; no se modifica ningún módulo de producción.

Las pruebas recorren consulta→tanda→serie→preflight/control→vigía→cierre en una simulación de contrato; además se ejecutan las regresiones reales del modo histórico y su supervisor desde arranque. No equivalen a integrar el modo nuevo en los procesos operativos ni prueban sockets, adquisición real, pérdida de paquetes o tiempos efectivos de parada. Antes de adopción faltan: contratos físicos verificables, adaptador desde evidencia cruda con validación de protocolo (los fixtures usan indicadores explícitos), integración real offline mediante dobles de adquisición/proceso, y revisión de selección por índice, ancla y presupuesto. No hay autorización técnica para repetir una ejecución basada en este prototipo.

Ver [reproducción](REPRODUCCION.md), [matriz e índice](INDICE.md) y [DNS](DNS.md).
