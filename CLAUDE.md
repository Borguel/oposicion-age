# Rama de trabajo

`main` es la rama de despliegue real en Render (la que usan ambos servicios,
`oposicion-age` y `oposicion-age-frontend`) y la rama de trabajo principal.
`claude/exam-prep-web-platform-07flxz` fue la rama de despliegue anterior;
ya no la usa Render.

Todo el desarrollo, commits y push deben ir a `main` salvo que el usuario
pida explícitamente lo contrario.

## Costes de DeepSeek (regla del dueño, 15-12-2026)

DeepSeek cobra el DOBLE en hora cara: lunes a viernes de 01:00 a 04:00 y de 06:00 a 10:00 UTC (02-05 y 07-11 en hora
española en invierno; 03-06 y 08-12 en verano). Sábado y domingo, todo el día es barato. Ayer se gastó dinero «a lo tonto»;
por eso, ANTES de lanzar o proponer cualquier tarea con DeepSeek (workflows con `DEEPSEEK_API_KEY`, scripts de
explicaciones/vigencia/etiquetado/generación de preguntas o temario):

1. Comprueba la franja: `python3 tarifa_deepseek.py` (dice si es BARATA o CARA y cuándo vuelve la barata).
2. Si es CARA, NO la lances: díselo al dueño y programa el lanzamiento para el inicio de la hora barata (`send_later`).
   El parámetro `forzar_hora_cara` de los workflows solo se usa si el dueño lo pide expresamente.
3. Usa siempre `deepseek-v4-flash` sin razonamiento; `deepseek-v4-pro` solo con permiso expreso (es mucho más caro).
4. Haz primero la vista previa/estimación de coste y pide confirmación si pasa de ~1 €. Los lotes grandes, mejor en fin de semana.
5. Revisa cada cierto tiempo (mensual) que las franjas y precios no han cambiado (`tarifa_deepseek.py`, `coste_ia.py`).
Los workflows con DeepSeek ya incluyen un primer paso que se niega a seguir en hora cara.

## graphify

This project has a knowledge graph at graphify-out/ with god nodes, community structure, and cross-file relationships.

Rules:
- For codebase questions, first run `graphify query "<question>"` when graphify-out/graph.json exists. Use `graphify path "<A>" "<B>"` for relationships and `graphify explain "<concept>"` for focused concepts. These return a scoped subgraph, usually much smaller than GRAPH_REPORT.md or raw grep output.
- If graphify-out/wiki/index.md exists, use it for broad navigation instead of raw source browsing.
- Read graphify-out/GRAPH_REPORT.md only for broad architecture review or when query/path/explain do not surface enough context.
- After modifying code, run `graphify update .` to keep the graph current (AST-only, no API cost).
