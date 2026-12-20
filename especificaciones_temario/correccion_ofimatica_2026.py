"""Correcciones PUNTUALES del contenido propio de ofimática (Windows 11, Word, Excel, Access) contrastado el 20-12-2026 con las páginas oficiales de
Microsoft (support.microsoft.com, es-es) y con la coherencia interna de cada ficha. Solo se cambian frases concretas (operación `sustituir` de
`actualizar_fichas_propias.py`); el resto del texto no se toca. Cada cambio indica en qué estaba mal el texto anterior."""

# --- Explorador de Windows ---------------------------------------------------------------------------------------------------------------
EXPLORADOR_001 = [
    # Microsoft: la barra de comandos del Explorador tiene Nuevo, Cortar, Copiar, Pegar, Cambiar nombre, Compartir, Eliminar, Ordenar y Ver.
    ('"Nuevo", "Copiar", "Pegar", "Renombrar", "Compartir" y "Eliminar"',
     '"Nuevo", "Cortar", "Copiar", "Pegar", "Cambiar nombre", "Compartir", "Eliminar", "Ordenar" y "Ver"'),
    # Windows 11 conserva la vista Mosaicos (Microsoft la lista entre las vistas: iconos, Lista, Detalles, Mosaicos y Contenido).
    ('Matiz: En Windows 11, la vista "Mosaicos" ha sido eliminada, aunque sigue presente en Windows 10.',
     'Matiz: Windows 11 conserva las mismas vistas que Windows 10, incluida "Mosaicos"; se eligen desde el botón "Ver" de la barra de comandos.'),
    # «Anclar a Inicio» fija la carpeta en el menú Inicio de Windows; la opción del Explorador es «Anclar a Acceso rápido».
    ('mediante la opción "Anclar a Inicio" o "Anclar a Acceso rápido".', 'mediante la opción "Anclar a Acceso rápido".'),
]
EXPLORADOR_003 = [
    # Seleccionar todo en el Explorador es Ctrl + A (Microsoft, «Métodos abreviados de teclado de Windows»); Ctrl + E era la tecla de Word en español.
    ('Presionar Ctrl + E (o Ctrl + A en teclados en español).', 'Presionar Ctrl + A (Seleccionar todo).'),
    ('Recuerda: El atajo Ctrl + E selecciona todos los elementos de la carpeta actual.',
     'Recuerda: El atajo Ctrl + A selecciona todos los elementos de la carpeta actual.'),
    ('sobre el archzip', 'sobre el archivo ZIP'),
]
EXPLORADOR_005 = [
    ('"Inicio" incluye dos secciones principales:\n'
     '- "Frecuentes": Muestra las carpetas y archivos que se han abierto recientemente, ordenados por frecuencia de uso. '
     'Se pueden eliminar elementos de esta lista haciendo clic derecho y seleccionando "Quitar de Acceso rápido".\n'
     '- "Anclados": Muestra las carpetas que el usuario ha anclado manualmente, haciendo clic derecho sobre una carpeta y seleccionando '
     '"Anclar a Inicio" (o "Anclar a Acceso rápido" en Windows 10). También se pueden anclar unidades y bibliotecas.',
     '"Inicio" muestra las secciones "Acceso rápido" (carpetas ancladas y de uso frecuente), "Favoritos" (archivos marcados como favoritos), '
     '"Reciente" (archivos abiertos hace poco) y OneDrive.\n'
     '- Para anclar una carpeta (o una unidad o biblioteca), se hace clic derecho sobre ella y se selecciona "Anclar a Acceso rápido" (en Windows 10 y 11); '
     'se quita con "Quitar de Acceso rápido".\n'
     '- No hay que confundirlo con "Anclar a Inicio", que es otra opción: coloca la carpeta en el menú Inicio de Windows.'),
    ('Matiz: Los archivos y carpetas mostrados en "Frecuentes" se basan', 'Matiz: Los archivos y carpetas mostrados en "Acceso rápido" y "Reciente" se basan'),
    ('Recuerda: Para anclar una carpeta a "Inicio", haz clic derecho sobre ella y selecciona "Anclar a Inicio".',
     'Recuerda: Para anclar una carpeta en el Explorador, haz clic derecho sobre ella y selecciona "Anclar a Acceso rápido"; "Anclar a Inicio" la lleva al menú Inicio de Windows.'),
]
EXPLORADOR_006 = [('seborra', 'se borra')]

# --- Word --------------------------------------------------------------------------------------------------------------------------------
# En Word en español Ctrl + K es Cursiva (la propia ficha lo dice); no puede ser también el atajo del hipervínculo.
WORD_002 = [('Ctrl + Enter para salto de página, Ctrl + Mayús + Enter para salto de sección,', 'Ctrl + Enter para salto de página,')]  # Ctrl+Mayús+Enter = salto de columna (ya citado); la sección no tiene atajo propio
WORD_003 = [('Hipervínculo (Ctrl + K) abre', 'Hipervínculo (Insertar > Vínculo) abre')]

# --- Excel (teclado y nombres de error en español) --------------------------------------------------------------------------------------
EXCEL_002 = [
    ('Ctrl+B (negrita), Ctrl+I (cursiva), Ctrl+S (guardar), Ctrl+A (abrir)',
     'Ctrl+N (negrita), Ctrl+K (cursiva), Ctrl+S (subrayado), Ctrl+G (guardar), Ctrl+A (abrir), Ctrl+U (libro nuevo), Ctrl+B (buscar)'),
    ('5) Error: valores como #DIV/0!, #N/A, etc.', '5) Error: valores como #¡DIV/0!, #N/A, etc.'),
]
EXCEL_003 = [
    ('#DIV/0! (división por cero), #N/A (valor no disponible), #NAME? (nombre no reconocido), #NULL! (intersección de rangos no válida), '
     '#NUM! (número no válido), #REF! (referencia a celda eliminada), #VALUE! (tipo de argumento incorrecto), '
     '#SPILL! (error de matriz dinámica, rango de desbordamiento ocupado), #CALC! (error de cálculo en funciones de matriz dinámica).',
     '#¡DIV/0! (división por cero), #N/A (valor no disponible), #¿NOMBRE? (nombre no reconocido), #¡NULO! (intersección de rangos no válida), '
     '#¡NUM! (número no válido), #¡REF! (referencia a celda eliminada), #¡VALOR! (tipo de argumento incorrecto), '
     '#¡DESBORDAMIENTO! (error de matriz dinámica, rango de desbordamiento ocupado), #¡CALC! (error de cálculo en funciones de matriz dinámica). '
     'En la versión inglesa de Excel se muestran como #DIV/0!, #NAME?, #NULL!, #NUM!, #REF!, #VALUE!, #SPILL! y #CALC!.'),
    ('Recuerda: El error #REF! suele aparecer', 'Recuerda: El error #¡REF! suele aparecer'),
]

# --- Access (nombres de tipo de dato de Access 365 en español y atajos de teclado en español) ----------------------------------------
ACCESS_002 = [
    ('Ctrl+G (abrir la ventana Inmediato de VBA), Ctrl+N (crear una nueva base de datos en blanco), Ctrl+O (abrir una base de datos existente), '
     'Ctrl+S (guardar el objeto actual), Ctrl+P (imprimir), Ctrl+Z (deshacer), Ctrl+Y (rehacer), Ctrl+C (copiar), Ctrl+X (cortar), Ctrl+V (pegar), '
     'Ctrl+A (seleccionar todo), F11',
     'Ctrl+U (crear una nueva base de datos en blanco), Ctrl+A (abrir una base de datos existente), Ctrl+G (guardar el objeto actual; '
     'dentro del editor de VBA, Ctrl+G abre la ventana Inmediato), Ctrl+P (imprimir), Ctrl+Z (deshacer), Ctrl+Y (rehacer), Ctrl+C (copiar), '
     'Ctrl+X (cortar), Ctrl+V (pegar), Ctrl+E (seleccionar todo), F11'),
    ('Ctrl+Shift+F2 (abrir el Generador de expresiones)', 'Ctrl+F2 (abrir el Generador)'),
    ('Ctrl+’ (copiar el valor del campo anterior), Ctrl+’ (copiar el valor del campo anterior en la misma columna)',
     'Ctrl+’ (copiar el valor del mismo campo del registro anterior)'),
]
ACCESS_003 = [('Autonumérico', 'Autonumeración'), ('Fecha/Hora', 'Fecha y hora')]

# --- Atención al público: ficha propia nueva con los datos de la Carta de Servicios oficial 2026-2029 -----------------------------------
TITULO_CARTA = "Carta de Servicios de Atención a la Ciudadanía (SGTAC) 2026-2029"
TEXTO_CARTA = """Carta de Servicios de Atención a la Ciudadanía de la SGTAC (2026-2029)

Qué es y quién la gestiona

Una carta de servicios es el documento con el que una unidad informa a la ciudadanía de los servicios que presta, de los compromisos de calidad que asume (con indicadores para medirlos) y de cómo reclamar si no se cumplen. La Carta de Servicios de Atención a la Ciudadanía está publicada para el periodo 2026-2029 por la Subdirección General de Transparencia y Atención al Ciudadano (SGTAC), unidad de la Dirección General de Gobernanza Pública del Ministerio para la Transformación Digital y de la Función Pública, que es también la responsable de velar por su cumplimiento y de impulsar las mejoras.

Recuerda: la responsable de la Carta es la SGTAC (Dirección General de Gobernanza Pública); vigencia 2026-2029.

Canales de atención que recoge

Portal de internet del Punto de Acceso General (PAGe); teléfono 060; WebChat 060; Oficina de Información y Atención a la Ciudadanía (calle Francisco Gervás, 7, 28071 Madrid); redes sociales (X @060gobes, Facebook @060PAG y YouTube @eAdministracionEs); y el buzón de atención del PAGe. A través de ellos se ofrece información, atención y asistencia de carácter institucional y administrativo sobre la Administración General del Estado. En la oficina presencial se atienden, entre otras cosas, los trámites del sistema Cl@ve, la información administrativa de carácter general y la asistencia en el uso de medios electrónicos.

Compromisos de calidad (ejemplos)

PAGe: publicar cada año en el BOE, antes del 31 de diciembre, la Resolución con el calendario de días inhábiles a efectos de cómputo de plazos en la AGE y la que establece el calendario de días laborales; publicar el boletín semanal de convocatorias de empleo público y el boletín quincenal de ayudas, subvenciones, becas y premios; publicar los organigramas de los ministerios en 20 días hábiles desde la publicación en el BOE de los reales decretos de estructura orgánica básica; y actualizar al menos cada semestre la información sobre la Pasarela Digital Única de la UE. Oficina presencial: tiempo de espera igual o inferior a quince minutos desde la llegada de la persona. Buzón de atención: contestar o reenviar la consulta a la unidad responsable en un máximo de 5 días hábiles desde el día siguiente a su recepción, informando de ello a la persona interesada.

Recuerda: espera presencial máxima de 15 minutos; buzón del PAGe: 5 días hábiles; calendarios de días inhábiles y laborales en el BOE antes del 31 de diciembre.

Quejas, sugerencias e incumplimientos

Las quejas y sugerencias pueden presentarse presencialmente en las oficinas de asistencia en materia de registros (OAMR), por correo postal dirigido a la SGTAC (calle Mármol, 2, 28005 Madrid) o a través de la sede electrónica del PAGe. Quien considere que se ha incumplido un compromiso puede reclamar por cualquiera de los medios del artículo 16.4 de la Ley 39/2015, indicando el compromiso que considera incumplido y los hechos. Si se verifica el incumplimiento, la persona responsable de la Carta enviará una carta de disculpa con las causas y las medidas adoptadas para subsanarlo. Estas reclamaciones no dan lugar a responsabilidad patrimonial de la Administración (art. 67 de la Ley 39/2015 y arts. 32 y siguientes de la Ley 40/2015).

Recuerda: el incumplimiento de la Carta da derecho a una carta de disculpa, no a indemnización por responsabilidad patrimonial.
"""
FUENTE_CARTA = "Contenido original de la plataforma (Carta de Servicios de Atención a la Ciudadanía de la SGTAC 2026-2029, administracion.gob.es)"

OPERACIONES = [
    {"op": "AGE", "bloque": "bloque_06", "tema": "tema_03", "sustituir": {
        "sub_div_001": {"cambios": EXPLORADOR_001}, "sub_div_003": {"cambios": EXPLORADOR_003},
        "sub_div_005": {"cambios": EXPLORADOR_005}, "sub_div_006": {"cambios": EXPLORADOR_006}}},
    {"op": "AUXILIAR", "bloque": "bloque_02", "tema": "tema_07", "sustituir": {
        "sub_div_001": {"cambios": EXPLORADOR_001}, "sub_div_003": {"cambios": EXPLORADOR_003},
        "sub_div_005": {"cambios": EXPLORADOR_005}, "sub_div_006": {"cambios": EXPLORADOR_006}}},
    {"op": "TRAMITACION_PROCESAL", "bloque": "bloque_03", "tema": "tema_03", "sustituir": {
        "sub_div_001": {"cambios": EXPLORADOR_001}, "sub_div_003": {"cambios": EXPLORADOR_003},
        "sub_div_005": {"cambios": EXPLORADOR_005}, "sub_div_006": {"cambios": EXPLORADOR_006}}},
    {"op": "AGE", "bloque": "bloque_06", "tema": "tema_04", "sustituir": {"sub_div_002": {"cambios": WORD_002}, "sub_div_003": {"cambios": WORD_003}}},
    {"op": "AUXILIAR", "bloque": "bloque_02", "tema": "tema_08", "sustituir": {"sub_div_002": {"cambios": WORD_002}, "sub_div_003": {"cambios": WORD_003}}},
    {"op": "TRAMITACION_PROCESAL", "bloque": "bloque_03", "tema": "tema_04", "sustituir": {"sub_div_002": {"cambios": WORD_002}, "sub_div_003": {"cambios": WORD_003}}},
    {"op": "AGE", "bloque": "bloque_06", "tema": "tema_05", "sustituir": {"sub_div_002": {"cambios": EXCEL_002}, "sub_div_003": {"cambios": EXCEL_003}}},
    {"op": "AUXILIAR", "bloque": "bloque_02", "tema": "tema_09", "sustituir": {"sub_div_002": {"cambios": EXCEL_002}, "sub_div_003": {"cambios": EXCEL_003}}},
    {"op": "AGE", "bloque": "bloque_06", "tema": "tema_06", "sustituir": {"sub_div_002": {"cambios": ACCESS_002}, "sub_div_003": {"cambios": ACCESS_003}}},
    {"op": "AUXILIAR", "bloque": "bloque_02", "tema": "tema_10", "sustituir": {"sub_div_002": {"cambios": ACCESS_002}, "sub_div_003": {"cambios": ACCESS_003}}},
    {"op": "AGE", "bloque": "bloque_02", "tema": "tema_01", "crear": {"propia_carta_servicios_sgtac": {"titulo": TITULO_CARTA, "texto": TEXTO_CARTA, "fuente": FUENTE_CARTA}}},
    {"op": "AUXILIAR", "bloque": "bloque_02", "tema": "tema_01", "crear": {"propia_carta_servicios_sgtac": {"titulo": TITULO_CARTA, "texto": TEXTO_CARTA, "fuente": FUENTE_CARTA}}},
]
