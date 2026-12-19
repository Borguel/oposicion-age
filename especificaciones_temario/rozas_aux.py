"""Auxiliar Administrativo del Ayuntamiento de Las Rozas de Madrid (LI-01/2024, oposición libre, C2): 25 temas.

Enunciados literales del Anexo I de las bases (PDF oficial «Temario LI-01-2024», Concejalía de Recursos Humanos de Las Rozas).
Contenido: texto OFICIAL consolidado del BOE (nada de terceros), con los artículos que cubre cada enunciado. Oposición OCULTA
(solo para quien la tenga concedida desde el panel admin, como Metro): ver oposiciones.py (AUXILIAR_ROZAS).

Los 7 bloques son la agrupación del propio Anexo I por materias (constitucional, régimen local, Ley 39/2015, sector público
y administración electrónica, hacienda local y tributos, igualdad y empleo público, contratación y presupuestos).
"""
COLECCION = "Temario Auxiliar Las Rozas"

BLOQUES = {
    "bloque_01": "Constitucional y organización del Estado",
    "bloque_02": "Régimen local",
    "bloque_03": "Procedimiento administrativo común (Ley 39/2015)",
    "bloque_04": "Sector público y administración electrónica",
    "bloque_05": "Hacienda local y tributos",
    "bloque_06": "Igualdad y empleo público",
    "bloque_07": "Contratación y presupuestos locales",
}

CE = ("BOE-A-1978-31229", "Constitución Española", "Constitución")
LBRL = ("BOE-A-1985-5392", "Ley 7/1985", "Régimen Local")
LPAC = ("BOE-A-2015-10565", "Ley 39/2015", "39/2015")
LRJSP = ("BOE-A-2015-10566", "Ley 40/2015", "40/2015")
RD203 = ("BOE-A-2021-5032", "Real Decreto 203/2021", "203/2021")
TRLRHL = ("BOE-A-2004-4214", "Real Decreto Legislativo 2/2004 (Haciendas Locales)", "Haciendas Locales")
LGT = ("BOE-A-2003-23186", "Ley 58/2003", "General Tributaria")
LOI = ("BOE-A-2007-6115", "Ley Orgánica 3/2007", "igualdad efectiva")
TREBEP = ("BOE-A-2015-11719", "RDLeg 5/2015 (EBEP)", "Empleado Público")
LCSP = ("BOE-A-2017-12902", "Ley 9/2017 (contratos del sector público)", "Contratos del Sector Público")
ESTATUTO_MADRID = ("BOE-A-1983-6317", "Ley Orgánica 3/1983 (Estatuto de Autonomía de Madrid)", "Estatuto de Autonomía de la Comunidad de Madrid")
DEFENSOR = ("BOE-A-1981-10325", "Ley Orgánica 3/1981", "Defensor del Pueblo")
LOPJ = ("BOE-A-1985-12666", "Ley Orgánica 6/1985", "Poder Judicial")


def f(base, articulos="todos", **kw):
    # limpiar_notas: sin las notas de «historia legislativa» del BOE (si no, salen preguntas sobre qué norma modificó qué artículo).
    return {"boe_id": base[0], "norma": base[1], "guarda_titulo": base[2], "articulos": articulos, "limpiar_notas": True, **kw}


TEMAS = {
    "bloque_01/tema_01": {
        "titulo": "La Constitución española de 1978. Derechos y deberes fundamentales de los españoles. Garantía y suspensión.",
        "propias": [], "fuentes": [f(CE, [(1, 55)])],
    },
    "bloque_01/tema_02": {
        "titulo": "La Corona. Las Cortes Generales: composición, atribuciones y funcionamiento. Órganos dependientes de las Cortes Generales: El Tribunal de Cuentas y el Defensor del Pueblo. El Poder Judicial.",
        "propias": [],
        "fuentes": [f(CE, [(56, 96), (117, 127), 136]), f(DEFENSOR), f(LOPJ, [(1, 12)])],
    },
    "bloque_01/tema_03": {
        "titulo": "La Organización territorial del Estado en la Constitución. Principios generales. La Administración Local. Comunidades autónomas y Estatutos de Autonomía. Especial referencia a la Comunidad de Madrid: instituciones de Gobierno y competencias en el Estatuto.",
        "propias": [],
        "fuentes": [f(CE, [(137, 158)]), f(ESTATUTO_MADRID, [(1, 44)])],
    },
    "bloque_02/tema_01": {
        "titulo": "La Ley 7/1985, de 2 de abril, Reguladora de las Bases del Régimen Local. El Municipio. Territorio y población. Organización.",
        "propias": [], "fuentes": [f(LBRL, [(1, 30)])],
    },
    "bloque_02/tema_02": {
        "titulo": "La Ley 7/1985, Reguladora de las Bases del Régimen Local: Régimen de organización en los municipios de gran población. Ámbito de aplicación. Organización y funcionamiento de los órganos municipales necesarios: Organización del Pleno, El Alcalde. Los Tenientes de Alcalde. Organización de la Junta de Gobierno Local.",
        "propias": [], "fuentes": [f(LBRL, [(19, 24), (121, 138)])],
    },
    "bloque_02/tema_03": {
        "titulo": "Ordenanzas y reglamentos de las Entidades Locales. Clases de normas locales. Procedimiento de elaboración y aprobación. Límites de la potestad reglamentaria local. Incumplimiento o infracción de las ordenanzas. Bandos. El reglamento orgánico.",
        "propias": [], "fuentes": [f(LBRL, [4, 49, 55, 56, 70, (121, 123), (139, 141)], sin=["70 ter"])],
    },
    "bloque_03/tema_01": {
        "titulo": "La Ley 39/2015, del Procedimiento Administrativo Común de las Administraciones Públicas: Objeto y Ámbito de aplicación. La capacidad de obrar y concepto de interesado. Identificación y firma de los interesados.",
        "propias": [], "fuentes": [f(LPAC, [(1, 12)])],
    },
    "bloque_03/tema_02": {
        "titulo": "La Ley 39/2015, del Procedimiento Administrativo Común de las Administraciones Públicas. Normas generales de actuación.",
        "propias": [], "fuentes": [f(LPAC, [(13, 28)])],
    },
    "bloque_03/tema_03": {
        "titulo": "La Ley 39/2015, del Procedimiento Administrativo Común de las Administraciones Públicas: Términos y plazos.",
        "propias": [], "fuentes": [f(LPAC, [(29, 33)])],
    },
    "bloque_03/tema_04": {
        "titulo": "La Ley 39/2015, del Procedimiento Administrativo Común de las Administraciones Públicas: De los actos administrativos. Requisitos. Eficacia.",
        "propias": [], "fuentes": [f(LPAC, [(34, 46)])],
    },
    "bloque_03/tema_05": {
        "titulo": "La Ley 39/2015, del Procedimiento Administrativo Común de las Administraciones Públicas: Nulidad y anulabilidad.",
        "propias": [], "fuentes": [f(LPAC, [(47, 52)])],
    },
    "bloque_03/tema_06": {
        "titulo": "La Ley 39/2015, del Procedimiento Administrativo Común de las Administraciones Públicas: De las disposiciones sobre el procedimiento administrativo común. Garantías. Iniciación y Ordenación.",
        "propias": [], "fuentes": [f(LPAC, [(53, 74)])],
    },
    "bloque_03/tema_07": {
        "titulo": "La Ley 39/2015, del Procedimiento Administrativo Común de las Administraciones Públicas (VI): De las disposiciones sobre el procedimiento administrativo común. Instrucción del procedimiento. Finalización del procedimiento.",
        "propias": [], "fuentes": [f(LPAC, [(75, 95)])],
    },
    "bloque_03/tema_08": {
        "titulo": "La Ley 39/2015, del Procedimiento Administrativo Común de las Administraciones Públicas: Del procedimiento administrativo. De la tramitación simplificada. Ejecución. Revisión de oficio.",
        "propias": [], "fuentes": [f(LPAC, [(96, 111)])],
    },
    "bloque_03/tema_09": {
        "titulo": "La Ley 39/2015, del Procedimiento Administrativo Común de las Administraciones Públicas: Recursos administrativos.",
        "propias": [], "fuentes": [f(LPAC, [(112, 126)])],
    },
    "bloque_04/tema_01": {
        "titulo": "Ley 40/2015, Régimen jurídico del Sector Público. Órganos colegiados de las distintas Administraciones Públicas. Funcionamiento. Abstención y recusación. La Sede Electrónica.",
        "propias": [], "fuentes": [f(LRJSP, [(15, 24), (38, 39)])],
    },
    "bloque_04/tema_02": {
        "titulo": "Real Decreto 203/2021, de 30 de marzo, por el que se aprueba el Reglamento de actuación y funcionamiento del sector público por medios electrónicos. Disposiciones generales. Portales de internet, Punto de Acceso General electrónico y sedes electrónicas.",
        "propias": [], "fuentes": [f(RD203, [(1, 22)])],
    },
    "bloque_05/tema_01": {
        "titulo": "El Real Decreto Legislativo 2/2004, de 5 de marzo, texto refundido de la Ley Reguladora de las Haciendas Locales. Ámbito de aplicación. Recursos de las Haciendas Locales: Tributos. Tasas. Contribuciones especiales. Impuestos.",
        "propias": [], "fuentes": [f(TRLRHL, [(1, 55)])],
    },
    "bloque_05/tema_02": {
        "titulo": "El Real Decreto Legislativo 2/2004, de 5 de marzo, texto refundido de la Ley Reguladora de las Haciendas Locales. Recursos de los municipios: Enumeración. Tributos propios.",
        "propias": [], "fuentes": [f(TRLRHL, [(56, 127)])],
    },
    "bloque_05/tema_03": {
        "titulo": "La Ley 58/2003 de 17 de diciembre, General Tributaria. La recaudación de los ingresos de derecho público. Los tributos. Disposiciones generales. Obligados tributarios. La deuda tributaria.",
        "propias": [], "fuentes": [f(LGT, [(1, 68), (160, 177)])],
    },
    "bloque_06/tema_01": {
        "titulo": "La Ley Orgánica 3/2007, de 22 de marzo, para la igualdad efectiva de mujeres y hombres. Objetivo y ámbito de la Ley. Medidas de Igualdad en el empleo para la Administración General del Estado y en los organismos públicos vinculados o dependientes de ella.",
        "propias": [], "fuentes": [f(LOI, [(1, 2), (51, 64)])],
    },
    "bloque_06/tema_02": {
        "titulo": "Real Decreto Legislativo 5/2015, texto refundido de la Ley del Estatuto Básico del Empleado Público: Personal al servicio de las Administraciones Públicas. Derechos y deberes. Código de conducta de los empleados públicos: Derechos de los empleados públicos. Derecho a la carrera profesional y a la promoción interna. La evaluación del desempeño.",
        "propias": [], "fuentes": [f(TREBEP, [(1, 13), (14, 30)])],
    },
    "bloque_06/tema_03": {
        "titulo": "Real Decreto Legislativo 5/2015, texto refundido de la Ley del Estatuto Básico del Empleado Público: Deberes de los empleados públicos. Código de Conducta. Adquisición y pérdida de la relación de servicio.",
        "propias": [], "fuentes": [f(TREBEP, [(52, 67)])],
    },
    "bloque_07/tema_01": {
        "titulo": "La Ley 9/2017, de 8 de noviembre, de Contratos del Sector Público: De los contratos de las Administraciones Públicas. Disposiciones generales. De las actuaciones relativas a la contratación de las Administraciones Públicas. Preparación. Adjudicación. Efectos, cumplimiento y extinción.",
        "propias": [], "fuentes": [f(LCSP, [(108, 222)])],
    },
    "bloque_07/tema_02": {
        "titulo": "Los Presupuestos Locales: concepto, principios y estructura. Elaboración del Presupuesto. Su liquidación. Principios presupuestarios y fases del proceso presupuestario. Los créditos presupuestarios. Modificación de los créditos iniciales.",
        "propias": [], "fuentes": [f(TRLRHL, [(162, 193)])],
    },
}

# Correspondencia con la numeración del Anexo I de las bases (Tema N -> ruta del tema en esta colección).
NUMERACION_ANEXO = {
    1: "bloque_01/tema_01", 2: "bloque_01/tema_02", 3: "bloque_01/tema_03",
    4: "bloque_02/tema_01", 5: "bloque_02/tema_02", 6: "bloque_02/tema_03",
    7: "bloque_03/tema_01", 8: "bloque_03/tema_02", 9: "bloque_03/tema_03", 10: "bloque_03/tema_04", 11: "bloque_03/tema_05",
    12: "bloque_03/tema_06", 13: "bloque_03/tema_07", 14: "bloque_03/tema_08", 15: "bloque_03/tema_09",
    16: "bloque_04/tema_01", 17: "bloque_04/tema_02",
    18: "bloque_05/tema_01", 19: "bloque_05/tema_02", 20: "bloque_05/tema_03",
    21: "bloque_06/tema_01", 22: "bloque_06/tema_02", 23: "bloque_06/tema_03",
    24: "bloque_07/tema_01", 25: "bloque_07/tema_02",
}
