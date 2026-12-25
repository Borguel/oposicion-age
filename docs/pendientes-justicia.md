# Justicia (Auxilio, Tramitación, Gestión): qué está hecho y qué queda pendiente

> **LIBERADA AL PÚBLICO el 14-12-2026** (con el visto bueno del dueño). Qué cambió: `oposiciones.py` sin `oculta`; `frontend/assets/oposicion.js` con las tres en `OPOSICIONES`; guías en `/oposicion-<cuerpo>/`, artículos en `/blog/<slug>/`, selector en `/blog/` (Estado en `/blog/administracion-del-estado/`, Justicia en `/blog/justicia/`), hub `/oposiciones/`, temarios en PDF `/temario-<cuerpo>/`; sitemap y robots actualizados; «Avísame» y listas de Brevo con las tres; vigilancia del BOE de las normas del temario y avisos de convocatorias/listas (`vigilancia_boe.py`).
> **Para volver a ocultarla** (reversible): añadir `"oculta": True` a las tres en `oposiciones.py`, devolverlas de `OPOSICIONES` a `OPOSICIONES_OCULTAS` en `oposicion.js` y quitar las páginas del sitemap/menú (o `git revert` del commit de liberación).
> **Pendiente tras la liberación:** probar con una cuenta real el flujo completo (alta → prueba gratuita → Test Oficial/Personalizado → pago) en cada cuerpo; pedir la indexación del nuevo sitemap en Search Console; revisar en el panel admin los avisos y propuestas de la vigilancia del BOE que vayan llegando.

Última actualización: 14-12-2026. Las tres oposiciones siguen **ocultas**: solo las ve quien tenga un plan concedido desde
el panel admin (Usuarios → «Planes del cliente»). Nada de esto es público hasta que el dueño dé el visto bueno.

## Incidente 15-12-2026: texto ajeno pegado a opciones de examen (corregido)
Un opositor vio la pregunta 181 LJS de Gestión JUS/1254/2022 (incidencias) con las 4 preguntas de reserva pegadas a la opción D. Causa: el extractor no reconocía «RESERVA N.» en línea. Revisado todo el banco: además había cabeceras/pies de página pegados a 39 opciones (Auxilio JUS/1327/2022 estabilización, Tramitación PJC/1549/2025 incidencias) y ruido de OCR en 2 reservas escaneadas. Corregido en `extraer_examenes_justicia.py` (reservas en línea, cabecera del Ministerio partida, pie «Ejercicio N examen…», cierre `validar_limpieza`), regenerados los 6 JSON afectados (Gestión 1254 incidencias ej1/ej2 recuperan sus reservas 101-104 y 115-116) y limpiadas a mano 2 opciones. `tests/test_examenes_justicia_limpios.py` falla si vuelve a pasar. Opciones B/D idénticas en 3 preguntas oficiales (no ambiguas: la correcta es otra).
Pendiente conocido del extractor: Tramitación JUS/1166/2017 ordinario ej1 (#104 D) y JUS/1327/2022 ordinario ej3 (ofimática) siguen sin poder cargarse limpios (el validador los rechaza); hay que mirarlos al adaptar los exámenes antiguos de Tramitación.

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
- Borrador web (noindex, sin enlazar): guías de los tres cuerpos y siete artículos de blog (estructura real del examen según las bases, «qué temas caen» de Gestión, Auxilio y Tramitación con datos de los exámenes cargados, cómo se puntúa y cuántos aciertos hacen falta, LO 1/2025, diferencias entre cuerpos, temario de Gestión).
- **Bases oficiales** leídas del BOE (Orden PJC/1549/2025): `docs/bases-oposiciones-justicia.md`. **Simulacro oficial** activo en los tres cuerpos: 100 preguntas en 100 minutos (1.er ejercicio).
- Zona **«A revisar»** en el panel admin (Preguntas → desplegable de estado): preguntas sin publicar que necesitan decisión.

## Pendiente (en orden aproximado)
0. **(Resuelto 14-12-2026, tras recargar)** DeepSeek sin saldo: la API devuelve «402 Insufficient Balance» desde la revisión de vigencia de Auxilio 2022. Hay que
   recargar. Bloqueado hasta entonces: revisión de vigencia de **Auxilio JUS/1327/2022** (208 preguntas, aún sin cargar en Firestore; el
   `subir` + `vigencia_general` cuerpo=auxilio + explicaciones se lanzan al recargar) y repetir la vigencia de las ~55 preguntas de Gestión
   2017/2022 que quedaron «no interpretable» (probablemente por falta de saldo). Comprobar también que la web (tests con IA, Tu Tutor)
   no esté usando la misma clave sin saldo.
1. **Auxilio parte 1 (recibido 14-12-2026)**: cargado JUS/1327/2022 (estabilización) y, **transcritos de PDF escaneados el 14-12-2026**, JUS/1164/2017 ordinario
   (1.º test + 2.º casos) y JUS/60/2020 incidencias (1.º test + 2.º casos). Sin cuadernillo publicado (no cargables): JUS/2681/2015, JUS/1254/2022 y JUS/60/2020 ordinario.
1b. **Gestión 2017 y 2022 y Auxilio JUS/1327/2022, JUS/1164/2017 y JUS/60/2020 (cargados el 14-12-2026)**: solo se publican las preguntas que se dieron por vigentes (revisión
   asistida o revisión manual mía con la normativa de dic. 2026); el resto está en «A revisar». Gestión JUS/1254/2022 ordinario (1.º test y 2.º caso práctico) también
   se transcribió de un escaneado. Método de los escaneados: lectura OCR de los modelos A y B, contraste con la plantilla definitiva (leída a ojo cuando era imagen) y revisión visual de los puntos dudosos;
   **JUS/60/2020 tiene un solo modelo, así que su transcripción solo tiene una lectura (más riesgo de errores sueltos)**. Las preguntas de los casos prácticos no se sirven en Test Oficial.
   **No cargados**: JUS/1327/2022 ordinario de Gestión (la carpeta trae el cuadernillo de PJC/64/2024, no corresponde a su plantilla), JUS/764/2019 y JUS/2293/2015 (sin cuadernillos publicados).
   **Vigencia dudosa revisada a mano (14-12-2026, 157 preguntas contra el texto vigente de las fichas)**: 87 pasaron a publicadas, 11 se descartaron como obsoletas
   (p. ej. LEC 671, TRLC 21, LECrim 324, LOPJ 601/462, edicto en el Tablón Edictal Judicial Único) y **66 siguen en «A revisar»** (Gestión 27, Auxilio 38, Tramitación 1) por dos motivos:
   (1) el enunciado nombra órganos que la LO 1/2025 suprimió (juzgados → secciones de Tribunales de Instancia; hay que reformularlos), y (2) el temario no tiene el artículo
   (Ley 23/2014 de reconocimiento mutuo penal, Ley del Jurado completa, LO 3/2013 salud del deportista, art. 815.4 y 183 LEC, art. 232 LOPJ, RD 1451/2005…). Cada una lleva en el admin el motivo exacto.
2. **Convocatorias anteriores** (JUS/1166/2017, JUS/903/2019, JUS/1254/2022, estabilización JUS/1327/2022) de los tres cuerpos:
   formatos distintos (varias «pruebas» por ejercicio, algunas sin cuadernillo). Hay que adaptar el extractor. Tampoco se pudo
   cargar la prueba adicional de Tramitación 2024 (solo hay plantilla, no el cuadernillo con las preguntas).
   Cada lote: extraer → etiquetar → vigencia → cargar → explicaciones.
3. **Explicaciones «por revisar»**: HECHO en su mayor parte (14-12-2026). 205 explicaciones se redactaron a mano (A/B/C/D, sin IA;
   `datos_examenes/justicia/explicaciones_manuales_<cuerpo>.json`, se aplican con el workflow «Aplicar explicaciones redactadas a mano»).
   Quedan **20 sin redactar** porque no pude respaldarlas con seguridad (admin → filtro «explicación por revisar»; `volcar_pendientes` las lista)
   y **2 enviadas a «A revisar»**: Tramitación PJC/1437/2024 incid. nº 7 (posible doble respuesta correcta; RD 1044/2018) y Gestión PJC/64/2024 ord. nº 19
   (la LO 2/2024 de paridad puede haber cambiado la respuesta).
4. **Revisión de las preguntas de «A revisar» (HECHA el 19-12-2026)**: se revisaron 68 (Gestión 27, Auxilio 38, Tramitación 3) contra el texto consolidado
   del BOE (herramienta de solo lectura `volcar_articulos_boe.py` + workflow «Texto vigente de artículos del BOE»; decisiones en
   `datos_examenes/justicia/revision_a_revisar_<cuerpo>.json`; se aplican con el workflow «Aplicar la revisión de preguntas de A revisar», preview y subir).
   **Resultado verificado en Firestore: 24 publicadas** (con explicación A/B/C/D que cita el artículo), **3 descartadas** (citan artículos suprimidos: LOPJ 87 ter y 87 quater, y el régimen
   del monitorio con cláusulas abusivas, art. 815.3 LEC) y **41 siguen en «A revisar»** con el motivo detallado (falta la norma o el artículo, órganos que la LO 1/2025 sustituye, o pregunta ambigua).
   Dos publicadas cambian algo del examen oficial y guardan el original: Gestión «Plan Nacional» → «Plan Estatal» (LO 1/2004, art. 3.1) y Gestión, recurso contra el decreto que resuelve la
   reposición (art. 454 bis.1 LEC, RDL 6/2023): la respuesta pasa de C a A (`respuesta_original`). **Pendiente (corregido el 19-12-2026)**: 219 preguntas siguen en «A revisar» por plantilla PROVISIONAL: **128 de Tramitación PJC/1549/2025 (incidencias, ejercicios 1-3)**,
   cuya plantilla DEFINITIVA de incidencias **aún no está publicada** (a 19-12-2026 solo existe la provisional y su acuerdo del 24-11-2026; la web del Ministerio se vigila a diario; la definitiva
   del 03-12-2026 que consta en el calendario es la del examen ordinario, ya cargada), y **91 de Gestión JUS/1165/2017 (incidencias, examen del 05-05-2018)**, para las que el Tribunal **nunca publicó plantilla definitiva**
   (solo la provisional del 08-05-2018; comprobado en el seguimiento oficial del proceso): se quedan en «A revisar» con la provisional, salvo decisión expresa del dueño de publicarlas tras revisión de vigencia.
   Cuando salga la definitiva de Tramitación hace falta el PDF de la plantilla y el acuerdo del Tribunal (puede anular preguntas); ver «Cómo se cargan los exámenes».
   Texto histórico de este punto:
   **Revisar las preguntas de «A revisar»** (panel admin → Preguntas): obsoletas por la Ley Orgánica 1/2025 dudosas, preguntas
   sobre normas que el temario aún no incluye (p. ej. Plan de Transparencia Judicial, Instrucción 2/2003 del CGPJ) y
   preguntas con explicación mínima («explicación por revisar»).
5. **Lote 2 de documentos: HECHO (13-12-2026)**: Plan de Transparencia Judicial (cargado como texto propio, no tiene artículos), jornada y horarios, RDL 17/1977, Reglamento del
   Registro Civil 1958, 7 instrucciones de la DGSJFP, Instrucciones 2/2003 y 1/2018 del CGPJ y los reglamentos UE 1896/2006,
   805/2004 y 1215/2012 ya están cargados en los tres temarios y las explicaciones se han regenerado y verificado.
   Ley 52/1997 (asistencia jurídica al Estado, Gestión T18) añadida (BOE-A-1997-25338). RD 1184/2006 (Estadística Judicial) no figura en el programa oficial: no se añade.
6. **`simulacro_oficial`: HECHO (14-12-2026)** con las bases (100 preguntas, 100 min). Pendiente opcional: puntuación por oposición
   (el examen de Justicia resta 0,15 sobre 0,60 = un cuarto del acierto; la web usa un tercio para todas) y modo caso práctico.
   Dato de la prueba adicional de Auxilio 2025: 50 preguntas + 3 de reserva, 45 minutos, error resta 0,25.
7. **Temario**: revisar Justicia de Paz (fino). **Reglamento 3/1995 (VERIFICADO el 19-12-2026)**: los 32 artículos cargados (Títulos I a IV) se han leído uno a uno contra el BOE núm. 166 de 13-07-1995 (Anexo III, BOE-A-1995-17001) y su corrección de errores del BOE núm. 44 de 20-02-1996 (BOE-A-1996-3685): coinciden palabra por palabra, incluida la corrección del art. 23 («Los Jueces de Paz no podrán pertenecer…»); el Reglamento no tiene más artículos ni disposiciones. Modificaciones posteriores comprobadas en la ficha ELI del BOE (pestaña «Análisis», 38 referencias posteriores): ninguna toca el Reglamento 3/1995 salvo la corrección de errores de 1996; el cuadro de reglamentos vigentes del CGPJ (BOE-A-2016-3410) lo da sin modificaciones. El texto es de 1995: anterior a la LO 1/2025, así que sus referencias a Juzgados/Secretarías se estudian junto con los artículos 99-103 y 434-439 de la LOPJ vigente. Queda por revisar a mano el resto de Justicia de Paz
   (antes: texto del Reglamento transcrito a mano de un escaneo) y los temas de Tramitación/Auxilio que dependen de los rangos recién ampliados.
8. **Blog por oposición (14-12-2026, borrador)**: selector Estado/Justicia, listado de Justicia con filtro por cuerpo y, por cada cuerpo, convocatoria, examen resuelto, qué cae, plan de estudio y temario; generales: inscripción, plazas, lenguas, tras aprobar, puntuación, LO 1/2025, diferencias. **Hecho (14-12-2026, con los documentos oficiales recibidos)**: sueldo ×3 y comparado, nota de corte ×3, calendario ×3, funciones ×3 (LOPJ 476-478), OEP 2026, promoción interna, concurso de traslados, bolsas de interinos y «tras aprobar» ampliado; datos en `datos_justicia.py` y `datos_justicia_blog/*.json` (fuente y fecha en cada bloque; tests de coherencia). **Pendiente**: relación BOE/nombramiento de PJC/1437/2024 y PJC/64/2024 y resultados de PJC/1549/2025 de Gestión y Tramitación cuando se publiquen (los de **Auxilio** se publicaron el 18-12-2026: ver más abajo); convocatoria 2026 (antes del 31-12-2026); Cataluña (PDF del DOGC no descargable); complemento específico estatal por puesto y complemento anexo XI del tipo I 2026 (no existen en fuente oficial localizada). Al liberar: sustituir `/blog/` por el selector y mover el listado actual a `/blog/administracion-del-estado/`.
   Resto de la antigua tarea 8: hecho el borrador de «qué cae» por cuerpo y de puntuación. Pendiente: páginas `temario-*` y PDF de Justicia,
   glosario y orden de estudio, hub definitivo en `/oposiciones/` y comparativa. Sin cifras de sueldos; plazas solo las de las bases.
9. **Vigilancia del BOE** de las normas de Justicia y avisos.
10. **Lanzamiento** (solo con el visto bueno del dueño): quitar `oculta`, planes y precios en Stripe, quitar `noindex`,
   sitemap, enlaces desde el menú y el blog, y pedir indexación. Es reversible.
11. Mejora opcional: modo «caso práctico» para estudiar los casos con su enunciado (hoy guardados sin servir).

## Cómo se cargan los exámenes (resumen técnico)
`extraer_examenes_justicia.py` (PDF → JSON en `datos_examenes/justicia/`) → workflow «Cargar exámenes oficiales de Justicia»
(`etiquetar` con IA para los que no citan artículo, `vigencia`, `preview`, `subir`, `volcar`) → workflow «Regenerar explicaciones…»
(`aplicar`, `verificar_aplicar`, `verificar_conservadora`, con `oposiciones=<ID>`). Detalles en cada fichero.

## Auxilio Judicial PJC/1549/2025: notas publicadas el 18-12-2026 (blog actualizado el 19-12-2026)
- El Tribunal publicó las relaciones de aptos por ámbito y los listados anonimizados de no aptos de los ejercicios 1 y 2 (acuerdo de 18-12-2026) en la
  [página oficial](https://www.mjusticia.gob.es/ciudadania/empleo-publico/acceso-libre/auxilio-judicial-pjc15492025). Las plantillas definitivas del examen de incidencias (11-12-2026)
  coinciden al 100 % con las respuestas ya cargadas de Auxilio y de Gestión PJC/1549/2025 (comprobado el 19-12-2026); Tramitación sigue sin definitiva de incidencias.
- **Qué se publica en la web**: solo recuentos y estadísticas agregadas (nada de nombres, DNI ni justificantes) más enlaces a los documentos oficiales. Datos en `datos_justicia_blog/notas_corte.json`
  (clave `resultados` del proceso PJC/1549/2025 de Auxilio); calendario en `calendario.json`. Artículo nuevo `blog/notas-auxilio-judicial-pjc-1549-2025-resultados-y-nota-de-corte/`
  y bloque en `nota-de-corte-auxilio-judicial`.
- **Cómo repetirlo** (p. ej. cuando salga la lista de aprobados con nota final): descargar los PDF de la página oficial a una carpeta local y ejecutar
  `python resumir_notas_justicia.py <carpeta> <plazas.json>` (imprime solo agregados; `tests/test_resumir_notas_justicia.py`), copiar el resultado a `resultados` y regenerar con
  `python -c "import blog_justicia as b; b.generar()"` + `python generar_sitemap.py`.

### Notas de Gestión Procesal (PJC/1549/2025), ejercicios 1 y 2 — publicadas el 22-12-2026
- El Tribunal acordó el 18-12-2026 y el Ministerio publicó el 21-12-2026 las relaciones de aptos (12 ámbitos × 2 ejercicios) y los listados anonimizados de no aptos
  ([página oficial](https://www.mjusticia.gob.es/ciudadania/empleo-publico/acceso-libre/gesti%C3%B3n-pa-pjc15492025)). Cifras agregadas del pack de la otra IA, recontadas por nosotros sobre los 27 PDF
  (2.223 aptos E1, 1.914 aptos E2 = 1.914 que superan ambos para 725 plazas; 30 aptos de reserva para 73 plazas).
- **Aún no hay nota de corte**: falta el tercer ejercicio (desarrollo, sobre 25, mínimo 12,5). La página solo da una referencia orientativa por ámbito (subtotal E1+E2 de la última plaza), marcada como estimación propia.
- Datos en `datos_justicia_blog/notas_corte.json` (clave `resultados` del proceso PJC/1549/2025 de Gestión) y `calendario.json`; generador `blog_justicia_extra.blog_notas_gestion`;
  artículo `blog/notas-gestion-procesal-pjc-1549-2025-resultados-y-nota-de-corte/`. Páginas actualizadas: `nota-de-corte-gestion-procesal` y `convocatoria-gestion-procesal-orden-pjc-1549-2025`.
- **Pendiente**: fecha y notas del tercer ejercicio, relación de aprobados (BOE, base 7.7) y nota de corte real; al salir, sustituir la referencia orientativa por los cortes oficiales.
- La **nota de corte orientativa** es una estimación propia (puesto N entre quienes superan ambos ejercicios en cada ámbito y cupo general); no incluye reserva de discapacidad,
  llamamientos ni puntuación de lenguas. Hay que sustituirla por la oficial cuando se publique la relación de aprobados.

## Vigilancia de la web del Ministerio de Justicia (19-12-2026)
Hasta hoy, `vigilar-boe` solo miraba el BOE y una búsqueda web por INAP: las notas, plantillas y listas de aptos de los procesos de Justicia (que solo salen en la
web del Ministerio) no generaban ningún aviso. Nuevo `vigilancia_justicia_web.py`, llamado desde `/tareas/vigilar-boe` (cron diario 10:30 UTC, sin IA ni coste):
lee las páginas de los procesos PJC/1549/2025 (Auxilio, Tramitación, Gestión) y de promoción interna PJC/1550/2025 y PJC/1572/2025, y los índices de acceso libre y
promoción interna (aparece una página nueva de Gestión/Tramitación/Auxilio = aviso de convocatoria). Cada publicación nueva crea un aviso **pendiente** (nunca se publica solo) y
llega el correo de «avisos pendientes» al dueño. Primera ejecución: avisa de lo publicado en los últimos 21 días y marca el resto como visto. Si la web cambia de formato o no se
puede leer, queda en los problemas de ejecución de la vigilancia (aparece en el estado de salud del panel admin).



### Vigilancia de la web del Ministerio: descarte automático de plantillas superadas (23-12-2026)
- `vigilancia_justicia_web.descartar_avisos_superados` pasa a «descartado» (sin publicar ni enviar nada; reversible desde el panel) los avisos **pendientes** de plantillas
  cuando hay un aviso posterior del **mismo proceso** y de las mismas oposiciones sobre notas/aptos/calificaciones/aprobados (pendiente o publicado). Deja
  `descartado_automaticamente` y `motivo_descarte`, que el panel muestra. No toca avisos publicados, de otras vías (BOE/INAP) ni que no sean plantillas.
- La alerta por correo de avisos nuevos no cuenta los que nacen ya descartados. Además, `tipo_de_aviso` ya no etiqueta como «aprobados» los resultados parciales y las publicaciones
  mal colgadas se reasignan al cuerpo que nombra el título (ver commit de la vigilancia del 23-12-2026).
- **Sin avisos duplicados por documento (25-12-2026).** La vigilancia recuerda las rutas de los PDF ya vistos (`justicia_web_documentos_vistos` en `config/vigilancia_boe`): si una publicación nueva
  repite documentos ya vistos en otra página o publicación (p. ej. el Ministerio cuelga lo mismo en la página de dos procesos), no se crea un segundo aviso.
