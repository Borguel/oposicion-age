"""Títulos CORTOS de los temas, para los selectores (Test Personalizado, Test Oficial, estadísticas...).

El campo `titulo` de cada tema guarda el enunciado OFICIAL literal del programa (muy largo: enumera todo
lo que contiene el tema). Para elegir tema basta una etiqueta corta; se guarda aparte en `titulo_corto`
y el enunciado oficial se sigue mostrando en las guías, las páginas de temario y como ayuda (tooltip).

Las etiquetas son redacción propia (resumen del enunciado), no de ninguna academia. Orden = orden oficial.
"""

# Auxiliar Administrativo del Estado (C2): bloque I (16) + bloque II (12)
AUXILIAR = [
    ["La Constitución Española de 1978", "Tribunal Constitucional, reforma y Corona", "Las Cortes Generales",
     "El Poder Judicial", "El Gobierno y la Administración", "Gobierno Abierto y Agenda 2030",
     "Ley de Transparencia (19/2013)", "La Administración General del Estado", "Organización territorial del Estado",
     "La Unión Europea", "Procedimiento administrativo y recurso contencioso", "Protección de datos personales",
     "El personal funcionario", "Derechos y deberes de los funcionarios", "El presupuesto del Estado",
     "Igualdad y violencia de género"],
    ["Atención al público", "Servicios de información administrativa", "Documento, registro y archivo",
     "Administración electrónica", "Informática básica", "Windows", "Explorador de Windows", "Word 365",
     "Excel 365", "Access 365", "Outlook 365", "Internet e IA en el puesto de trabajo"],
]

# Administrativo del Estado (C1): 6 bloques (11 + 4 + 7 + 9 + 6 + 8)
AGE = [
    ["La Constitución Española de 1978", "La Corona", "Las Cortes Generales", "El Poder Judicial",
     "El Gobierno y la Administración", "Gobierno Abierto y Agenda 2030", "Ley de Transparencia (19/2013)",
     "La Administración General del Estado", "Comunidades Autónomas", "La Administración local", "La Unión Europea"],
    ["Atención al público", "Documento, registro y archivo", "Administración electrónica", "Protección de datos personales"],
    ["Fuentes del derecho administrativo", "El acto administrativo", "Procedimiento administrativo y recurso contencioso",
     "Contratos del sector público", "Formas de la actividad administrativa", "Responsabilidad patrimonial",
     "Igualdad y violencia de género"],
    ["Personal al servicio de las Administraciones", "Selección de personal", "Funcionarios de carrera e interinos",
     "Condición de funcionario y situaciones administrativas", "Provisión de puestos y carrera",
     "Incompatibilidades y régimen disciplinario", "Seguridad Social de los funcionarios", "Personal laboral",
     "Seguridad Social del personal laboral"],
    ["El presupuesto y su ciclo", "El presupuesto del Estado", "Ejecución del gasto",
     "Retribuciones e indemnizaciones", "Gastos corrientes, inversión y transferencias",
     "Gestión económica de contratos y subvenciones"],
    ["Informática básica", "Windows", "Explorador de Windows", "Word 365", "Excel 365", "Access 365", "Outlook 365",
     "Internet e IA en el puesto de trabajo"],
]

# Gestión de la Administración Civil del Estado (A2): 6 bloques (11 + 6 + 10 + 13 + 10 + 8)
GACE = [
    ["La Constitución y su reforma", "Derechos y deberes fundamentales", "El Tribunal Constitucional", "La Corona",
     "Las Cortes Generales", "El Gobierno", "El Poder Judicial", "La Administración General del Estado",
     "El sector público institucional", "Comunidades Autónomas", "La Administración local"],
    ["La Unión Europea: antecedentes y Tratados", "Consejo Europeo, Consejo y Comisión", "Parlamento Europeo y TJUE",
     "Fuentes del Derecho de la UE", "Presupuesto y fondos europeos", "Políticas de la Unión Europea"],
    ["Modernización y Agenda Digital", "Política económica y presupuestaria", "Política ambiental",
     "La Seguridad Social", "Empleo y prestaciones", "Inmigración y asilo", "Gobierno Abierto y transparencia",
     "Protección de datos personales", "Igualdad y violencia de género", "Otras políticas públicas"],
    ["Fuentes del derecho administrativo", "El reglamento y los principios generales", "El acto administrativo",
     "Contratos del sector público (I)", "Contratos del sector público (II)", "Formas de la actividad administrativa",
     "La expropiación forzosa", "Régimen patrimonial", "Responsabilidad patrimonial",
     "Procedimiento Administrativo Común y régimen jurídico", "Derechos de los ciudadanos y garantías",
     "Administración electrónica e IA", "Jurisdicción contencioso-administrativa"],
    ["Personal al servicio de las Administraciones", "Derechos, deberes y disciplina", "Planificación y selección",
     "Provisión de puestos y carrera", "Situaciones administrativas e incompatibilidades", "Retribuciones",
     "Personal laboral y convenio único", "Negociación colectiva y huelga", "MUFACE y clases pasivas",
     "Empleo público y discapacidad"],
    ["El presupuesto y la Ley General Presupuestaria", "Leyes de presupuestos", "Modificaciones de crédito",
     "Control del gasto público", "Ejecución del gasto", "Gastos de bienes, inversión y transferencias",
     "Ingresos públicos", "Retribuciones y nóminas"],
]

# Justicia: etiquetas por número OFICIAL de tema (el reparto en bloques lo da justicia_comun.BLOQUES_*)
_COMUN_1_15 = ["La Constitución Española de 1978", "Igualdad y no discriminación por razón de género",
               "El Gobierno y la Administración", "Organización territorial del Estado", "La Unión Europea",
               "El Poder Judicial", "Tribunal Supremo, Audiencia Nacional y TSJ"]

GESTION_PROCESAL = (
    _COMUN_1_15 + [
        "Tribunales de Instancia", "La Justicia de Paz", "Carta de Derechos de los Ciudadanos ante la Justicia",
        "La Oficina judicial y su modernización", "El Letrado de la Administración de Justicia",
        "Cuerpos de funcionarios de Justicia", "Cuerpos Generales (I)", "Cuerpos Generales (II)", "Libertad sindical",
        "Las partes en el proceso civil", "Representación, legitimación y asistencia letrada",
        "Jurisdicción y competencia", "Los actos procesales", "Las resoluciones judiciales",
        "Comunicación con otros tribunales y autoridades", "Comunicación con las partes",
        "Archivos y documentación judicial", "Procedimientos declarativos y diligencias previas",
        "El juicio ordinario", "El juicio verbal", "División judicial de patrimonios", "Proceso monitorio y juicio cambiario",
        "Procesos matrimoniales y de menores", "Jurisdicción voluntaria", "Los recursos en el proceso civil",
        "Casación y revisión de sentencias", "La ejecución forzosa", "Ejecución dineraria", "El procedimiento de apremio",
        "Ejecuciones no dinerarias", "Medidas cautelares", "Costas y gastos procesales", "El Registro Civil",
        "Los asientos registrales", "Publicidad del Registro Civil", "El sistema procesal penal",
        "Las partes en el proceso penal", "El sumario", "Medidas cautelares personales", "El período intermedio",
        "Prueba y juicio oral en el proceso penal", "El procedimiento abreviado", "Juicios rápidos",
        "El Tribunal del Jurado", "Violencia sobre la mujer", "Responsabilidad penal del menor",
        "Juicio sobre delitos leves", "Recursos en el proceso penal", "Ejecución de sentencias penales",
        "Contencioso-administrativo: organización y competencia", "Contencioso-administrativo: partes y actos impugnables",
        "Contencioso-administrativo: interposición y expediente", "Contencioso-administrativo: demanda, prueba y sentencia",
        "Procedimiento abreviado contencioso", "Recursos en el contencioso-administrativo",
        "Procedimientos especiales contenciosos", "Disposiciones comunes del contencioso-administrativo",
        "El proceso laboral (I)", "El proceso laboral (II)", "El proceso laboral (III): procesos especiales",
        "El concurso de acreedores"])

TRAMITACION_PROCESAL = (
    _COMUN_1_15[:7] + [
        "Tribunales de Instancia y Justicia de Paz", "Carta de Derechos de los Ciudadanos ante la Justicia",
        "La Oficina judicial y su modernización", "El Letrado de la Administración de Justicia",
        "Cuerpos de funcionarios de Justicia", "Cuerpos Generales (I)", "Cuerpos Generales (II)", "Libertad sindical",
        "Medios adecuados de solución de controversias y declarativos civiles", "La ejecución civil",
        "Procesos especiales civiles", "Jurisdicción voluntaria", "Procedimientos penales",
        "Delitos leves, juicios rápidos y ejecución penal", "Contencioso-administrativo", "El proceso laboral",
        "Los recursos", "Los actos procesales", "Las resoluciones judiciales",
        "Comunicación con otros tribunales y autoridades", "Comunicación con las partes", "El Registro Civil",
        "Inscripciones del Registro Civil", "Archivos judiciales", "Informática básica", "Windows",
        "Explorador de Windows", "Word 365", "Outlook 365", "Internet"])

AUXILIO_JUDICIAL = (
    _COMUN_1_15[:7] + [
        "Tribunales de Instancia y Justicia de Paz", "Carta de Derechos de los Ciudadanos ante la Justicia",
        "La Oficina judicial y su modernización", "El Letrado de la Administración de Justicia",
        "Cuerpos de funcionarios de Justicia", "Cuerpos Generales (I)", "Cuerpos Generales (II)", "Libertad sindical",
        "Procedimientos declarativos civiles", "La ejecución civil", "Procedimientos penales",
        "Contencioso-administrativo", "El proceso laboral", "Los actos procesales", "Las resoluciones judiciales",
        "Comunicación con otros tribunales y autoridades", "Comunicación con las partes", "El Registro Civil",
        "Archivos judiciales"])


def _por_bloques(listas):
    return {f"bloque_{b:02d}/tema_{t:02d}": titulo
            for b, lista in enumerate(listas, 1) for t, titulo in enumerate(lista, 1)}


def _justicia(lista, bloques):
    salida = {}
    for b, (_nombre, ini, fin) in enumerate(bloques, 1):
        for n in range(ini, fin + 1):
            salida[f"bloque_{b:02d}/tema_{n - ini + 1:02d}"] = lista[n - 1]
    return salida


def todos():
    """{oposicion: {"bloque_XX/tema_YY": titulo_corto}}"""
    from especificaciones_temario import justicia_comun as c
    return {
        "AUXILIAR": _por_bloques(AUXILIAR),
        "AGE": _por_bloques(AGE),
        "GACE": _por_bloques(GACE),
        "GESTION_PROCESAL": _justicia(GESTION_PROCESAL, c.BLOQUES_GESTION),
        "TRAMITACION_PROCESAL": _justicia(TRAMITACION_PROCESAL, c.BLOQUES_TRAMITACION),
        "AUXILIO_JUDICIAL": _justicia(AUXILIO_JUDICIAL, c.BLOQUES_AUXILIO),
    }
