# Correccion de arranque del supervisor — 5-dic-2026 (Lima)

Base historica a27134f. No se modifica la conciliacion de 72 entradas, los 600 s aprobados ni el aborto posterior. V1 y C10 historicos se conservan.

La primera fila integra queda pendiente solo dentro de los 3 s originales. No se ocultan fallos/insuficiencias. La segunda fila y comparacion permiten completar una fase explicita de inicializacion; el plazo vencido impide rescatarla. Una puerta adicional V2 precede a toda tanda. Limites 50000 ns, 100 ppm, 1,2 s y frescura 3 s intactos. No se habilita generacion por el estado pendiente.

## Verificacion y versiones

9 regresiones de arranque, incluyendo ejecutar/tanda/esperar reales con procesos y reloj simulados; ilegible, extremo lento, muerto, plazo, tanda bloqueada y fallo/insuficiencia simultaneos. Suite: 487 passed, 12 skipped, 68 subtests; regresion adicional de segunda lectura fuera de plazo: 9/9 del modulo. Primer intento de suite: 486 passed y un fallo de prueba historica por aplicar la puerta fuera de V2; se delimito la puerta a V2, sin debilitar aserciones. Todos los registros se conservan.

Despliegue: se revalidaron las 72 entradas conciliadas, solo se sustituyo ejecutar_supervision_c10.py del bastion, con respaldo verificado. Hash anterior cbbf5a8190826bdb6eb310a7c90db7a90435d59d97cfb440b75609663385c2a6; nuevo 815b7f97df2722a3528e38e0d9ebaba7288204bd72bcaeb1dbf63b683e29b948. Ver despliegue.json y desplegar.py. No se sustituyeron bibliotecas ni copias fuera de funcion.

## Comprobacion tecnica unica

Plan previo: 10 s desde inicio del supervisor operativo, inicializacion <3 s, sin fallo ni tandas ni generacion, parada comprobada. Se ejecuto el CLI completo, sin sustituir sus funciones. El controlador externo solo fija la duracion y cancela despues; las transiciones las registra el propio supervisor. Resultado aprobado: inicializacion 2,017105 s y observacion 10,092148 s. Ambos equipos muestran vacio, primera pendiente, segunda conforme. Parada V2 comprobada, V1 activo, Clientes encendida sin generadores. No se interpreta como cierre observacional de hora: los vigilantes fueron cancelados segun el plan tecnico.

## Reproduccion

Desde la raiz: `python evidencias/bloque4/arranque-supervisor-2026-12-05/reproducir.py`.

Reproduce el aborto con supervisor-anterior.py conservado desde a27134f, contrasta la primera lectura pendiente con el codigo actual, recalcula ambos dictamenes de 600 s y verifica la prueba tecnica. Para reproducir el comando historico original sin cambios, usar un clon en a27134f; el reproductor historico importa el supervisor del checkout y deliberadamente conserva su asercion de aborto.

Regresiones: `python -m pytest tests/test_arranque_supervision_c10.py -v -p no:cacheprovider`.

La continuacion integrada tiene identidad OBS-V2-HORA-20261206T030755Z (UTC; 5-dic en Lima). Resultado y parada se incorporan al concluir. No se autorizan ni se inician 49 h.
