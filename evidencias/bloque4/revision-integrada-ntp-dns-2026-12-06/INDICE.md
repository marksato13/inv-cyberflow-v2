# Índice de conclusiones

| Conclusión | Evidencia |
|---|---|
| Separación de cuatro ámbitos y retiro de ocho pares <0,25 ms | INFORME.md, tabla de trazabilidad y fuentes metodológicas |
| Incertidumbre conservada sin cotas inventadas | operacion/diagnostico_ntp.py; tests/test_diagnostico_integrado.py |
| Sonda valida bytes, TX y protocolo; preserva fallos | operacion/sondar_ntp_kernel.py; tests/test_sonda_adquisicion.py; test_diagnostico_integrado.py |
| Supervisor desde arranque hasta cierre, control y vigía reales offline | test_diagnostico_integrado.py; test_arranque_supervision_c10.py; registros de pruebas |
| C10 formal y reglas históricas conservados | tests/test_c10_vigente.py, test_c10_componentes.py, test_atribucion_c10.py, test_cierre_ventana.py; módulos formales no modificados |
| Extracto DNS completo en el ámbito declarado | dns-paquetes.json; dns-verificacion.json; captura/extraer_dns_revision.py |
| Candidatos y diferencias DNS recalculables | dns-relaciones.json; reproducir.py; tests/test_dns_revision.py |
| Límites de publicación y dependencia privada | DNS.md |
| Versiones, integridad y reproducción | SHA256.json; REPRODUCCION.md; registro de clon limpio |

Las rutas de código/tests son relativas a la raíz del repositorio. Los archivos DNS son proyecciones saneadas, no originales ni PCAP sintetizados.
