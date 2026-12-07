# Intervalos: conciliacion y procedimiento prospectivo

Los originales no cambian. Fuentes: [ejecucion conservada](../hora-adquisicion-v3-2026-12-06/ejecucion.json), [eventos del archivador](archivador-intervalos.json), lanzamiento/cierre y codigo operativo. Todos los epochs son segundos UTC.

| Fase o marca | Valor real/previsto |
|---|---|
| Preparacion/lanzador T_ARCH | 1796616396, etiqueta planificada archivador_desde; no es el arranque real |
| Sondeo SPAN | 04:06:59.433 UTC; antes del archivador, para cubrir el anillo previo |
| Inicio manifiesto archivador | 1796616458.569987 (04:07:38.569987 UTC) |
| Inicio efectivo de seleccion anillo | 1796616428.5699706, 30 s antes; primer paquete conservado 1796616426.987178 por rotacion de archivos |
| Sondas funcionales con captura abierta | ultima termina 1796616459.666025; no son generacion util |
| Guarda desde ultima sonda | 240 s: generacion no antes de 1796616699.666025; se redondea a 1796616700 |
| Preflight efectivo | 04:07:49.292 UTC; incluye cobertura de reglas/recursos |
| Generacion prevista | [1796616960,1796620560], 3600 s |
| Generacion real por perfiles/entorno final | [1796616966.412896,1796617595.786308], 629.373412 s |
| Captura prevista del lanzador | hasta 1796620680 (fin generador previsto +120 s) |
| Tope de seguridad | 1796624280, actualizado desde 1796627466; no es el fin util |
| Senal SIGINT al archivador | 04:26:36.407827 UTC, tras veto; no es fin natural |
| Hasta efectivo del archivador | 1796617600.3139346, valor dinamico de parada |
| Fin manifiesto archivador | 1796617610.361785; evento fin 04:26:50.706226 |
| Ultimo paquete archivado | 1796617602.952238 |

`--hasta-epoch 0` es explicito en lanzar_v2.sh. Archivar.__init__ guarda ese argumento en `hasta_planificado_epoch`; el proceso inicialmente espera un fin dinamico. El tope absoluto va en HASTA_MAX_EPOCH y se actualizo al plan definitivo. En cierre natural, el vigia escribe HASTA_EPOCH desde el fin real del generador +120 s. En este aborto no existe HASTA_EPOCH: SIGINT provoca parada incompleta y fija hasta efectivo. Por eso el cero original es coherente con la interfaz usada, aunque el nombre del campo sea ambiguo. No significa fin epoch Unix ni ausencia de tope. Se propone documentar o añadir en una revision futura campos separados `modo_fin=dinamico`, `hasta_argumento_inicial`, `hasta_plan_lanzador`, `hasta_efectivo` y `tope_seguridad`, sin sobreescribir el campo historico.

## Periodo util y cobertura DNS

Para esta revision **C10 formal conserva** `[manifiesto.inicio, manifiesto.fin]` del archivador, no primer/ultimo paquete ni solo generacion. Las guardas y preparacion explican por que ese intervalo es mayor. El periodo util de generacion se declara aparte: plan previsto y periodo realmente alcanzado. No se recorta la captura retrospectivamente para que DNS apruebe. En el aborto, mas de ocho minutos de captura previa y solo diez de generacion dejan el primer DNS fuera del primer cuarto: eso sigue siendo falta de evidencia.

Para una futura hora, registrar antes del inicio tres intervalos distintos: preparacion/guardas, generacion util de 3600 s y captura completa. La cobertura obligatoria DNS se calcula sobre captura completa con la misma regla de cuartos y minimo 30 pares; una tabla adicional por periodo util no sustituye ese criterio. Garantizar significa planificar y verificar las anclas, no dar por realizado lo previsto: los intercambios del generador elegibles deben aparecer en ambos cuartos, con referencias abiertas y comparaciones completas. Si faltan o se aborta antes, C10 no aprueba; no se agregan sondas retrospectivas al denominador.

Si a=arranque del archivador, b=fin efectivo y g0/g1 son tiempos de las primeras/ultimas DNS elegibles, comprobar `g0 <= a+(b-a)/4` y `g1 >= a+3*(b-a)/4`. Antes de lanzar, calcular estas desigualdades con el calendario previsto mas margenes registrados; despues, evaluarlas con marcas reales. El generador aleatorio actual no garantiza una DNS en un instante concreto: para garantizar anclas se necesita un calendario explicito de DNS identificadas dentro del trafico util, acordado antes y sin contarlas como transacciones espontaneas. **Ese cambio de programa no se implemento ni adopto aqui**; mientras falte, solo puede comprobarse cobertura observada, no prometerla.

La comprobacion corta propuesta declara captura [T0+8,T0+200], DNS a 48,52,...,172 y periodo diagnostico util [48,176]. Tiene 32 intercambios previstos, primer DNS antes del cuarto inicial (56) y ultimo despues del cuarto final (152). Se requiere confirmar esas relaciones con capturas reales, no solo con el plan; cualquier retraso que impida cumplir invalida. Ese trafico es diagnostico identificado y no modifica C10 historico ni crea una hora de seis perfiles. Incluye 40 s previos y 28 s posteriores al trafico DNS para observar preparacion/parada, no pretende sustituir las guardas de 240 s del lanzador de una hora. El maximo total de la comprobacion sigue siendo 240 s.

La propuesta NTP de 16 s por consulta/180 s por tanda no cabe en el contrato operativo actual de ocho consultas en unos 30 s. Debe revisarse e integrarse antes de una futura hora, sin estirar los plazos vigentes en una ejecucion. Ningun archivo operativo del supervisor, controlador, vigia, C10 o archivador se cambio para introducir esa propuesta. Solo la asociacion TX V3 esta corregida y probada offline.
