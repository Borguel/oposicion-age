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

## Segunda ronda (con los documentos oficiales aportados el 20-12-2026)
**Programas oficiales (BOE-A-2026-24839 y BOE-A-2025-27053).** Comparados tema a tema: los 262 temas coinciden con los programas en número y orden
(AGE 45, GACE 58, Auxiliar 28, Auxilio 26, Tramitación 37, Gestión 68). 37 enunciados tenían una redacción distinta de la oficial (8 de
ofimática en AGE y 8 en Auxiliar, abreviados, y 21 de GACE): corregidos con el literal oficial (`backup_titulos_temas`).
Los epígrafes oficiales de ofimática (incluidos Teams, OneDrive y reglas de Outlook) están cubiertos por el contenido.

**Normas del BOE aportadas (D).** Sin texto sobrante ni antiguo en ninguna. Corregido: el artículo 23 del Reglamento del Congreso (grupos
parlamentarios) estaba con los requisitos anteriores a la reforma de julio de 2026 (ahora: 15 diputados; o 5 escaños y 15 % de los votos de las circunscripciones
en que presentaron candidatura o 5 % de los emitidos en la Nación). RD 598/1985, RD 725/1989, RD 640/1987, Órdenes HFP/688/2017, HAP/1724/2015 y
HFP/147/2022 y IV Convenio, al día. Solo faltan preámbulos y alguna disposición final (no se estudian).

**CGPJ (C).** Instrucción 2/2003: 98 % idéntica al BOE; Instrucción 1/2018: completa (lo que falta es ruido de la página del BOE); Reglamento 3/1995: los
32 artículos completos (falta solo la exposición de motivos); Plan de Transparencia Judicial: 99 % idéntico a BOE-A-2005-17951.

**Contenido propio actualizado (E).** Gobierno Abierto: la ficha daba como vigente el IV Plan (2020-2024) y decía que el Foro de Gobierno Abierto
lo regulaba la Orden DSA/819/2020 (que en realidad regula el Consejo de Desarrollo Sostenible). Reescrita con el V Plan 2025-2029 (vigente del 6-10-2025 al
31-12-2029; 10 compromisos y 218 iniciativas) y el Real Decreto 371/2026 (que crea y regula el Foro y dejó sin efectos la Orden HFP/134/2018), que se añade
como norma oficial. Agenda 2030: añadida la Estrategia de Desarrollo Sostenible 2030 (Revisada, febrero 2026; cuatro Retos País en lugar de ocho).
GACE (temas 24 y 27) no tenía contenido propio sobre planes de acción de Gobierno Abierto ni Agenda 2030: añadido (`backup_actualizacion_fichas_propias`).

**Refresco de artículos (2.ª pasada).** Además de los 185 anteriores, 36 artículos más puestos al día, incluidos 8 del RDLeg 1/2013 (discapacidad) reescritos por
una reforma y el art. 23 del Reglamento del Congreso. Quedan unos 50 casos a mano (leyes que solo reforman otras, inclusión parcial, artículos partidos).

## Tercera ronda: textos de la UE y Carta de Derechos (PDF oficiales aportados)
- **TUE y TFUE.** Las fichas heredadas venían de un PDF con palabras partidas («pod rán», «Comisió n», «qu e», «may oría») y cabeceras del DOUE colgadas
  en mitad de las frases (35 de 47 fichas del TUE y las 67 del TFUE). Reconstruidas con el texto consolidado oficial de EUR-Lex (TUE 15-03-2025, TFUE
  01-09-2024), conservando exactamente los artículos que tenía cada tema: 129 operaciones en AGE, GACE, Auxiliar, Auxilio, Tramitación y Gestión
  (`backup_reconstruccion_tratados_ue`). Texto de los artículos en `especificaciones_temario/tratados_ue_consolidados_articulos.json`.
- **RGPD y Reglamentos (CE) 1896/2006, 805/2004 y (UE) 1215/2012:** coinciden con la versión consolidada (97-99 %). GACE guarda además los considerandos del RGPD
  (texto oficial del DOUE que el PDF consolidado no incluye).
- **Carta de Derechos de los Ciudadanos ante la Justicia:** sustituida por el texto íntegro oficial del CGPJ en las 3 oposiciones de Justicia (las fichas
  anteriores tenían frases distintas y una errata, «reresentado»): 18 fichas (`backup_actualizacion_fichas_propias`).
- **Reglamento del Registro Civil (1958):** 380 de los 395 preceptos vigentes están y ninguno difiere del consolidado.

## Cuarta ronda: segunda tanda de documentos (20-12-2026)
- **Modificaciones de los programas:** el BOE no recoge ninguna corrección ni modificación posterior de los programas de la convocatoria AGE (BOE-A-2026-24839) ni de la de
  Justicia (BOE-A-2025-27053; las órdenes de 2026 son de listas, tribunales y sedes). Los enunciados guardados (ya alineados) siguen siendo los vigentes.
- **7 Instrucciones de la DGSJFP (Registro Civil):** las 24 fichas por oposición se cotejaron con el texto consolidado vigente del BOE: el BOE está contenido al 99-100 % en lo guardado
  (incluidas las modificaciones: apartado 3 y apartado 11 del anexo de la de 16-09-2021, art. 4 de la de 3-06-2021 y directriz 7.IV de la de 25-10-2022). Ninguna está derogada.
  Nota para el estudio: el derecho de opción de la Instrucción de 25-10-2022 tenía un plazo que venció en octubre de 2025 (queda la salvedad de las citas telemáticas).
- **Atención al público:** los datos del contenido propio (RD 208/1996 arts. 1-9, funciones de atención, información general/particular, canales, 060, PAGe, sede/portal) coinciden con
  el RD 208/1996 consolidado, la Carta de Servicios 2026-2029 y la Guía de acceso a la información pública (plazos de 1 mes ampliable a 2, 10 días de subsanación, 15 días a terceros,
  reclamación ante el Consejo de Transparencia). Añadida la ficha propia «Carta de Servicios de Atención a la Ciudadanía (SGTAC) 2026-2029» en AGE y Auxiliar (tema 1 del bloque II).
  La nota (*) del art. 6 (Comisión Interministerial suprimida por el RD 776/2011) se conserva a propósito.
- **Ofimática (contraste con las páginas de Microsoft aportadas):** corregidos fallos en Explorador (Seleccionar todo es Ctrl+A, no Ctrl+E; la vista «Mosaicos» sí existe en Windows 11;
  «Inicio» muestra Acceso rápido/Favoritos/Reciente y «Anclar a Inicio» no es la opción del Explorador; barra de comandos incompleta; erratas «archzip» y «seborra»), Word (atajo de
  hipervínculo contradictorio; atajo duplicado de salto de sección), Excel (atajos en español: Ctrl+N negrita, Ctrl+K cursiva, Ctrl+G guardar; nombres de error en español #¡DIV/0!, #¿NOMBRE?…) y
  Access (tipos «Autonumeración» y «Fecha y hora»; atajos en español; atajo del Generador). Aplicable en AGE, Auxiliar y Tramitación (`especificaciones_temario/correccion_ofimatica_2026.py`).
  Límite: las páginas de Microsoft no recogen todos los atajos del Office en español, así que quedan sin contrastar los más raros (p. ej. sangría francesa en Word, Ctrl+Mayús+W).

## Quinta ronda: los 50 artículos «a mano» (21-12-2026)
Revisados uno a uno. No eran 50 fallos iguales, y el análisis destapó dos defectos mayores:
- **Regla de versión del BOE.** El BOE da varias versiones de cada artículo y no las ordena. Elegía la de mayor fecha de vigencia; eso falla cuando una norma posterior deja sin efecto
  una versión ya programada (p. ej. RDLeg 8/2015 art. 279). Contrastado con el texto consolidado de la web del BOE en 121 bloques en que las reglas discrepaban: «la última
  publicada que ya rige» acierta en 120 (la anterior fallaba en 50). Una versión sin fecha de vigencia cuya nota dice «entra en vigor en…» (reforma del Reglamento del Congreso de
  julio de 2026, «en la XVI legislatura») no es aún el texto aplicable: el art. 23 guardado (15 diputados / 5 escaños y 15 %-5 %) sigue siendo el vigente.
- **Refresco corregido (97 artículos).** Con la regla buena se pusieron al día artículos que seguían con redacción antigua («Secretario judicial», «los padres», «menor»): Ley
  Orgánica del Tribunal del Jurado (≈20 arts.), LEC 781 y 688, LOPJ 567, LECrim 784, Ley 15/2015 art. 18, Ley 20/2011 arts. 59, 60 y 74, RDLeg 8/2015 arts. 248, 274, 275, 280 y 282,
  Ley 38/2003 art. 62, etc. (`backup_refresco_articulos_temario`). RD 208/1996 art. 6 se deja como está para conservar su nota «(*)».
- **Artículos cortados (60 completados).** En GACE (sobre todo) y en 2 de AGE había artículos y disposiciones cortados al final de una ficha cuya continuación no estaba en la ficha
  siguiente (el texto cargado del PDF había quedado desplazado). `completar_articulos_truncados.py` los completa con el texto vigente del BOE y retira el trozo suelto de la
  ficha donde estaba (50 casos localizados exactamente; 110 ediciones; `backup_completar_articulos_truncados`).
  Las tablas de pensiones del RDLeg 8/2015 se revisaron después (sexta ronda).
- **Falsos positivos (texto correcto).** LO 1/2025 (arts. 1 y 20-24: son reformas y lo guardado incluye el texto citado entre comillas; el art. 4 guardado es de otra ley),
  RD 887/2006 (disposiciones citadas en una lista), Ley 11/2022 DF 1.ª, expropiación arts. 40/89 (palabra partida en el borde de ficha) y las notas «(*)» del propio BOE.
  El detector se afinó (notas y textos citados ya no cuentan como cambio; una cabecera sin cuerpo no es un precepto guardado). Alterados en la auditoría en vivo: de 76 a 6, todos falsos positivos conocidos
  (LO 1/2025 art. 4 ×3, Ley 11/2022 DF 1.ª, expropiación arts. 40/89).
- **Los dos últimos casos a mano (cerrados).** RDLeg 8/2015 art. 144 (duración de la obligación de cotizar): estaba con la redacción de 2025 y el BOE tiene desde el 1-12-2026 la
  del Real Decreto-ley 31/2026 (BOE-A-2026-21872, apartado 4 sin el texto sobre menstruación incapacitante e interrupción del embarazo): sustituido. RDLeg 2/2015 art. 11 (contrato
  formativo): estaba cortado a la mitad («…quienes posean un») y con una cabecera del PDF partida en dos líneas que la limpieza no reconocía (ahora sí; 58 fichas de GACE más
  limpias); completado con el texto vigente. Nota: la continuación original de ese artículo no estaba en ninguna ficha, y el principio de la ficha siguiente es un trozo ajeno de otro
  artículo (RDLeg 2/2015 art. 12) que se deja donde está.
- **Guiones blandos invisibles** (U+00AD): 76 en 76 fichas, quitados con `limpiar_guiones_blandos_temario.py` (`backup_limpieza_guiones_blandos_temario`).

## Sexta ronda: tablas de pensiones y errores de CI (21-12-2026)
- **Tablas del RDLeg 8/2015.** El texto consolidado en XML de la API del BOE aplana las tablas y pierde las cifras (en el art. 207 solo salen los encabezados), así que no sirve para
  comprobarlas. Se usó la página consolidada de la web del BOE (`boe_web.py`), que trae las filas con sus valores. Resultado: art. 207 (coeficientes de jubilación anticipada)
  correcto al 100 % (la tabla está en la ficha siguiente); art. 210: tenía pegada una nota obsoleta con la redacción antigua de los apartados 2 y 3 (la reforma en vigor desde
  el 1-4-2025) y ahora coincide al 100 %; DT 7.ª (edades de jubilación 2013-2027): la tabla estaba cortada en 2016 y con el año pegado al dato («201335 años»), restaurada entera;
  DT 16.ª (empleados de hogar): su tabla de 2023 estaba desplazada a la ficha de otra disposición, devuelta a su sitio; DT 18.ª: coincide al 100 %. Copias en
  `backup_completar_articulos_truncados` y `backup_actualizacion_fichas_propias`. Las fórmulas de la DT 18.ª son imágenes en el BOE y no se pueden guardar como texto.
- **CI.** Hubo 7 ejecuciones fallidas del CI de GitHub el 20-12 (12:02-12:25 UTC) por UN test intermitente de `/resumir-pdf`: la respuesta SSE arranca un hilo de fondo y el test
  paraba su parche antes de leerla; en un runner lento el hilo llamaba a la función real. Reproducido retrasando el hilo y arreglado de raíz (el cliente de pruebas de
  `conftest.py` lee ahora la respuesta entera dentro de la llamada); la suite pasa también con el retraso artificial. Producción: sin errores en Render en 36 h; Sentry solo
  tiene una incidencia de Stripe (webhook, «No such subscription», 1 evento, 19-12) que no se ha tocado.

## Séptima ronda: notas vencidas y fragmentos sueltos (21-12-2026)
- **Notas del BOE ya vencidas.** El limpiador conservaba las notas «Téngase en cuenta…» que contenían «hasta que», «entrará en vigor»… aunque esa expresión estuviera solo dentro del
  texto citado de la «Redacción anterior» y aunque la fecha ya hubiera pasado (caso del art. 210 LGSS). Ahora el aviso se juzga por la cabecera de la nota y, si lleva fecha de entrada
  en vigor, solo es pendiente mientras esa fecha no haya llegado (`boe_texto.efecto_pendiente`; siguen conservándose las futuras como el RD 707/2026 → 2-1-2027 y las sin fecha como la
  reforma del Reglamento del Congreso «en la XVI legislatura»). En vivo había solo 36 líneas en 36 fichas (el resto ya se limpió el 19-12): quitadas con `backup_limpieza_notas_temario`.
- **Fragmentos sueltos.** Nuevo barrido de solo lectura (`auditar_fragmentos_sueltos.py`): texto al principio de una ficha que no continúa el precepto anterior. Resultado inicial: 64
  casos (18 «incompleto», 17 «huérfano», 5 «duplicado», 24 «desconocido»). Corregidos 57 (completar el precepto con el BOE y retirar el fragmento, o retirar el duplicado/huérfano; 57
  ediciones, `backup_completar_articulos_truncados`). Tras corregir: quedan 24 «desconocido» (preámbulos, exposiciones de motivos y cabeceras de norma, que son texto legítimo) y 1
  «huérfano» que en realidad es una disposición con numeración de dos palabras («trigésima novena») cuyo título el detector no reconoce. Alterados en la auditoría: 6 (los falsos
  positivos conocidos).

## Octava ronda: fichas «solo notas» (22-12-2026)
- **Qué eran.** 218 fichas que el limpiador de notas se saltaba por su guarda del 50 %: (A) 95 fichas formadas SOLO por notas de historia legislativa (restos de las notas del último
  artículo de la ficha anterior, sin articulado), (B) fichas de artículos suprimidos («Artículo 98. (Suprimido)») con muchas notas y (C) artículos con tantas reformas que las notas
  superaban la mitad de la ficha (LEC, LGSS, LJCA…). El articulado de B y C estaba intacto.
- **Qué se hizo.** `limpiar_notas_temario.py` ahora admite `--max-reduccion` (umbral, 0,995 en esta pasada, exigiendo ≥ 3 palabras de texto restante) y `--retirar-vacias` (borra la ficha
  que solo tiene notas si no es la única de su tema y ninguna pregunta del banco la tiene en `fichas_origen`; copia íntegra previa en `backup_fichas_solo_notas`). Aplicado a las seis
  oposiciones (sin Metro): **93 fichas retiradas** (AGE 11, GACE 2, Auxiliar 8, Auxilio 21, Tramitación 23, Gestión 28) y unas 120 fichas con notas pesadas limpiadas (`backup_limpieza_notas_temario`).
  Dos fichas de solo notas de Gestión (`bloque_03/tema_02/sub_div_003` y `bloque_03/tema_03/sub_div_003`) se dejan porque alguna pregunta del banco las usa como origen: hay que revisar
  esas preguntas (nacidas del texto de una nota, no del articulado) antes de retirarlas.
- **Las 2 fichas con preguntas.** `bloque_03/tema_02/sub_div_003` y `bloque_03/tema_03/sub_div_003` eran la misma ficha de notas de la LEC repetida en dos temas. Cada una tenía 1 pregunta del banco
  como origen (art. 413 LEC y plazo de impugnaciones del art. 438.9 LEC): se comprobaron contra el texto consolidado del BOE y son correctas, así que se conservan; las fichas se retiraron
  (`--permitir-con-preguntas`, copia en `backup_fichas_solo_notas`). Esas dos preguntas ya no se marcarán automáticamente si cambia el art. 413 o el 438.
- **Comprobación posterior en vivo.** Limpiador: 0 notas pendientes en las seis oposiciones; cobertura: alterados = 6 (los falsos positivos conocidos), 9.131 fichas; fragmentos sueltos: sin cambios (24 «desconocido» legítimos + 1 «huérfano» válido).

## Novedad: Real Decreto-ley 42/2026 (25-12-2026)
- El RDL 42/2026, de 24-11 (publicado el 25-11, en vigor el 26-11; convalidado por el Congreso el 22-12, BOE 24-12) reforma el Estatuto de los Trabajadores (arts. 34.8, 37.3 y 6, 48.4 y 5), el EBEP
  (arts. 48 y 49) y la LGSS (art. 177). El BOE incorporó los cambios del ET y el EBEP al texto consolidado después de nuestro refresco del 20-12, y el refresco automático no los tocó
  (reforma grande: el texto guardado se parecía poco). Se sustituyeron por el texto vigente (web del BOE, `completar_articulos_truncados` con `forzar` y ancla): ET art. 48 en GACE bloque_05/tema_07
  (nacimiento: 20 semanas, 34 en monoparentalidad; reparto 6+11/22+3/6) y EBEP art. 49 en Auxiliar bloque_01/tema_14 y en los temarios de Justicia (Tramitación, Auxilio, Gestión). 5 ediciones con backup;
  una segunda vista previa no deja diferencias. Sin cambios necesarios: EBEP art. 48 y LGSS art. 177 (ya al día) ni ET arts. 34 y 37 (no están en el temario). Ninguna pregunta del banco de IA usaba esas fichas.
- El aviso de la vigilancia (resolución de convalidación) es solo formal: se descarta como aviso (no es convocatoria, lista ni fecha), pero el contenido del RDL sí se reflejó en el temario.

## Pendiente (lo que sigue sin revisar)
1. (Cerrado el 20-12) Textos de la UE y Carta de Derechos: cotejados y corregidos.
2. (Cerrado el 21-12) Los 50 casos a mano: corregidos o explicados (ver «Quinta ronda»). (Cerrado el 22-12) Las ~200 fichas de solo notas: limpiadas o retiradas (ver «Octava ronda»); las 2 de Gestión con preguntas ligadas también se retiraron el 22-12 tras revisar esas preguntas contra el BOE.
3. (Cerrado el 21-12) Notas vencidas y fragmentos sueltos. Queda depurar versiones antiguas duplicadas dentro de una ficha (p. ej. Ley 50/1997 arts. 20-25).
4. Lectura completa del contenido propio restante (ofimática ≈330.000 caracteres, atención al público, Registro Civil, documentos de Justicia): hasta ahora solo se
   comprobó la cobertura de epígrafes y las versiones (Windows 11/Microsoft 365).
5. (Cerrado el 20-12) Atención al público contrastada con la Carta de Servicios 2026-2029, el RD 208/1996 y la Guía de acceso.
6. Las Rozas: 2.º ejercicio (Word/Excel) lo investiga el dueño.
