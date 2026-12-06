# Índice de evidencia y alcance

| Conclusión | Evidencia |
|---|---|
| Ocho es integridad diagnóstica prerregistrada, no tamaño estadístico derivado | PROPUESTA.md y documentos históricos enlazados |
| 102315 ns produjo insuficiencia, no salto demostrado | Entrega histórica enlazada en PROPUESTA.md, temporal.json y su reproducir.py |
| Incertidumbre amplía intervalos; no rescata sin cotas | modelo.py, test_ambigua_conservada_y_cotas_propagadas, test_ambigua_sin_cota_no_se_rescata |
| Protocolo inválido e incertidumbre simultáneos rechazan | test_protocolo_con_bracket_ambiguo, test_perdida_y_protocolo_en_cadena |
| Sin reducción de ocho ni selección favorable | test_denominador_orden_y_duplicados, test_bracket_amplio_toda_tanda_no_mejora |
| Rechazo llega al cierre simulado | test_una_mala_detiene_serie_control_vigia_cierre, test_perdida_y_protocolo_en_cadena, test_fallo_durante_no_aprueba_cierre |
| Separación del supervisor histórico y propuesta | test_modos_separados; pruebas-cadena-historica.json |
| Evidencia ausente, cotas inválidas y exceso no aprueban | test_evidencia_ausente, test_cota_nan_negativa_fuera_de_cobertura, test_exceso_manda_sobre_ausencia |
| Validación offline y límites de integración | pruebas-modelo.json, pruebas-cadena-historica.json, REPRODUCCION.md, PROPUESTA.md |
| PCAP no saneado ni publicado; comprobaciones pendientes exactas | DNS.md |
| Integridad de entrega seleccionada | SHA256.json |

Todos los tests nombrados están en test_modelo.py. Esta propuesta no cambia el dictamen histórico y no certifica un nuevo modo operativo.
