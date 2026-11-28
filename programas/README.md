# Programas v3 de 49 h

El contrato normativo es docs/CONTRATO-GENERADOR-49H.md.
Ejecute python programas/generar_programas.py para regenerar los JSON y
python programas/generar_programas.py --comprobar para verificar sus bytes.

| Programa | ID | Duración | Uso |
|---|---|---:|---|
| captura-49h.json | V2-C49 | 176 400 s | Siete jornadas de 7 h, 14 bloques de 3,5 h |
| piloto-integrado.json | V2-P49 | 10 080 s (2 h 48 min) | Siete jornadas de 1 440 s, catorce bloques de 720 s; pulsos J4/J6/J7 tras la guarda E1 |
| prueba-perfiles-aislados.json | V2-T1 | 1 800 s | Un perfil activo en cada tramo de 300 s |
| prueba-niveles-transiciones.json | V2-T2 | 1 440 s | Niveles, bordes internos y ráfagas |

Los bloques tienen tres semillas independientes por perfil: espera, contenido y red.
La captura destina 28 h a entrenamiento, 10,5 h a calibración y 10,5 h a desarrollo.
Los programas anteriores de 42 h y las jornadas independientes se retiraron; permanecen
en el historial de git.
El piloto de 30 min anterior se conserva íntegro en `evidencias/bloque4/piloto-guardas-2026-11-28/piloto-30min-historico.json`.
`python programas/auditar_anclas.py programas/piloto-integrado.json` comprueba las anclas E1 por bloque, perfil y nivel sin generar tráfico.
