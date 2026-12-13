# Justicia (Auxilio, Tramitación, Gestión): qué está hecho y qué queda pendiente

Última actualización: 13-12-2026 (noche). Las tres oposiciones siguen **ocultas**: solo las ve quien tenga un plan concedido desde
el panel admin (Usuarios → «Planes del cliente»). Nada de esto es público hasta que el dueño dé el visto bueno.

## Hecho
- Alta de las tres oposiciones (ocultas) y temario oficial del BOE cargado (Auxilio 26 temas, Tramitación 37, Gestión 68),
  con Carta de Derechos, Reglamento 3/1995 de Jueces de Paz, Reglamento 1/2005, RD 1065/2015 (LexNET) y RD 937/2003.
- Selector de tests con **títulos cortos** de los temas (las seis oposiciones).
- Exámenes oficiales cargados (preguntas del primer ejercicio y de la prueba adicional; los casos prácticos se guardan aparte y
  no salen en Test Oficial):
  - **Gestión**: PJC/64/2024, PJC/1437/2024 y PJC/1549/2025 (ordinario, incidencias y adicional).
  - **Auxilio**: PJC/64/2024, PJC/1437/2024 y PJC/1549/2025 (ordinario, incidencias y adicional).
  - **Tramitación**: PJC/64/2024, PJC/1437/2024 y PJC/1549/2025 (1.er ejercicio test, 3.er ejercicio de ofimática, e incidencias).
    El 2.º ejercicio (caso práctico) queda guardado aparte. Las incidencias de 2025 están en «A revisar» hasta que el Tribunal
    publique la plantilla definitiva (hoy solo hay provisional).
- Cada pregunta con su tema, la respuesta de la plantilla DEFINITIVA, las anuladas fuera y explicación de las 4 opciones.
- Borrador web (noindex, sin enlazar): guías de los tres cuerpos y cuatro artículos de blog.
- Zona **«A revisar»** en el panel admin (Preguntas → desplegable de estado): preguntas sin publicar que necesitan decisión.

## Pendiente (en orden aproximado)
1. **Convocatorias anteriores** (JUS/1166/2017, JUS/903/2019, JUS/1254/2022, estabilización JUS/1327/2022) de los tres cuerpos:
   formatos distintos (varias «pruebas» por ejercicio, algunas sin cuadernillo). Hay que adaptar el extractor. Tampoco se pudo
   cargar la prueba adicional de Tramitación 2024 (solo hay plantilla, no el cuadernillo con las preguntas).
   Cada lote: extraer → etiquetar → vigencia → cargar → explicaciones.
2. **Revisar las preguntas de «A revisar»** (panel admin → Preguntas): obsoletas por la Ley Orgánica 1/2025 dudosas, preguntas
   sobre normas que el temario aún no incluye (p. ej. Plan de Transparencia Judicial, Instrucción 2/2003 del CGPJ) y
   preguntas con explicación mínima («explicación por revisar»).
3. **Lote 2 de documentos (recibido 13-12-2026)**: Plan de Transparencia Judicial (cargado como texto propio, no tiene artículos), jornada y horarios, RDL 17/1977, Reglamento del
   Registro Civil 1958, 7 instrucciones de la DGSJFP, Instrucciones 2/2003 y 1/2018 del CGPJ y los reglamentos UE 1896/2006,
   805/2004 y 1215/2012 ya están en las especificaciones. Falta: `preview` y `subir` de los tres temarios, re-etiquetar y
   regenerar explicaciones (el texto de las fichas cambia). Ley 52/1997 (asistencia jurídica al Estado, Gestión T18) añadida
   (BOE-A-1997-25338; preview del tema 18 pendiente). RD 1184/2006 (Estadística Judicial) no figura en el programa oficial: no se añade.
4. **Rellenar `simulacro_oficial`** de cada cuerpo (nº de preguntas, tiempo y penalización) con las bases de la convocatoria.
   Dato verificado de la prueba adicional de Auxilio 2025: 50 preguntas + 3 de reserva, 45 minutos, error resta 0,25.
5. **Temario**: revisar Justicia de Paz (fino), el texto del Reglamento 3/1995 (transcrito a mano de un escaneo: debe leerlo una
   persona) y los temas de Tramitación/Auxilio que dependen de los rangos recién ampliados.
6. **Blog y web**: más artículos verificados (cada cuerpo, cuando haya exámenes), páginas `temario-*` y PDF de Justicia,
   hub definitivo en `/oposiciones/` y comparativa. Sin cifras de plazas, sueldos ni tiempos sin verificar.
7. **Vigilancia del BOE** de las normas de Justicia y avisos.
8. **Lanzamiento** (solo con el visto bueno del dueño): quitar `oculta`, planes y precios en Stripe, quitar `noindex`,
   sitemap, enlaces desde el menú y el blog, y pedir indexación. Es reversible.
9. Mejora opcional: modo «caso práctico» para estudiar los casos con su enunciado (hoy guardados sin servir).

## Cómo se cargan los exámenes (resumen técnico)
`extraer_examenes_justicia.py` (PDF → JSON en `datos_examenes/justicia/`) → workflow «Cargar exámenes oficiales de Justicia»
(`etiquetar` con IA para los que no citan artículo, `vigencia`, `preview`, `subir`, `volcar`) → workflow «Regenerar explicaciones…»
(`aplicar`, `verificar_aplicar`, `verificar_conservadora`, con `oposiciones=<ID>`). Detalles en cada fichero.
