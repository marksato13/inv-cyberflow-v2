# Indice de conclusiones y evidencia

| Conclusion | Entrada | Tratamiento |
|---|---|---|
| Plan, intervalos, regla, versiones y hashes por equipo | [configuracion.json](configuracion.json) | Cotejo; manifiesto efectivo derivado del despliegue |
| 102315 ns, residual, muestras 5/6/7 y aristas vigilante | [temporal.json](temporal.json) | Recalculo aritmetico; veto 7/8 |
| Quien detuvo, invalidacion posterior y parada final | [parada.json](parada.json) | Eventos y retornos originales saneados |
| Criterios, pasos, manifiestos y global | [resultado.json](resultado.json) | Decision global recalculada desde resumenes; calidad cotejada |
| Conteos por perfil y T1–T5 | [conteos-entradas.json](conteos-entradas.json) | Proyeccion de 1338 filas; conteos recalculados |
| C10 aparente, 1338/419 transacciones | [c10-entradas.json](c10-entradas.json) | Medianas, cobertura temporal y sincronizacion recalculadas/cotejadas |
| Origen y hashes de originales privados | [procedencia.json](procedencia.json) | No permite reconstruir originales |
| Comando y alcance | [REPRODUCCION.md](REPRODUCCION.md) | Solo offline |
| Salida esperada | [resultado-reproduccion.json](resultado-reproduccion.json) | Igualdad verificada |
| Integridad de entrega | [SHA256.json](SHA256.json) | Todos los archivos, excepto el propio manifiesto |

[Informe](INFORME.md). Codigo operativo 1dab27e; commit de entrega: el commit que introduce este directorio, accesible en el historial de Git. No se publica el paquete recursivo previo.

[Verificacion desde clon limpio de 65c5881](verificacion-clon.json).
