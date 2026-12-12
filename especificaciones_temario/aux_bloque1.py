"""Auxiliar, bloque I (Organización pública): contenido OFICIAL del BOE (texto consolidado) reorganizado
tema a tema según el enunciado del Anexo I de BOE-A-2026-24839 (la clasificación automática anterior
repartía mal algunas normas). Los temas 6 (parte propia) y 10 (UE, ya cargado) se tratan aparte."""
from especificaciones_temario import contenido_aux_bloque1 as propio

COLECCION = "Temario Auxiliar"

CE = ("BOE-A-1978-31229", "Constitución Española", "Constitución")
LPAC = ("BOE-A-2015-10565", "Ley 39/2015", "39/2015")
LRJSP = ("BOE-A-2015-10566", "Ley 40/2015", "40/2015")
TREBEP = ("BOE-A-2015-11719", "RDLeg 5/2015 (EBEP)", "Empleado Público")


def f(base, articulos="todos", **kw):
    return {"boe_id": base[0], "norma": base[1], "guarda_titulo": base[2], "articulos": articulos, **kw}


TEMAS = {
    "bloque_01/tema_01": {
        "titulo": "La Constitución Española de 1978. Características. Los principios constitucionales y los valores superiores. Derechos y deberes fundamentales. Su garantía y suspensión.",
        "propias": [], "fuentes": [f(CE, [(1, 55)])],
    },
    "bloque_01/tema_02": {
        "titulo": "El Tribunal Constitucional. La reforma de la Constitución. La Corona: funciones constitucionales del Rey. Sucesión y regencia.",
        "propias": [],
        "fuentes": [f(CE, [(56, 65), (159, 169)]),
                    f(("BOE-A-1979-23709", "Ley Orgánica 2/1979", "Tribunal Constitucional"), [(1, 26)])],
    },
    "bloque_01/tema_03": {
        "titulo": "Las Cortes Generales: composición, atribuciones y funcionamiento del Congreso de los Diputados y del Senado. El Defensor del Pueblo.",
        "propias": [],
        "fuentes": [f(CE, [(66, 96)]), f(("BOE-A-1981-10325", "Ley Orgánica 3/1981", "Defensor del Pueblo"))],
    },
    "bloque_01/tema_04": {
        "titulo": "El Poder Judicial. El Consejo General del Poder Judicial. El Tribunal Supremo. La organización judicial española.",
        "propias": [],
        "fuentes": [f(CE, [(117, 127)]),
                    f(("BOE-A-1985-12666", "Ley Orgánica 6/1985", "Poder Judicial"), [(1, 37), (53, 103), (558, 584)])],
    },
    "bloque_01/tema_05": {
        "titulo": "El Gobierno y la Administración. El Presidente del Gobierno. El Consejo de Ministros. Designación, causas de cese y responsabilidad del Gobierno.",
        "propias": [],
        "fuentes": [f(CE, [(97, 116)]), f(("BOE-A-1997-25336", "Ley 50/1997", "Gobierno"))],
    },
    "bloque_01/tema_06": {
        "titulo": "El Gobierno Abierto: concepto y principios informadores. La Agenda 2030 y los Objetivos de Desarrollo Sostenible.",
        "propias": propio.T6,
        "fuentes": [f(("BOE-A-2020-10270", "Orden DSA/819/2020", "DSA/819/2020")),
                    f(("BOE-A-2007-19814", "Ley 37/2007", "reutilización"))],
    },
    "bloque_01/tema_07": {
        "titulo": "La Ley 19/2013, de 9 de diciembre, de transparencia, acceso a la información pública y buen gobierno.",
        "propias": [], "fuentes": [f(("BOE-A-2013-12887", "Ley 19/2013", "19/2013"))],
    },
    "bloque_01/tema_08": {
        "titulo": "La Administración General del Estado. Órganos centrales. Órganos superiores y órganos directivos. Órganos territoriales. Otros órganos administrativos. La Administración del Estado en el exterior.",
        "propias": [],
        "fuentes": [f(LRJSP, [(54, 80)]), f(("BOE-A-2014-3248", "Ley 2/2014", "Servicio Exterior"), [(41, 60)])],
    },
    "bloque_01/tema_09": {
        "titulo": "La organización territorial del Estado. Las Comunidades Autónomas: Constitución y distribución de competencias entre el Estado y las Comunidades Autónomas. La Administración local: entidades que la integran. La provincia, el municipio y la isla.",
        "propias": [],
        "fuentes": [f(CE, [(137, 158)]), f(("BOE-A-1985-5392", "Ley 7/1985", "Régimen Local"), [(1, 45)])],
    },
    "bloque_01/tema_11": {
        "titulo": "Las Leyes del Procedimiento Administrativo Común de las Administraciones Públicas y del Régimen Jurídico del Sector Público. El procedimiento administrativo común y sus fases. La revisión de los actos en vía administrativa: revisión de oficio y recursos administrativos. El recurso contencioso-administrativo. Actividad administrativa impugnable. Las partes: capacidad, legitimación, representación y defensa.",
        "propias": [],
        "fuentes": [f(LPAC), f(LRJSP, [(1, 53)]),
                    f(("BOE-A-1998-16718", "Ley 29/1998", "Jurisdicción Contencioso"), [(1, 5), (18, 30), (45, 46)])],
    },
    "bloque_01/tema_12": {
        "titulo": "La protección de datos personales y su régimen jurídico: principios, derechos y obligaciones.",
        "propias": [], "fuentes": [f(("BOE-A-2018-16673", "Ley Orgánica 3/2018", "Protección de Datos"))],
    },
    "bloque_01/tema_13": {
        "titulo": "El personal funcionario al servicio de las Administraciones públicas: concepto y clases. Régimen jurídico. El Registro Central de Personal. Programación de efectivos y Oferta de Empleo Público. Selección. Provisión de puestos de trabajo. Situaciones administrativas de los funcionarios.",
        "propias": [],
        "fuentes": [f(TREBEP, [(1, 13), (55, 92)]),
                    f(("BOE-A-1995-8729", "Real Decreto 364/1995", "364/1995")),
                    f(("BOE-A-1995-8730", "Real Decreto 365/1995", "365/1995")),
                    f(("BOE-A-2000-1007", "Real Decreto 2073/1999", "Registro Central de Personal"), desde="^REGLAMENTO$")],
    },
    "bloque_01/tema_14": {
        "titulo": "Derechos y deberes de los funcionarios. La carrera administrativa. Promoción interna. El sistema de retribuciones e indemnizaciones. Régimen disciplinario. El régimen de la Seguridad Social de los funcionarios.",
        "propias": [],
        "fuentes": [f(TREBEP, [(14, 30), (47, 54), (93, 98)]),
                    f(("BOE-A-2002-10337", "Real Decreto 462/2002", "indemnizaciones")),
                    f(("BOE-A-1986-1216", "Real Decreto 33/1986", "Régimen Disciplinario")),
                    f(("BOE-A-2000-12140", "Real Decreto Legislativo 4/2000", "Seguridad Social de los Funcionarios"))],
    },
    "bloque_01/tema_15": {
        "titulo": "El presupuesto del Estado en España. Contenido, elaboración y estructura. Fases del ciclo presupuestario.",
        "propias": [],
        "fuentes": [f(CE, [134]), f(("BOE-A-2003-21614", "Ley 47/2003", "General Presupuestaria"), [(1, 81)])],
    },
    "bloque_01/tema_16": {
        "titulo": "Políticas de igualdad y contra la violencia de género. Políticas de igualdad de trato y no discriminación de las personas LGTBI. Discapacidad y dependencia: régimen jurídico.",
        "propias": [],
        "fuentes": [f(("BOE-A-2007-6115", "Ley Orgánica 3/2007", "igualdad efectiva")),
                    f(("BOE-A-2004-21760", "Ley Orgánica 1/2004", "Violencia de Género")),
                    f(("BOE-A-2022-11589", "Ley 15/2022", "no discriminación")),
                    f(("BOE-A-2023-5366", "Ley 4/2023", "personas trans")),
                    f(("BOE-A-2013-12632", "RDLeg 1/2013 (discapacidad)", "discapacidad")),
                    f(("BOE-A-2006-21990", "Ley 39/2006", "Autonomía Personal"))],
    },
}
