# Auditoría del temario (20-12-2026) — todas las oposiciones salvo Metro

Herramientas (todas de solo lectura salvo las que se indican, y todas con vista previa y copia de seguridad):
- `auditar_cobertura_temario.py` / workflow **Auditar el temario guardado contra el BOE**: compara cada norma guardada con el texto consolidado
  VIGENTE del BOE, precepto a precepto, y revisa la higiene de cada ficha. Informe en el registro del workflow.
- `refrescar_articulos_temario.py` / workflow **Refrescar artículos desactualizados**: sustituye un artículo por el vigente del BOE
  (copia en `backup_refresco_articulos_temario`).
- `limpiar_cabeceras_pdf_temario.py` / workflow **Limpiar cabeceras y pies de página del PDF de origen**
  (copia en `backup_limpieza_cabeceras_temario`).
- `limpiar_notas_temario.py`: notas de historia legislativa del BOE (ya aplicado el 20-12).

## Qué se verificó (de forma exhaustiva y automática)
- 287 temas y 9.214 fichas (AGE, GACE, Auxiliar, Auxilio Judicial, Tramitación, Gestión y Las Rozas).
- 121 normas del BOE descargadas y comparadas con su texto vigente: unos 26.000 preceptos guardados coinciden exactamente con el BOE.
- Cada ficha: vacías, muy cortas, caracteres rotos, restos de formato manual, notas del BOE, texto repetido.
- Las Rozas (25 temas) se construyó directamente del BOE: sin diferencias.

Límite honesto: son unos 45 millones de caracteres; ningún revisor los lee todos «línea a línea». Lo que sí se ha hecho es comprobar
automáticamente cada artículo de cada norma del BOE y leer lo que las comprobaciones marcan. El contenido propio (ofimática, Agenda 2030,
atención al público, documentos de Justicia) se revisa aparte (ver «Pendiente»).

## Hallazgos
1. **Notas de historia legislativa del BOE** dentro del texto (≈4.000 fichas): ya limpiadas (20-12), con copia de seguridad.
2. **Cabeceras y números de página del PDF de origen** colados en mitad de las frases: 1.797 fichas de GACE (8.249 cabeceras), 19 de AGE y 2 de
   Auxiliar. Pendiente de aplicar (vista previa hecha).
3. **Artículos desactualizados** (la ley se reformó después de cargarla): 185 artículos (110 distintos) se pueden corregir solos
   (AGE 4, Auxiliar 2, Auxilio 31, Tramitación 33, Gestión 32, GACE ≈83). Ejemplos: LEC art. 781 y 439, LO 5/1995 (≈20 artículos),
   LOPJ art. 567, Ley 7/1985 art. 69. Pendiente de aplicar (vista previa hecha).
4. **64 casos que hay que mirar a mano** (no se tocan solos): preceptos de reforma de otras leyes (LO 1/2025…), normas de «inclusión
   parcial» en GACE, artículos partidos entre dos fichas, o textos muy distintos del vigente.
5. 20 fichas muy cortas y 417 textos repetidos entre temas (normal: la misma ley sirve a varios temas).
6. Versiones antiguas duplicadas dentro de una ficha (p. ej. Ley 50/1997 arts. 20-25): detectadas por la auditoría («EXTRA»), a depurar.

## Lo que no se puede comprobar contra el BOE y conviene que alguien confirme que es la versión vigente
- Tratado de la Unión Europea y Tratado de Funcionamiento (EUR-Lex), Reglamento (UE) 2016/679, Reglamentos (CE) 1896/2006 y 805/2004,
  Reglamento (UE) 1215/2012.
- Documentos del CGPJ: Carta de Derechos de los Ciudadanos ante la Justicia, Instrucciones 2/2003 y 1/2018, Reglamento 3/1995 de Jueces de Paz.
- Orden DSA/819/2020 y órdenes sin artículos numerados (el BOE las publica por apartados).
- Ver también `docs/documentos-que-faltan-justicia.md` y `docs/cobertura-temario-justicia.md`.

## Aplicado el 20-12-2026 (con OK del dueño, con copia de seguridad)
- Cabeceras de PDF: 1.797 fichas de GACE, 19 de AGE y 2 de Auxiliar limpiadas (`backup_limpieza_cabeceras_temario`). 14 fichas de GACE con
  muchas cabeceras no se tocaron solas (habrían perdido >20 % del texto): revisar a mano.
- Artículos desactualizados: 185 artículos refrescados con el texto vigente del BOE, 0 omitidos (`backup_refresco_articulos_temario`).
- Nueva auditoría posterior: 0 cabeceras de PDF; quedan 76 preceptos «alterados» (los 64 casos a mano más algunos de inclusión parcial).
  Los avisos «podría estar truncada» (≈250 fichas) son el corte por tamaño de las fichas (una frase puede seguir en la ficha siguiente) y los
  «formato manual» son viñetas legítimas del contenido propio (Carta de Derechos, Registro Civil): no son fallos.

## Pendiente (lo que sigue sin revisar)
1. Revisar a mano los 64 casos y las 14 fichas de GACE con muchas cabeceras (Claude lo hace cuando haya documentos de referencia).
2. Depurar versiones antiguas duplicadas dentro de una ficha (p. ej. Ley 50/1997 arts. 20-25).
3. Leer el contenido propio (ofimática, Agenda 2030, atención al público, Registro Civil, documentos de Justicia) y contrastar datos.
4. Cotejar cada tema con el programa oficial (enunciado) para asegurar que no falta ninguna norma o epígrafe.
5. Las Rozas: 2.º ejercicio (Word/Excel) lo investiga el dueño.

## Documentos que necesito (solo fuentes oficiales: BOE, EUR-Lex, CGPJ, ministerios, INAP; nunca academias)
Ver el listado enviado al dueño en el chat: tratados y reglamentos UE consolidados, documentos del CGPJ, Orden DSA/819/2020, IV Convenio Único,
Reglamentos del Congreso y del Senado, programas oficiales de cada oposición y fuentes oficiales para el contenido propio.
