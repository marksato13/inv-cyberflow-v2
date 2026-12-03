# B4: viabilidad del control local y propuesta prospectiva

Estado: propuesta para revisiÃ³n, **no adoptada ni desplegada**. Base examinada `005448b`, cÃ³digo operativo de la correcciÃ³n `b43c29d`. No se ejecutaron nuevas sondas, tandas, trÃ¡fico ni cambios de reloj/recursos. El intento `V2-D60-20261203T140809Z` conserva `no_aprobada`, sus originales y la lectura de 61394 ns; el intento anterior y el piloto tampoco se reevalÃºan para aprobarlos.

## DecisiÃ³n recomendada

**No estÃ¡ acreditada la viabilidad de exigir que todas las lecturas sean â‰¤50 Âµs durante una hora, menos aÃºn 49 h.** El adquirente nativo ya eliminÃ³ el intÃ©rprete y la serializaciÃ³n del bracket; no eliminÃ³ la cola observada de latencias. Repetir horas hasta obtener una sin incidentes no resolverÃ­a esa falta de acreditaciÃ³n. Mantener el protocolo estricto es posible como control que falla cerrado, pero no hay evidencia que permita prometer que completarÃ¡ el intervalo.

Recomiendo revisar una alternativa de **comparaciÃ³n observacional por intervalos**, descrita debajo, conservando 50 Âµs como clasificaciÃ³n de calidad de cada lectura y haciendo explÃ­cita la diferencia entre esa clasificaciÃ³n y la aptitud de una comparaciÃ³n. Esto cambia la consecuencia operativa de algunas lecturas lentas: requiere aprobaciÃ³n prospectiva, cÃ³digo y validaciÃ³n conjunta antes de usarse. No es una correcciÃ³n retroactiva ni una forma de declarar continuidad fÃ­sica. Si se exige literalmente cero lecturas >50 Âµs, esta alternativa no satisface ese requisito y debe mantenerse la parada actual.

## 1. Procedencia y finalidad de 50 Âµs

La bÃºsqueda histÃ³rica reproducible es `git log --reverse -S '50_000' -- operacion/sondar_ntp_kernel.py operacion/vigilar_reloj_c10.py`. Hay dos usos distintos:

* En [afc4de0](https://github.com/marksato13/inv-cyberflow-v2/commit/afc4de0), la sonda comparaba dos diferencias de lecturas separadas en Python y rechazaba un residual absoluto >50000 ns con el texto Â«salto de reloj durante consultaÂ». Ese texto no probaba un salto fÃ­sico. El umbral se aplicaba al residual durante la consulta, no a su duraciÃ³n de red.
* En [9ba7c7c](https://github.com/marksato13/inv-cyberflow-v2/commit/9ba7c7c), el vigilante introdujo el rechazo de un bracket RAWâ†’REALTIMEâ†’RAW >50000 ns, junto a muestreo de 1 s, hueco mÃ¡ximo de 1,2 s y detecciÃ³n de desviaciÃ³n de 100 ppm. VÃ©ase [justificaciÃ³n histÃ³rica, secciÃ³n de cotas](BLOQUE4-C10-SELECCION-SUPERVISION-2026-11-30.md). La clasificaciÃ³n por intervalos llegÃ³ en `ca3697a`; la sonda nativa, en `106b58f`.

En esos documentos y commits revisados **no consta una derivaciÃ³n metrolÃ³gica del nÃºmero 50 Âµs desde C10, ni una calibraciÃ³n que lo establezca como lÃ­mite fÃ­sico del laboratorio**. Es una tolerancia operativa de adquisiciÃ³n que luego quedÃ³ expresamente conservada por el protocolo. El hecho numÃ©rico de que 0,05 ms sea el 1 % de 5 ms no demuestra que ese fuera su fundamento ni que acote el error de C10.

Con un bracket coherente de ancho B, la llamada REALTIME queda localizada en algÃºn punto del eje RAW dentro del bracket, bajo el contrato de adquisiciÃ³n. El punto medio tiene incertidumbre de localizaciÃ³n RAW de B/2. Con dos brackets â‰¤50 Âµs, el intervalo de diferencia RAW tiene ancho â‰¤100 Âµs (semiancho â‰¤50 Âµs). Esto **no** acredita exactitud frente a UTC, offset Sensor1â€“DC1, exactitud de las marcas DNS ni ausencia de ajustes entre muestras. La representaciÃ³n en ns no acredita resoluciÃ³n o exactitud de 1 ns.

El requisito que depende directamente de 50 Âµs es la **puerta operativa de vigilancia** de [prospectiva-v1](BLOQUE4-REGLA-PROSPECTIVA-TEMPORAL-2026-12-02.md): `vigilar_reloj_c10.evaluar_lectura` â†’ `auditar_serie_ntp_c10.continuidad_entre_tandas` â†’ `regla_temporal_prospectiva` â†’ `control_temporal_c10`/lanzador/vigÃ­a. Una alerta bloquea o detiene la ejecuciÃ³n. La sonda conserva ademÃ¡s su umbral residual propio de 50 Âµs; no debe confundirse con el umbral de 100 ppm del vigilante.

**C10 formal no contiene el umbral de 50 Âµs.** [revisar_criterios.py, funciones c10 y desfase_dc1_ejecucion](../operacion/revisar_criterios.py) exige NTP inicial/final, medianas absolutas de desfase aparente â‰¤5 ms, al menos 30 transacciones comprobadas y cobertura de los extremos; en ejecuciÃ³n larga comprueba ademÃ¡s los bloques y sus datos suficientes. El control de 50 Âµs condiciona poder ejecutar el diagnÃ³stico autorizado, pero no es una equivalencia ni una prueba de ese criterio formal. No se modifica C10 ni su poblaciÃ³n, agregaciÃ³n, umbral, precedencia de fallos o etiquetas histÃ³ricas.

## 2. QuÃ© estÃ¡ demostrado y quÃ© no

| Estado | Evidencia y alcance | Consecuencia actual; no equivalencia |
| --- | --- | --- |
| Lectura insuficiente | Bracket >50 Âµs, mal formado, comparaciÃ³n ambigua o lectura ausente | Parada actual. No implica que el reloj haya saltado. |
| Exceso temporal demostrado bajo modelo | Todas las posiciones posibles exceden el umbral residual de la sonda o los 100 ppm del vigilante | Parada; registrar umbral/modelo. No permite decidir por sÃ­ solo salto frente a deriva, ni causa fÃ­sica. Una inversiÃ³n REALTIME con RAW creciente vÃ¡lida demuestra no monotonÃ­a observada, no su causa. |
| Falta de cobertura | Hueco >1,2 s, extremo no observado, archivo ilegible, proceso muerto o siguiente muestra ausente | No se interpola como si hubiera evidencia. Parada cuando afecta a vigilancia obligatoria. |
| Integridad de captura | Manifiestos, PCAP/EVE, referencias, hashes, contadores de pÃ©rdida y continuidad propios | Se evalÃºa por separado. Un fallo de vigilancia no demuestra paquetes perdidos; puede impedir comparar sus tiempos. Tampoco una captura Ã­ntegra demuestra sincronizaciÃ³n. |
| AtribuciÃ³n causal indeterminada | Falta una cota fÃ­sica, ancla o correspondencia DNS | No atribuir a reloj/captura/hipervisor. No convertirla automÃ¡ticamente en fallo de captura ni en conformidad C10. |

La [lectura conservada](../evidencias/bloque4/sonda-incremental-2026-12-03/diagnostico-alerta.json) de Sensor1 tiene bracket 61394 ns; respecto a la anterior, residual posible [âˆ’48415, 13167] ns y desviaciÃ³n media posible [âˆ’48,408030, 13,165915] ppm. Es compatible con el umbral observacional de 100 ppm, pero **insuficiente bajo el requisito vigente de bracket**. No existe muestra siguiente: tampoco puede acreditarse recuperaciÃ³n. No hay trazas contemporÃ¡neas suficientes de planificaciÃ³n para atribuir el evento al hipervisor, al invitado, a carga o al intÃ©rprete (este Ãºltimo ya estaba fuera del bracket).

## 3. Viabilidad tÃ©cnica sin cambiar el protocolo

El [anÃ¡lisis offline reproducible](../evidencias/bloque4/viabilidad-lecturas-2026-12-03/resultado.json) enumera las seis series publicadas seleccionadas de las tres fases nativas identificadas: validaciÃ³n R2, vigilancia del primer diagnÃ³stico nativo y vigilancia incremental. No mezcla versiones Python ni cuenta copias duplicadas de originales.

| Fase / host | Lecturas | DuraciÃ³n observada | Mediana bracket ns | MÃ¡ximo ns | >50000 ns |
| --- | ---: | ---: | ---: | ---: | ---: |
| R2 tÃ©cnica / Sensor1 | 611 | 610 s | 202 | 622 | 0 |
| R2 tÃ©cnica / DC1 | 611 | 610 s | 375 | 506 | 0 |
| DiagnÃ³stico previo / Sensor1 | 702 | 701 s | 194 | 515 | 0 |
| DiagnÃ³stico previo / DC1 | 702 | 701 s | 240 | 647 | 0 |
| Incremental / Sensor1 | 332 | 331 s | 189 | 61394 | 1 |
| Incremental / DC1 | 332 | 331 s | 179 | 631 | 0 |

No se estima una probabilidad de fallo de estas series cortas, interrumpidas por reglas de parada y con cargas distintas. Una hora a 1 Hz en dos hosts supone al menos **7202 lecturas** contando ambos extremos; 49 h, **352802**, sin mÃ¡rgenes ni adquisiciones de sonda. Una pasada de 610 s no demuestra un mÃ¡ximo de latencia de una hora ni 49 h.

Una mejora compatible serÃ­a un proceso nativo de adquisiciÃ³n periÃ³dico, con estructuras preasignadas y escritura/instrumentaciÃ³n separadas, conservando cada triple y todo error. PodrÃ­a reducir actividad alrededor de la adquisiciÃ³n; **no hay evidencia de que esa actividad causara la lectura de 61394 ns**, ni una cota de peor caso que garantice â‰¤50 Âµs. La serializaciÃ³n ya estÃ¡ fuera del bracket, por lo que repetir ese cambio no es una soluciÃ³n nueva. No se propone ahora cambiar afinidad, prioridades, recursos del hipervisor, relojes ni hardware. No se compensan sobrecargas ni se selecciona el mÃ­nimo de varias lecturas. Ninguna optimizaciÃ³n queda aprobada solo por reducir la mediana.

## 4. Alternativa prospectiva: incertidumbre y cobertura observada

Nombre reservado de propuesta: `observacion_intervalos_v2`; no existe como modo operativo habilitado. Conserva muestreo de 1 s, hueco mÃ¡ximo 1,2 s, umbral observacional 100 ppm, ocho muestras NTP por host, emparejamiento y vigilancia de identidad vigentes. No introduce otro objetivo general de precisiÃ³n. Inicialmente se limita a la consecuencia del bracket del **vigilante**: no relaja la validaciÃ³n de respuesta, TX/RX ni las insuficiencias de la sonda. Por ello tampoco garantiza que la sonda no pueda bloquear una futura hora.

Para cada fila i se conservan `a_i=RAW_antes`, `w_i=REALTIME`, `b_i=RAW_despuÃ©s`, signos, unidades ns, reloj/host y procedencia. B_i=b_iâˆ’a_i. Una fila B_i>50000 sigue marcada `lectura_insuficiente_50us`; nunca se reetiqueta como lectura estrictamente vÃ¡lida. No se omite ni reemplaza y aparece en conteos, intervalos afectados y manifiestos.

Para dos filas consecutivas originales, sin saltar la lenta, L=a_jâˆ’b_i, U=b_jâˆ’a_i, W=w_jâˆ’w_i. Si 0<Lâ‰¤U y las marcas son Ã­ntegras, la desviaciÃ³n media observable en ppm pertenece a `[(W/Uâˆ’1)*10^6, (W/Lâˆ’1)*10^6]`. Son intervalos deterministas de compatibilidad con las lecturas, **no intervalos de confianza estadÃ­sticos ni cotas absolutas de reloj**. Debe implementarse con enteros/racionales o redondeo hacia fuera; no redondear para aprobar. Las cotas adicionales de API/resoluciÃ³n, si se usan para una afirmaciÃ³n fÃ­sica, necesitan procedencia; no se inventan a partir de la unidad ns.

* Intervalo Ã­ntegramente dentro de [âˆ’100,100] ppm, Uâ‰¤1,2 s: comparaciÃ³n `compatible_observacional`, incluso si alguna fila conserva su marca de insuficiencia de 50 Âµs. Solo acredita que todas las ubicaciones de esas lecturas satisfacen ese **test observado**; no descarta un salto y retorno entre muestras. El estado agregado serÃ¡ explÃ­citamente `observacion_completa_con_incidencias`, no Â«sin lecturas insuficientesÂ».
* Intervalo que cruza el lÃ­mite: comparaciÃ³n insuficiente; **detener**, conservar la incertidumbre y las filas. No esperar repetidamente una lectura favorable.
* Intervalo Ã­ntegramente fuera: exceso operativo demostrado; **detener**, aunque ademÃ¡s haya una lectura insuficiente. Ambas razones permanecen. No convertir Â«exceso operativoÂ» en Â«salto fÃ­sicoÂ».
* Triple ausente/incoherente, Lâ‰¤0, U>1,2 s, pÃ©rdida de proceso/archivo/fuente/identidad: cobertura o referencia no acreditada; **detener**. No conectar la fila anterior con una posterior saltando datos.

No hay reintento local. Una fila lenta compatible puede esperar Ãºnicamente la siguiente **muestra ordinaria programada**, con el plazo mÃ¡ximo ya vigente de 1,2 s para esa arista; la comprobaciÃ³n de esa arista sigue pendiente hasta recibirla. Si falta o es ambigua, se detiene. Se conservan ambos lados de cada fila lenta: arista anteriorâ†’lenta y lentaâ†’siguiente. Si varias lentas consecutivas son comparables, se enumeran todas; no se usa un cupo arbitrario de incidentes ni se oculta su acumulaciÃ³n. Al finalizar, una arista o extremo requerido sin resolver impide aprobar la cobertura. Los tiempos de detecciÃ³n, entrega y parada se registran; un plazo expirado no se corrige retrospectivamente.

**PropagaciÃ³n:** cada consumidor recibe la marca estricta de calidad de fila, el intervalo, el estado de cada arista y sus dependencias. Los DNS que intersecten la regiÃ³n afectada se etiquetan por ID/perfil/bloque; no desaparecen del denominador. Las ventanas que dependan de una comparaciÃ³n obligatoria insuficiente no se declaran completas. PCAP/EVE y marcas originales se conservan, incluso despuÃ©s de una parada; no se reescriben fechas para alinearlas.

Para interpolaciÃ³n **causal**, el intervalo del offset local sobre el eje RAW en una lectura es `[w_iâˆ’b_i,w_iâˆ’a_i]`. Extenderlo a otro instante requiere una cota fÃ­sica justificada de variaciÃ³n, errores instrumentales y de localizaciÃ³n temporal; las expansiones se suman conservadoramente y solo se intersectan cuando comparten reloj/modelo/vigencia acreditados. Por ejemplo, con cota justificada ρ ppm y error instrumental agregado u ns, una envolvente conservadora en un instante RAW t usa Δ=max(|t−a_i|,|t−b_i|) y expande a `[w_i−b_i−u−ρΔ/10^6, w_i−a_i+u+ρΔ/10^6]`. Una intersección vacía de envolventes no se sustituye por una media: denuncia incompatibilidad de datos/modelo y no permite concluir. Sin ρ o u justificados, esta envolvente física no se calcula como si fueran cero. Los ejes RAW de dos hosts no se comparan directamente: la uniÃ³n entre hosts requiere los pares NTP y su emparejamiento documentado. Si la cota fÃ­sica sigue `null`, el intervalo entre anclas para atribuciÃ³n sigue desconocido: **no se usa 100 ppm ni 1000 ppm como sustituto de una calibraciÃ³n**. La vigilancia discreta no llena ese vacÃ­o.

Por tanto, la alternativa puede sostener Ãºnicamente Â«comparaciones observadas compatibles y cobertura de muestreo registradaÂ», no Â«ningÃºn salto en todo el intervaloÂ». Una incertidumbre causal `null` conserva atribuciÃ³n indeterminada sin detener automÃ¡ticamente una captura cuyo protocolo solo exige comparaciÃ³n observacional. Si la conclusiÃ³n cientÃ­fica pretendida exige una cota continua entre anclas, la precondiciÃ³n falta y esa ejecuciÃ³n no debe autorizarse para tal conclusiÃ³n. C10 formal se evalÃºa aparte con sus marcas y reglas originales, incluso si el diagnÃ³stico causal es indeterminado.

## 5. ValidaciÃ³n previa a cualquier adopciÃ³n

1. **RevisiÃ³n del requisito:** aprobar expresamente el cambio de consecuencia de B>50 Âµs y la afirmaciÃ³n observacional permitida. Fijar antes de ejecutar versiÃ³n, registro, alcance, intervalos y supuestos; mantener `prospectiva_v1` como modo histÃ³rico. Sin esta decisiÃ³n, el control actual sigue deteniendo.
2. **Pruebas offline obligatorias:** lÃ­mites exactos 50000/50001 ns, Â±100 ppm y 1,2 s; pausas aisladas y consecutivas; intervalo cruzando el lÃ­mite; salto/exceso real positivo y negativo junto con otra insuficiencia; fila inicial/final ausente, huecos, inversiÃ³n RAW, truncado, muerte de proceso, fallo de escritura y respuesta NTP invÃ¡lida. El fallo demostrado prevalece sin borrar insuficiencias. Ensayar secuencias sintÃ©ticas completas de 1 h y 49 h, no solo repetir una fila correcta. Verificar memoria/tiempo de anÃ¡lisis, cobertura de extremos, conteos y plazos de parada. Es simulaciÃ³n, no estabilidad real acreditada.
3. **Cadena completa:** sonda/vigilante/auditor/controlador con formatos versionados, nunca decidir por coincidencias de palabras en mensajes. Todos consumen los mismos estados; ausencia de campo no equivale a vÃ¡lido. Verificar antes de desplegar y luego hashes/ABI con respaldo. La ruta actual, que trata cualquier `alerta` como veto, no admite esta alternativa mediante un simple cambio de etiqueta.
4. **ValidaciÃ³n real separadamente autorizada:** primero una ejecuciÃ³n tÃ©cnica Ãºnica, preinscrita, de 60 min sin generadores, con mÃ¡rgenes completos y la carga de servicios registrada. Debe cumplir cada comprobaciÃ³n obligatoria y todos los registros/extremos; no se exige una mediana arbitraria ni se ignora una fila lenta. Ante incumplimiento, parar y diagnosticar, sin repetir hasta aprobar. Medir coste de instrumentaciÃ³n fuera del bracket y evoluciÃ³n de servicios/captura V1; esto no acredita el efecto de carga V2 todavÃ­a.
5. **Paso a carga integrada y 49 h:** revisiÃ³n de los resultados y nueva autorizaciÃ³n. La hora sin generadores no acredita la hora integrada; ninguna de las dos certifica 49 h. Durante una futura captura prolongada, misma mÃ¡quina de estados, supervisiÃ³n y regla de interrupciÃ³n durante todo el intervalo efectivo, con C10 por bloque y cierre independiente. Presupuesto de registros y carga debe medirse, no extrapolar solo las latencias medianas.

Los [cinco ejemplos aritmÃ©ticos publicados](../evidencias/bloque4/viabilidad-lecturas-2026-12-03/reproducir.py) verifican comparaciÃ³n compatible, lectura lenta compatible, ambigÃ¼edad prÃ³xima al lÃ­mite, exceso con lectura lenta y hueco. **No implementan la mÃ¡quina de estados ni satisfacen la validaciÃ³n de integraciÃ³n anterior.** El caso histÃ³rico se analiza para explicar la geometrÃ­a; su siguiente muestra falta y su protocolo era distinto: permanece no_aprobada.

## 6. Matriz y estado final

R1.4/R1.6/R2.5: fundamento histÃ³rico rastreado y propuesta publicada; no observaciones completas cerradas. B1â€“B3 conservan lo verificado. B4: operaciÃ³n estricta desplegada intacta; viabilidad de una hora/49 h no acreditada, alternativa pendiente de revisiÃ³n/implementaciÃ³n/validaciÃ³n/autorizaciÃ³n. Los originales privados y saneados se conservan. Solo se recalcularon documentos y ejemplos offline. V2 se verifica detenido mediante consulta de estado; V1 no se altera.
