# Bases de las convocatorias de Justicia (turno libre) — estructura del examen

Fuente única y oficial: **Orden PJC/1549/2025, de 22 de diciembre** (BOE núm. 314, 30-12-2025,
**BOE-A-2025-27053**), por la que se convocan los procesos selectivos de acceso libre a los Cuerpos
de Gestión Procesal y Administrativa, Tramitación Procesal y Administrativa y Auxilio Judicial
(Anexos III, IV y V). El texto se ha leído directamente del PDF del BOE (workflow de solo lectura
`descubrir-convocatorias-justicia.yml`, opción `bases`); no hay nada copiado de terceros.

La promoción interna del Cuerpo de Tramitación es otra orden (Orden PJC/1550/2025, BOE-A-2025-27054) y
**no** está recogida aquí: la web prepara el turno libre.

## Plazas convocadas (OEP 2025, Real Decreto 651/2025)
| Cuerpo | Plazas totales | Cupo general | Reserva discapacidad (≥ 33 %) |
|---|---|---|---|
| Gestión Procesal y Administrativa (A2) | 725 | 652 | 73 |
| Tramitación Procesal y Administrativa (C1) | 1155 | 1039 | 116 |
| Auxilio Judicial (C2) | 425 | 382 | 43 |

Los tres procesos se celebran el mismo día y hora; el primer ejercicio se realiza dentro de los tres
meses siguientes a la publicación (base 7.1) y todos los ejercicios de un cuerpo van seguidos, en un
único acto. Las plantillas correctoras se publican en un máximo de dos días. Los exámenes son
eliminatorios.

## Estructura de los ejercicios
| | Gestión Procesal (A2) | Tramitación Procesal (C1) | Auxilio Judicial (C2) |
|---|---|---|---|
| **1.er ejercicio** (test teórico) | 100 preguntas (+4 reserva), 4 opciones | 100 (+4 reserva); temas 1 a 31 | 100 (+4 reserva) |
| Duración | 100 min | 100 min | 100 min |
| Puntuación | 0–60 (acierto 0,60; error y respuesta múltiple −0,15) | igual | igual |
| Mínimo para superar | 30 puntos | 30 puntos | 30 puntos |
| **2.º ejercicio** (práctico, test sobre caso) | 10 preguntas (+2 reserva) sobre 1 caso práctico | 10 (+2 reserva) sobre 1 caso práctico (temas 1–31) | 40 preguntas (+2 reserva) sobre **2 casos** de diligencia judicial |
| Duración | 30 min | 30 min | 60 min |
| Puntuación | 0–15 (acierto 1,5; error −0,30) | 0–20 (acierto 2; error −0,50) | 0–40 (acierto 1; error −0,25) |
| Mínimo | 7,5 puntos | 10 puntos | 20 puntos |
| **3.er ejercicio** | Desarrollo escrito: 5 preguntas de contenido procesal (temas 17–39 y 43–67), 45 min, 0–25 (máx. 5 por pregunta), mínimo 12,5 | Test de ofimática (Windows 10/11 y Microsoft 365 de escritorio, temas 32–37): 20 preguntas (+4 reserva), 40 min, 0–20 (acierto 1; error −0,25), mínimo 10 | — (solo dos ejercicios) |
| Puntuación final | Suma de los 3 ejercicios | Suma de los 3 ejercicios | Suma de los 2 ejercicios |

En caso de anulación de preguntas ordinarias, el Tribunal las sustituye por las de reserva por su orden
(mismo acuerdo de anulación). Desempate: mayor nota del 1.º, luego del 2.º, luego del 3.º y, por último,
la letra «U» del primer apellido (Resolución de 28-07-2025 de la Secretaría de Estado de Función Pública).

## Cómo se refleja en la web
- **Simulacro oficial** (`oposiciones.py`, `simulacro_oficial`): reproduce el 1.er ejercicio de los tres
  cuerpos → **100 preguntas en 100 minutos**, preguntas de `examenes_oficiales_<CUERPO>` con
  `activa != false`. El 2.º ejercicio (casos prácticos) y el 3.º no se sirven en el Test Oficial (los casos
  están guardados como `tipo: caso_practico`, fuera del banco de test).
- **Corrección**: la web puntúa todos los tests con su criterio común (aciertos − fallos/3, nota sobre 10,
  aprobado ≥ 5). El examen real de Justicia penaliza **un cuarto** del valor de acierto (0,15 sobre 0,60) y
  se aprueba con 30 de 60 (5 sobre 10). Es una pequeña diferencia de método (la web es algo más exigente con
  los fallos) que se deja como mejora opcional: un criterio por oposición tocaría estadísticas e historial.
- Las convocatorias anteriores (JUS/2015–2022) tenían otros formatos (p. ej. 2017: 100 test con error −0,25);
  las preguntas se conservan igual, pero el simulacro sigue la convocatoria vigente.
