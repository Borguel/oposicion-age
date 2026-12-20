"""Actualización (20-12-2026) del contenido PROPIO de Gobierno Abierto y Agenda 2030 con fuentes oficiales:
- V Plan de Gobierno Abierto de España 2025-2029 (Ministerio para la Transformación Digital y de la Función Pública, NIPO 230250027).
- Real Decreto 371/2026, de 6 de mayo, por el que se crea y regula el Foro de Gobierno Abierto (BOE-A-2026-9880): deja sin efectos la
  Orden HFP/134/2018.
- Resolución 70/1 de la Asamblea General de la ONU y Estrategia de Desarrollo Sostenible 2030 (Revisada), edición febrero 2026
  (Ministerio de Derechos Sociales, Consumo y Agenda 2030, NIPO 233-26-010-4).
Corrige además un error de la ficha anterior: la Orden DSA/819/2020 regula el Consejo de Desarrollo Sostenible, no el Foro de Gobierno Abierto.

Cada operación: `reemplazar` (solo si el texto actual coincide con `hash_antes`), `crear` (fichas propias nuevas) y `fuentes` (norma del BOE que se
añade por artículos). Lo aplica `actualizar_fichas_propias.py` (vista previa y copia de seguridad)."""

TITULO_GA = "El Gobierno abierto: concepto, principios y planes de acción"
TITULO_A2030 = "La Agenda 2030 y los Objetivos de Desarrollo Sostenible"

TEXTO_GA = """El Gobierno abierto: concepto, principios y planes de acción

Concepto

El Gobierno abierto es una forma de gobernar y de administrar que se basa en la transparencia, la participación ciudadana, la colaboración y la rendición de cuentas, con el fin de acercar las instituciones a las personas, mejorar la calidad de los servicios públicos y reforzar la confianza en ellas. Se apoya en el uso de las tecnologías de la información y de los datos abiertos.

Principios informadores

Transparencia: poner a disposición de la ciudadanía la información pública de forma proactiva y garantizar el derecho de acceso a la información (Ley 19/2013). Participación: abrir cauces para que la ciudadanía intervenga en el diseño y evaluación de las políticas públicas. Colaboración: cooperación entre Administraciones, y con la sociedad civil, las empresas y las personas. Rendición de cuentas e integridad: informar de los resultados de la acción pública y prevenir conductas contrarias a la ética pública.

Alianza para el Gobierno Abierto y planes de acción

La Alianza para el Gobierno Abierto (Open Government Partnership, OGP) es una iniciativa multilateral lanzada en 2011, a la que España pertenece desde su fundación. Los países miembros suscriben la Declaración de Gobierno Abierto y aprueban planes de acción con compromisos concretos que se someten a seguimiento y a evaluación independiente. Los Planes de Acción de Gobierno Abierto de España han sido: I Plan (2012-2014), en el que se aprobó la Ley de Transparencia; II Plan (2014-2016), con la puesta en marcha del Portal de la Transparencia; III Plan (2017-2019), que creó el Foro de Gobierno Abierto; IV Plan (2020-2024), con la ratificación por España del Convenio de Tromsø y la aprobación del Sistema de Integridad de la Administración General del Estado; y V Plan (2025-2029), que es el vigente.

El V Plan de Gobierno Abierto de España 2025-2029

Se aprobó el 6 de octubre de 2025 y está vigente hasta el 31 de diciembre de 2029; lo edita el Ministerio para la Transformación Digital y de la Función Pública. Tiene 10 compromisos y 218 iniciativas, que presentan la Administración General del Estado y el denominado «Estado abierto» (Comunidades Autónomas, Ciudad Autónoma de Melilla y Federación Española de Municipios y Provincias). Los compromisos son: 1) Participación y espacio cívico; 2) Transparencia y acceso a la información; 3) Integridad y rendición de cuentas; 4) Administración abierta; 5) Gobernanza digital e inteligencia artificial; 6) Cuentas claras y abiertas; 7) Información veraz / ecosistema informativo; 8) Difusión, formación y promoción del Gobierno Abierto; 9) Observatorio de Gobierno Abierto; 10) Estado abierto. Tiene dos ejes transversales: los Objetivos de Desarrollo Sostenible de la Agenda 2030, y la inclusión social, la igualdad y la accesibilidad universal.

El Foro de Gobierno Abierto

Es el órgano de colaboración entre las Administraciones y la sociedad civil, con composición paritaria. Se creó por la Orden HFP/134/2018, de 15 de febrero, y hoy lo regula el Real Decreto 371/2026, de 6 de mayo, por el que se crea y regula el Foro de Gobierno Abierto, que dejó sin efectos aquella orden (el real decreto figura entre las fichas oficiales de este tema). Es un órgano colegiado de los previstos en el artículo 22.2 de la Ley 40/2015, está adscrito a la Secretaría de Estado de Función Pública, cuyo titular ostenta su presidencia, y funciona en Pleno, en Comisión Permanente y en grupos de trabajo. Entre sus funciones están analizar y debatir las iniciativas de los Planes de Acción de Gobierno Abierto, examinar sus borradores, hacer su seguimiento y analizar sus informes de autoevaluación.

Datos abiertos y reutilización

La Ley 37/2007 regula la reutilización de la información del sector público y el portal datos.gob.es ofrece conjuntos de datos abiertos de las Administraciones, que cualquier persona puede reutilizar.

Aviso para no confundir: la Orden DSA/819/2020 (fichas oficiales de este tema) regula el Consejo de Desarrollo Sostenible, el órgano de participación de la Agenda 2030 (ver la ficha siguiente); no regula el Foro de Gobierno Abierto.

Recuerda: Gobierno abierto = transparencia + participación + colaboración (+ rendición de cuentas); OGP (2011); V Plan 2025-2029 (10 compromisos, 218 iniciativas); Foro de Gobierno Abierto: Real Decreto 371/2026."""

TEXTO_A2030 = """La Agenda 2030 y los Objetivos de Desarrollo Sostenible

La Agenda 2030 para el Desarrollo Sostenible fue aprobada por la Asamblea General de las Naciones Unidas el 25 de septiembre de 2015 (Resolución 70/1, «Transformar nuestro mundo: la Agenda 2030 para el Desarrollo Sostenible»). Es un plan de acción en favor de las personas, el planeta y la prosperidad, que busca también fortalecer la paz universal y el acceso a la justicia; se resume en las «cinco P»: personas, planeta, prosperidad, paz y alianzas (partnerships). Se concreta en 17 Objetivos de Desarrollo Sostenible (ODS) y 169 metas, de carácter integrado e indivisible, que se aplican a todos los países y deben alcanzarse en 2030.

Los 17 Objetivos de Desarrollo Sostenible

1. Fin de la pobreza. 2. Hambre cero. 3. Salud y bienestar. 4. Educación de calidad. 5. Igualdad de género. 6. Agua limpia y saneamiento. 7. Energía asequible y no contaminante. 8. Trabajo decente y crecimiento económico. 9. Industria, innovación e infraestructura. 10. Reducción de las desigualdades. 11. Ciudades y comunidades sostenibles. 12. Producción y consumo responsables. 13. Acción por el clima. 14. Vida submarina. 15. Vida de ecosistemas terrestres. 16. Paz, justicia e instituciones sólidas. 17. Alianzas para lograr los objetivos.

La Agenda 2030 en España

España impulsa su implementación mediante el Plan de Acción para la Implementación de la Agenda 2030 (2018) y la Estrategia de Desarrollo Sostenible 2030, aprobada en 2021 y revisada en 2026 (Estrategia de Desarrollo Sostenible 2030 (Revisada), edición de febrero de 2026, del Ministerio de Derechos Sociales, Consumo y Agenda 2030). La revisión actualiza el diagnóstico, las metas y las políticas públicas, y reestructura los Retos País, que pasan de ocho a cuatro: 1) un estado del bienestar fuerte y universal para acabar con la pobreza y la desigualdad; 2) un sistema económico circular generador de bienestar y justicia social, laboral y ambiental; 3) una vertebración territorial sostenible para mejorar la cohesión social y abordar la emergencia climática y ambiental; y 4) vidas libres, iguales y en comunidad. A ellos se suma una dimensión transversal de gobernanza y coherencia de las políticas de desarrollo sostenible.

La gobernanza se articula mediante órganos como la Comisión Delegada del Gobierno para la Agenda 2030, la Conferencia Sectorial y el Consejo de Desarrollo Sostenible, en el que participa la sociedad civil (regulado por la Orden DSA/819/2020, entre las fichas oficiales del tema sobre Gobierno Abierto y Agenda 2030). La coordinación corresponde al departamento ministerial con competencias en Agenda 2030 (actualmente, el Ministerio de Derechos Sociales, Consumo y Agenda 2030).

Matiz: los ODS no son una norma jurídica vinculante, sino un compromiso político internacional que los Estados desarrollan mediante sus propias políticas y normas.

Recuerda: Agenda 2030 = ONU, 25-9-2015; 17 ODS y 169 metas; horizonte 2030; cinco «P»; en España, Estrategia de Desarrollo Sostenible 2030 (2021), revisada en 2026 con 4 Retos País."""

FUENTE_RD371 = [{"norma": "Real Decreto 371/2026", "boe_id": "BOE-A-2026-9880", "guarda_titulo": "Foro de Gobierno Abierto", "articulos": "todos"}]

OPERACIONES = [
    {"op": "AGE", "bloque": "bloque_01", "tema": "tema_06",
     "reemplazar": {"sub_div_001": {"titulo": TITULO_GA, "texto": TEXTO_GA, "hash_antes": "36395705a6b2"},
                    "sub_div_002": {"titulo": TITULO_A2030, "texto": TEXTO_A2030, "hash_antes": "0968cd7a9596"}},
     "fuentes": FUENTE_RD371, "prefijo_id": "sub_rd371_"},
    {"op": "AUXILIAR", "bloque": "bloque_01", "tema": "tema_06",
     "reemplazar": {"sub_div_001": {"titulo": TITULO_GA, "texto": TEXTO_GA, "hash_antes": "36395705a6b2"},
                    "sub_div_002": {"titulo": TITULO_A2030, "texto": TEXTO_A2030, "hash_antes": "0968cd7a9596"}},
     "fuentes": FUENTE_RD371, "prefijo_id": "sub_rd371_"},
    # GACE: sus temas 24 y 27 no tenían contenido propio sobre el concepto, los planes de acción y la Agenda 2030
    {"op": "GACE", "bloque": "bloque_03", "tema": "tema_07",
     "crear": {"propia_gobierno_abierto": {"titulo": TITULO_GA, "texto": TEXTO_GA, "fuente": "Contenido original de la plataforma (V Plan de Gobierno Abierto 2025-2029; Real Decreto 371/2026)"}},
     "fuentes": FUENTE_RD371, "prefijo_id": "sub_rd371_"},
    {"op": "GACE", "bloque": "bloque_03", "tema": "tema_10",
     "crear": {"propia_agenda_2030": {"titulo": TITULO_A2030, "texto": TEXTO_A2030, "fuente": "Contenido original de la plataforma (Resolución 70/1 de la ONU; Estrategia de Desarrollo Sostenible 2030 revisada, 2026)"}}},
]
