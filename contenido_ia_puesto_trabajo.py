"""Contenido ORIGINAL (redactado para esta plataforma, sin copiar temarios de
terceros) del epígrafe «Asistentes de inteligencia artificial en el puesto de
trabajo. Uso responsable y riesgos», que la convocatoria de 2026
(Resolución de 24 de noviembre de 2026, BOE-A-2026-24839) incorpora a:

  - Auxiliar Administrativo: Anexo I, bloque II, tema 12.
  - Administrativo (C1):     Anexo III, bloque VI, tema 8.
  - GACE (A2):               Anexo VII, bloque IV, tema 12 (junto a la
                             Administración electrónica; se carga en la fase
                             de renumeración del bloque IV, no antes).

Las normas citadas son las únicas que el texto da por sentadas; todo lo demás
son buenas prácticas de uso expresadas como tales. Los textos siguen el
formato de las fichas del temario (concepto, «Matiz», «Recuerda»).

Lo consumen `cargar_temario_ia.py` (Firestore) y los tests.
"""

TITULO_TEMA_AUX_AGE = (
    "Internet y navegadores web. Asistentes de inteligencia artificial en el "
    "puesto de trabajo. Uso responsable y riesgos."
)

# Fichas del tema de Internet de Auxiliar y Administrativo. Los ids continúan
# la numeración existente (sub_div_001..008, historia de Internet y navegadores).
FICHAS_AUX_AGE = [
    {
        "id": "sub_ia_001",
        "titulo": "Asistentes de IA: qué son y para qué se usan en el puesto de trabajo",
        "texto": """Asistentes de inteligencia artificial en el puesto de trabajo: concepto y usos

Qué es un asistente de IA

Un asistente de inteligencia artificial (IA) generativa es un programa que recibe una instrucción escrita (el prompt) y genera una respuesta en lenguaje natural: un texto, un resumen, una traducción, una tabla, un esquema o un fragmento de código. Funciona con un modelo de lenguaje de gran tamaño (LLM), entrenado con enormes cantidades de texto, que construye la respuesta prediciendo, palabra a palabra, la continuación más probable. No consulta una "verdad" almacenada: produce un texto verosímil.

Matiz: que la respuesta suene segura y esté bien redactada no significa que sea correcta. El asistente puede equivocarse y presentar el error con total naturalidad.

Recuerda: asistente de IA = herramienta que genera contenido a partir de instrucciones. Su respuesta es un borrador que hay que comprobar, no una fuente oficial.

Dónde los encontramos

Los asistentes están disponibles de varias formas: como aplicaciones o páginas web independientes (ChatGPT, Gemini, Claude y otros), integrados en los buscadores y en los navegadores, y integrados en las herramientas ofimáticas. Un ejemplo es Microsoft Copilot, que puede utilizarse desde Windows 11 y desde las aplicaciones de Microsoft 365 (Word, Excel, Outlook...). Pueden ser versiones públicas (gratuitas, abiertas a cualquier usuario) o versiones corporativas, contratadas por la organización con condiciones específicas de protección de datos.

Matiz: no es lo mismo una versión pública que una corporativa. En una versión pública, lo que se escribe puede ser tratado por el proveedor según sus propias condiciones; una versión corporativa suele ofrecer garantías contractuales y técnicas adicionales. Qué herramienta se puede usar en el trabajo lo decide la organización, no cada empleado.

Recuerda: versión pública ≠ versión corporativa. En el puesto de trabajo, solo las herramientas autorizadas por la organización.

Tareas en las que pueden ayudar

En el trabajo administrativo pueden servir de apoyo, siempre con revisión humana posterior, para: resumir un documento largo, preparar un primer borrador de un escrito o de un correo, reformular un texto con más claridad, traducir, proponer el esquema de un informe, sugerir una fórmula de hoja de cálculo o explicar un error de una macro, y organizar información en tablas o listas.

Matiz: ayudar no es decidir. En una resolución, un informe o una comunicación que lleve la firma de un empleado público, el responsable del contenido sigue siendo la persona, no la herramienta.

Recuerda: apoyo (borradores, resúmenes, traducciones, esquemas) sí; sustituir el criterio y la responsabilidad del empleado público, no.""",
    },
    {
        "id": "sub_ia_002",
        "titulo": "Uso responsable de los asistentes de IA: reglas básicas de buen uso",
        "texto": """Uso responsable de los asistentes de inteligencia artificial

Principios de buen uso

El uso responsable de un asistente de IA en el puesto de trabajo se apoya en pocas reglas, fáciles de recordar: usar solo herramientas autorizadas por la organización; no introducir datos personales, confidenciales o protegidos si la herramienta no está autorizada para tratarlos; comprobar siempre el resultado antes de usarlo; mantener la supervisión humana y la responsabilidad sobre lo que se firma o se envía; y ser transparente cuando proceda sobre el uso de la IA.

Matiz: el deber de confidencialidad de los empleados públicos (que recogen los principios éticos y de conducta del Estatuto Básico del Empleado Público, TREBEP) no desaparece porque la información se escriba en una ventana de chat. Copiar en un asistente no autorizado un expediente, un listado de personas o un documento interno equivale a sacarlo de la organización.

Recuerda: autorizada, sin datos protegidos, verificada, supervisada, responsable.

Cómo pedir bien: el prompt

La calidad de la respuesta depende de la calidad de la instrucción. Una instrucción útil indica el contexto (para qué es y a quién va dirigido), la tarea concreta (resumir, redactar, comparar...), el formato deseado (lista, tabla, longitud máxima), el tono y las restricciones (qué debe evitar). Si el primer resultado no sirve, se puede iterar: pedir ajustes, aclarar o corregir la instrucción.

Matiz: dar más contexto no obliga a dar datos personales. Se puede pedir ayuda con un modelo de escrito usando datos ficticios o marcadores como «[NOMBRE]» y completarlos fuera de la herramienta.

Recuerda: contexto + tarea + formato + tono + restricciones. Y datos ficticios o anonimizados si hay duda.

Verificar el resultado

Antes de usar un contenido generado por IA conviene: contrastar los datos, cifras, fechas y citas con fuentes oficiales (BOE, sedes electrónicas, normativa consolidada); comprobar que las normas citadas existen, están vigentes y dicen lo que el asistente afirma; revisar que no hay sesgos ni expresiones inadecuadas; y adaptar el texto al estilo y a las exigencias formales del documento administrativo.

Matiz: pedir al propio asistente que confirme que su respuesta es correcta no es una verificación válida. La comprobación debe hacerse contra una fuente externa fiable.

Recuerda: la verificación se hace con fuentes oficiales, no con el propio asistente.""",
    },
    {
        "id": "sub_ia_003",
        "titulo": "Riesgos de los asistentes de IA en el puesto de trabajo",
        "texto": """Riesgos del uso de asistentes de inteligencia artificial

Errores y «alucinaciones»

Se llama alucinación a la respuesta que parece correcta pero es falsa o inventada: normas que no existen, sentencias inexistentes, citas atribuidas a autores que no las dijeron, cifras sin base. También son frecuentes la información desactualizada (el modelo se entrena hasta una fecha y puede ignorar cambios posteriores) y la respuesta imprecisa o incompleta ante preguntas ambiguas.

Matiz: las alucinaciones no son un fallo ocasional que "se arregle" con un asistente mejor; son una característica del modo en que funcionan estos modelos, aunque su frecuencia varíe según la herramienta y la tarea.

Recuerda: alucinación = invención verosímil. Se mitiga con verificación humana.

Sesgos

Los modelos aprenden de datos creados por personas y pueden reproducir o amplificar prejuicios (de género, origen, edad, etc.) y desequilibrios de la información con la que se entrenaron. En un entorno administrativo esto es especialmente delicado cuando la herramienta se usa para clasificar, priorizar o valorar a personas.

Matiz: el principio de igualdad y la prohibición de discriminación obligan a la Administración también cuando se apoya en herramientas automatizadas.

Recuerda: sesgo = resultados sistemáticamente desiguales heredados de los datos. Exige revisión humana y trazabilidad.

Privacidad, confidencialidad y seguridad

Los principales riesgos de seguridad son: la fuga de datos (información personal o confidencial pegada en una herramienta no autorizada, que puede quedar almacenada o reutilizarse); la shadow AI o uso no autorizado de herramientas por parte de los empleados fuera del control de la organización; el phishing y el fraude mejorados con IA (correos muy bien redactados, voces o vídeos falsos, los llamados deepfakes); y la inyección de instrucciones (prompt injection), en la que un texto o un documento externo contiene órdenes ocultas que manipulan al asistente.

Matiz: la mayor parte de los incidentes no vienen de ataques sofisticados, sino de usos bienintencionados pero imprudentes, como pegar un documento interno en una herramienta pública para que lo resuma.

Recuerda: fuga de datos, shadow AI, deepfakes/phishing, prompt injection.

Otros riesgos

Hay también riesgos de propiedad intelectual (el contenido generado puede reproducir material protegido, y no siempre está claro quién responde), de dependencia excesiva (perder la costumbre de razonar, redactar o revisar por uno mismo y confiar sin criterio), de falta de transparencia (no saber cómo ha llegado la herramienta a un resultado) y de impacto ambiental (el entrenamiento y el uso de estos modelos consumen energía y agua).

Recuerda: errores, sesgos, seguridad, propiedad intelectual, dependencia, opacidad, impacto ambiental.""",
    },
    {
        "id": "sub_ia_004",
        "titulo": "Marco normativo de la IA: Reglamento europeo de IA y normativa relacionada",
        "texto": """Marco normativo de la inteligencia artificial

El Reglamento (UE) 2024/1689 de Inteligencia Artificial

El Reglamento (UE) 2024/1689 del Parlamento Europeo y del Consejo, de 13 de junio de 2024, establece normas armonizadas sobre inteligencia artificial. Es un reglamento: obligatorio en todos sus elementos y directamente aplicable en los Estados miembros. Se publicó en el Diario Oficial de la Unión Europea el 12 de julio de 2024 y entró en vigor el 1 de agosto de 2024, con una aplicación escalonada cuyo calendario modificó el Reglamento (UE) 2026/1744 (el llamado «Ómnibus digital» sobre IA), publicado en el DOUE el 24 de julio de 2026 y en vigor desde el 27 de julio de 2026 (modifica el art. 113). Calendario vigente:
- 2 de febrero de 2025: prohibiciones (art. 5) y alfabetización en IA (art. 4).
- 2 de agosto de 2025: modelos de IA de uso general (capítulo V), gobernanza y sanciones (salvo el art. 101).
- 2 de agosto de 2026: aplicación general, incluida la transparencia del art. 50 y el art. 101.
- 2 de diciembre de 2026: nuevas prohibiciones del art. 5.1 b bis) y b ter) (contenido íntimo no consentido y material de abuso sexual infantil) y marcado del art. 50.2 para los sistemas generativos comercializados antes del 2 de agosto de 2026 (art. 111.4).
- 2 de agosto de 2027: fin del plazo de adaptación de los modelos de uso general comercializados antes del 2 de agosto de 2025 (art. 111.3) y espacios de pruebas nacionales (art. 57.1).
- 2 de diciembre de 2027: sistemas de alto riesgo del anexo III (art. 6.2), aplazados desde el 2 de agosto de 2026.
- 2 de agosto de 2028: sistemas de alto riesgo del anexo I, es decir, los integrados en productos regulados (art. 6.1), aplazados desde el 2 de agosto de 2027.

Matiz: el aplazamiento afecta a los sistemas de alto riesgo, no a las prohibiciones ni a la alfabetización en IA, que ya se aplican. Las fechas pueden cambiar de nuevo con futuras reformas: ante una duda, hay que consultar el texto consolidado y vigente en EUR-Lex.

Recuerda: Reglamento (UE) 2024/1689, modificado por el Reglamento (UE) 2026/1744. Entrada en vigor: 1-agosto-2024. Prohibiciones y alfabetización: febrero de 2025. Alto riesgo: anexo III en diciembre de 2027 y anexo I en agosto de 2028.

Enfoque basado en el riesgo

El Reglamento clasifica los sistemas de IA según el riesgo que suponen: riesgo inaceptable (prácticas prohibidas, como la manipulación subliminal perjudicial o la puntuación social de personas (social scoring)); alto riesgo (sistemas que afectan a derechos o seguridad, por ejemplo en empleo, educación, acceso a servicios públicos esenciales o administración de justicia, con requisitos de gestión de riesgos, calidad de datos, documentación, transparencia, supervisión humana y ciberseguridad); riesgo limitado, con obligaciones de transparencia (informar de que se interactúa con un sistema de IA o de que un contenido ha sido generado o manipulado artificialmente); y riesgo mínimo, sin obligaciones específicas.

Matiz: un asistente de IA generativa de uso corriente (resumir un texto, redactar un borrador) no es por sí mismo un sistema de alto riesgo; lo sería el sistema usado para fines que el Reglamento enumera como tales, como valorar a candidatos en un proceso de selección.

Recuerda: cuatro niveles: inaceptable (prohibido), alto, limitado (transparencia), mínimo.

Alfabetización en IA y supervisión humana

El Reglamento obliga a los proveedores y a quienes utilizan sistemas de IA bajo su autoridad (responsables del despliegue) a adoptar medidas para que su personal tenga un nivel suficiente de alfabetización en IA. Para los sistemas de alto riesgo exige además que estén diseñados de modo que puedan ser supervisados por personas, de forma que la decisión final no quede en manos exclusivas de la máquina.

Recuerda: alfabetización en IA para el personal + supervisión humana en los sistemas de alto riesgo.

La Agencia Española de Supervisión de la Inteligencia Artificial (AESIA)

En España, la Agencia Española de Supervisión de la Inteligencia Artificial (AESIA) es la autoridad encargada de supervisar y garantizar el cumplimiento de la normativa de IA. Fue creada por la Ley 22/2021, de Presupuestos Generales del Estado para 2022, y su estatuto se aprobó por Real Decreto 729/2023, de 22 de agosto. Tiene su sede en A Coruña.

Recuerda: AESIA = autoridad supervisora de la IA en España.

Protección de datos y actuación administrativa automatizada

Cuando un asistente de IA trata datos personales se aplican el Reglamento (UE) 2016/679 (RGPD) y la Ley Orgánica 3/2018 (LOPDGDD): principios de licitud, minimización y limitación de la finalidad, confidencialidad, evaluación de impacto cuando proceda, y derecho de las personas a no ser objeto de decisiones basadas únicamente en un tratamiento automatizado con efectos jurídicos significativos (art. 22 RGPD).

Por su parte, el art. 41 de la Ley 40/2015, de Régimen Jurídico del Sector Público, define la actuación administrativa automatizada como la realizada íntegramente a través de medios electrónicos en un procedimiento administrativo y sin intervención directa de un empleado público, y exige establecer previamente el órgano responsable de definir las especificaciones, la programación, el mantenimiento, la supervisión y el control de calidad y, en su caso, la auditoría del sistema, así como el órgano responsable a efectos de impugnación. La Ley 15/2022, integral para la igualdad de trato y la no discriminación, se ocupa en su art. 23 de los algoritmos y los sistemas de toma de decisiones automatizadas, promoviendo que tengan en cuenta criterios de minimización de sesgos, transparencia y rendición de cuentas.

Matiz: el uso de un asistente de IA como ayuda para redactar un borrador no es, por sí solo, actuación administrativa automatizada: el borrador lo revisa, asume y firma un empleado público.

Recuerda: RGPD art. 22 (decisiones automatizadas); Ley 40/2015 art. 41 (actuación administrativa automatizada); Ley 15/2022 art. 23 (algoritmos y no discriminación); Esquema Nacional de Seguridad como marco de seguridad de los sistemas de la Administración.""",
    },
]

# Para el tema de GACE (bloque IV, tema 12 oficial, Administración electrónica
# + asistentes de IA) se reutilizan estas mismas fichas; el resto de fichas de
# Administración electrónica provienen de GACE III.1 y se mueven en la fase de
# renumeración. No se carga nada en GACE hasta entonces.
FICHAS_GACE_IA = FICHAS_AUX_AGE
