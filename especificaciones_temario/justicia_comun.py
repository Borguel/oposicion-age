"""Cuerpos Generales de la Administración de Justicia (turno libre): temario OFICIAL a partir del texto
consolidado del BOE, con los temas del Anexo VI de la Orden PJC/1549/2025 (BOE 30-12-2025).

Cada tema del programa se asocia a un «tópico» (norma/artículos que lo desarrollan); los tres cuerpos
comparten tópicos porque el programa es en gran parte común. Los rangos de artículos salen de la
estructura real de cada norma (herramienta `estructura_norma_boe.py`)."""
import json
import os

from especificaciones_temario import contenido_justicia_documentos as docs
from especificaciones_temario.aux_bloque1 import CE, f

_AQUI = os.path.dirname(os.path.abspath(__file__))
PROGRAMA = json.load(open(os.path.join(_AQUI, "programa_justicia.json"), encoding="utf-8"))

LOPJ = ("BOE-A-1985-12666", "Ley Orgánica 6/1985", "Poder Judicial")
LO1_2025 = ("BOE-A-2025-76", "Ley Orgánica 1/2025", "eficiencia del Servicio Público de Justicia")
L18_2011 = ("BOE-A-2011-11605", "Ley 18/2011", "tecnologías de la información")
EOMF = ("BOE-A-1982-837", "Ley 50/1981", "Ministerio Fiscal")
RD1608 = ("BOE-A-2006-839", "Real Decreto 1608/2005", "Secretarios Judiciales")
RD1451 = ("BOE-A-2005-21264", "Real Decreto 1451/2005", "Ingreso, Provisión")
TREBEP = ("BOE-A-2015-11719", "RDLeg 5/2015 (EBEP)", "Empleado Público")
LOLS = ("BOE-A-1985-16660", "Ley Orgánica 11/1985", "Libertad Sindical")
LPRL = ("BOE-A-1995-24292", "Ley 31/1995", "Prevención de Riesgos Laborales")
LEC = ("BOE-A-2000-323", "Ley 1/2000", "Enjuiciamiento Civil")
LECRIM = ("BOE-A-1882-6036", "Ley de Enjuiciamiento Criminal", "Enjuiciamiento Criminal")
LJCA = ("BOE-A-1998-16718", "Ley 29/1998", "Jurisdicción Contencioso")
LRJS = ("BOE-A-2011-15936", "Ley 36/2011", "jurisdicción social")
LRC = ("BOE-A-2011-12628", "Ley 20/2011", "Registro Civil")
LJV = ("BOE-A-2015-7391", "Ley 15/2015", "Jurisdicción Voluntaria")
CONC = ("BOE-A-2020-4859", "RDLeg 1/2020", "Concursal")
JURADO = ("BOE-A-1995-12095", "Ley Orgánica 5/1995", "Tribunal del Jurado")
MENORES = ("BOE-A-2000-641", "Ley Orgánica 5/2000", "responsabilidad penal de los menores")
LOGP = ("BOE-A-1979-23708", "Ley Orgánica 1/1979", "Penitenciaria")
DEFENSA = ("BOE-A-2024-23630", "Ley Orgánica 5/2024", "Derecho de Defensa")
JGRATUITA = ("BOE-A-1996-750", "Ley 1/1996", "Asistencia Jurídica Gratuita")
LO1_2004 = ("BOE-A-2004-21760", "Ley Orgánica 1/2004", "Violencia de Género")
LO3_2007 = ("BOE-A-2007-6115", "Ley Orgánica 3/2007", "igualdad efectiva")
L15_2022 = ("BOE-A-2022-11589", "Ley 15/2022", "no discriminación")
L4_2023 = ("BOE-A-2023-5366", "Ley 4/2023", "personas trans")
LBRL_ = ("BOE-A-1985-5392", "Ley 7/1985", "Régimen Local")
LRJSP_ = ("BOE-A-2015-10566", "Ley 40/2015", "40/2015")
LGOB = ("BOE-A-1997-25336", "Ley 50/1997", "Gobierno")
LO2_1979 = ("BOE-A-1979-23709", "Ley Orgánica 2/1979", "Tribunal Constitucional")
RD1708 = ("BOE-A-2011-18541", "Real Decreto 1708/2011", "1708/2011")
LPH = ("BOE-A-1985-12534", "Ley 16/1985", "16/1985")
REGLAMENTO_1_2005 = ("BOE-A-2005-15939", "Reglamento 1/2005 (CGPJ)", "aspectos accesorios")
RD1065 = ("BOE-A-2015-12999", "Real Decreto 1065/2015 (LexNET)", "LexNET")
RD937 = ("BOE-A-2003-15237", "Real Decreto 937/2003", "archivos judiciales")

# Normas añadidas al revisar el programa oficial frente a lo que preguntan los exámenes (ids verificados en la API del BOE).
L4_2015 = ("BOE-A-2015-4606", "Ley 4/2015", "Estatuto de la víctima del delito")
L5_2012 = ("BOE-A-2012-9112", "Ley 5/2012", "mediación")
L9_1987 = ("BOE-A-1987-14115", "Ley 9/1987", "Representación")
L29_2015 = ("BOE-A-2015-8564", "Ley 29/2015", "cooperación jurídica internacional")
L10_2012 = ("BOE-A-2012-14301", "Ley 10/2012", "tasas")
RD467 = ("BOE-A-2006-8345", "Real Decreto 467/2006", "depósitos y consignaciones")
RD253 = ("BOE-A-2024-4865", "Real Decreto 253/2024", "estructura orgánica básica")
LO8_2021 = ("BOE-A-2021-9347", "Ley Orgánica 8/2021", "infancia")
RD1774 = ("BOE-A-2004-15601", "Real Decreto 1774/2004", "5/2000")
RD796 = ("BOE-A-2005-12703", "Real Decreto 796/2005", "régimen disciplinario")
L6_2020 = ("BOE-A-2020-14046", "Ley 6/2020", "confianza")
LO3_2018 = ("BOE-A-2018-16673", "Ley Orgánica 3/2018", "Protección de Datos")
L52_1997 = ("BOE-A-1997-25338", "Ley 52/1997", "Asistencia Jurídica al Estado")
RD996 = ("BOE-A-2003-15799", "Real Decreto 996/2003", "asistencia jurídica gratuita")

# Lote 2 de documentos oficiales (13-12-2026): normas que SÍ están en la API consolidada del BOE.
RES_JORNADA_JUSTICIA = ("BOE-A-2026-19524", "Resolución de 15-09-2026 (jornada en Justicia)", "Resolución de 15 de septiembre de 2026")
RES_JORNADA_1996 = ("BOE-A-1996-28064", "Resolución de 5-12-1996 (jornada, horarios y guardias)", "Resolución de 5 de diciembre de 1996")
RES_JORNADA_AGE = ("BOE-A-2026-8287", "Resolución de 14-04-2026 (jornada AGE)", "Resolución de 14 de abril de 2026")
RDL17_1977 = ("BOE-A-1977-6061", "Real Decreto-ley 17/1977", "relaciones de trabajo")
RLRC = ("BOE-A-1958-18486", "Reglamento del Registro Civil (Decreto de 14-11-1958)", "Reglamento de la Ley del Registro Civil")
INS_RC_2021 = ("BOE-A-2021-15391", "Instrucción DGSJFP 16-09-2021 (Registro Civil electrónico)", "Instrucción de 16 de septiembre de 2021")
INS_MATRIMONIO_NOTARIOS = ("BOE-A-2021-9326", "Instrucción DGSJFP 3-06-2021 (matrimonio ante notario)", "Instrucción de 3 de junio de 2021")
INS_MINISTERIO_FISCAL = ("BOE-A-2021-12124", "Instrucción DGSJFP 9-07-2021 (Ministerio Fiscal)", "Instrucción de 9 de julio de 2021")
INS_OPCION_NACIONALIDAD = ("BOE-A-2022-17470", "Instrucción DGSJFP 25-10-2022 (opción a la nacionalidad)", "Instrucción de 25 de octubre de 2022")
INS_SIN_VIDA = ("BOE-A-2023-18146", "Instrucción DGSJFP 31-07-2023 (nacidos sin vida)", "Instrucción de 31 de julio de 2023")
INS_TRASLADO = ("BOE-A-2025-15712", "Instrucción DGSJFP 23-07-2025 (traslado de inscripciones)", "Instrucción de 23 de julio de 2025")
INS_CONSULARES = ("BOE-A-2026-1640", "Instrucción DGSJFP 9-01-2026 (oficinas consulares)", "Instrucción de 9 de enero de 2026")

# Fuentes de cada tópico: lista de f(...) y, si procede, copias de fichas oficiales ya cargadas.
_UE_COPIAS = [
    {"coleccion": "Temario GACE", "bloque": "bloque_02", "tema": "tema_02", "prefijo_id": "sub_div_", "minimo": 8},
    {"coleccion": "Temario GACE", "bloque": "bloque_02", "tema": "tema_03",
     "articulos": [14, 19, 223, 251, 259, 267, 285], "minimo": 6},
]


def _ofimatica(tema_age):
    return {"copias": [{"coleccion": "Temario AGE", "bloque": "bloque_06", "tema": tema_age, "prefijo_id": "sub_",
                        "titulo_excluye": "Asistentes de IA", "minimo": 3}], "fuentes": []}


TOPICOS = {
    "CE": {"fuentes": [f(CE, [(1, 169)]), f(LO2_1979, [(1, 26)])]},
    "IGUALDAD": {"fuentes": [f(LO3_2007), f(LO1_2004), f(L15_2022), f(L4_2023)]},
    "GOBIERNO": {"fuentes": [f(CE, [(97, 116)]), f(LGOB), f(LRJSP_, [(54, 80)]), f(RD253)]},
    "TERRITORIAL": {"fuentes": [f(CE, [(137, 158)]), f(LBRL_, [(1, 45)])]},
    "UE": {"fuentes": [], "copias": _UE_COPIAS},
    "PJ": {"fuentes": [f(CE, [(117, 127)]), f(LOPJ, [(1, 20), (104, 148), (298, 323), (378, 404), (541, 550), (558, 584)]), f(EOMF)]},
    "TRIB_SUP": {"fuentes": [f(LOPJ, [(53, 83)])]},
    "TRIB_INST": {"fuentes": [f(LOPJ, [(26, 37), (84, 98)])]},
    # En Tramitación y Auxilio el tema 8 incluye también la Justicia de Paz (programa oficial).
    "TRIB_INST_PAZ": {"fuentes": [f(LOPJ, [(26, 37), (84, 103)])], "propias": docs.REGLAMENTO_JUECES_DE_PAZ},
    "JUSTICIA_PAZ": {"fuentes": [f(LOPJ, [(99, 103), (434, 439)])], "propias": docs.REGLAMENTO_JUECES_DE_PAZ},
    "CARTA": {"fuentes": [f(LOPJ, [(229, 236)]), f(JGRATUITA), f(RD996)], "propias": docs.CARTA_DERECHOS},
    # Gestión T10 y Tramitación T9 incluyen además «El plan de Transparencia Judicial» (Auxilio no).
    "CARTA_PLAN": {"fuentes": [f(LOPJ, [(229, 236)]), f(JGRATUITA), f(RD996)],
                   "propias": docs.CARTA_DERECHOS + docs.PLAN_TRANSPARENCIA_JUDICIAL},
    "OFICINA": {"fuentes": [f(LOPJ, [(435, 453)]), f(LO1_2025, [(14, 24)]), f(L18_2011), f(RD1065), f(L6_2020),
                            f(LO3_2018, [(1, 34)])],
                "propias": docs.INSTRUCCIONES_CGPJ_INFORMATICA},
    "LAJ": {"fuentes": [f(LOPJ, [(440, 469)]), f(RD1608)]},
    "CUERPOS": {"fuentes": [f(LOPJ, [(470, 540)])]},
    "CUERPOS_I": {"fuentes": [f(LOPJ, [(470, 540)]), f(RD1451), f(RES_JORNADA_JUSTICIA), f(RES_JORNADA_1996),
                              f(RES_JORNADA_AGE), f(TREBEP, [(47, 50)])]},
    "CUERPOS_II": {"fuentes": [f(LOPJ, [(470, 540)]), f(RD1451), f(RD796), f(TREBEP, [(85, 92), (93, 98)])]},
    "SINDICAL": {"fuentes": [f(CE, [28, 37]), f(LOLS), f(L9_1987), f(TREBEP, [(31, 46)]), f(LPRL), f(RDL17_1977)]},
    "PARTES": {"fuentes": [f(LEC, [(5, 22)])]},
    "REPRESENTACION": {"fuentes": [f(LEC, [(10, 11), (23, 35)]), f(DEFENSA), f(JGRATUITA), f(RD996), f(L52_1997)]},
    "JURISDICCION": {"fuentes": [f(LEC, [(36, 128)])]},
    "ACTOS": {"fuentes": [f(LEC, [(129, 148), (225, 231), (236, 240)]), f(REGLAMENTO_1_2005)]},
    "RESOLUCIONES": {"fuentes": [f(LEC, [(178, 224), (225, 235), (236, 240)]), f(LECRIM, [(141, 165)]),
                                 f(LOPJ, [(237, 261)])]},
    "COM_TRIBUNALES": {"fuentes": [f(LEC, [(169, 177)]), f(LECRIM, [(183, 196)]), f(LOPJ, [(270, 278)]), f(L29_2015)]},
    "COM_PARTES": {"fuentes": [f(LEC, [(149, 168)]), f(LECRIM, [(166, 182)]), f(RD1065)]},
    "ARCHIVO": {"fuentes": [f(RD937), f(RD1708), f(LPH, desde="^TITULO VII$", hasta="^TITULO VIII$"), f(LEC, [(145, 148)])]},
    "DECL_PRELIM": {"fuentes": [f(LEC, [(248, 263), (293, 298)]), f(LO1_2025, [(1, 13)]), f(L5_2012)]},
    "ORDINARIO": {"fuentes": [f(LEC, [(248, 255), (264, 292), (387, 393), (399, 436)])]},
    "VERBAL": {"fuentes": [f(LEC, [(248, 255), (437, 447)])]},
    "DIVISION": {"fuentes": [f(LEC, [(782, 811)])]},
    "MONITORIO": {"fuentes": [f(LEC, [(812, 827)])], "propias": docs.REGLAMENTO_CE_1896_2006},
    "MATRIMONIALES": {"fuentes": [f(LEC, [(748, 781)])]},
    "JV": {"fuentes": [f(LJV)]},
    "RECURSOS": {"fuentes": [f(LEC, [(448, 476), (494, 495)])]},
    "CASACION": {"fuentes": [f(LEC, [(477, 493), (496, 516)])]},
    "EJEC": {"fuentes": [f(LEC, [(517, 570)])],
             "propias": docs.REGLAMENTO_CE_805_2004 + docs.REGLAMENTO_UE_1215_2012},
    "EJEC_DIN": {"fuentes": [f(LEC, [(571, 633)])]},
    "APREMIO": {"fuentes": [f(LEC, [(634, 698)])]},
    "EJEC_NO_DIN": {"fuentes": [f(LEC, [(699, 720)])]},
    "CAUTELARES": {"fuentes": [f(LEC, [(721, 747)])]},
    "COSTAS": {"fuentes": [f(LEC, [(241, 247), (394, 398)]), f(L10_2012), f(RD467), f(JGRATUITA), f(RD996)]},
    "RC_GENERAL": {"fuentes": [f(LRC, [(1, 29)]), f(RLRC, [(1, 79)]), f(INS_RC_2021), f(INS_MINISTERIO_FISCAL), f(INS_CONSULARES)]},
    "RC_ASIENTOS": {"fuentes": [f(LRC, [(30, 79)]), f(RLRC, [(80, 369)]), f(INS_MATRIMONIO_NOTARIOS), f(INS_OPCION_NACIONALIDAD),
                                f(INS_SIN_VIDA), f(INS_TRASLADO)]},
    "RC_PUBLICIDAD": {"fuentes": [f(LRC, [(80, 100)]), f(RLRC, [(17, 40)])]},
    "RC_TODO": {"fuentes": [f(LRC), f(RLRC), f(INS_RC_2021), f(INS_MATRIMONIO_NOTARIOS), f(INS_MINISTERIO_FISCAL),
                             f(INS_OPCION_NACIONALIDAD), f(INS_SIN_VIDA), f(INS_TRASLADO), f(INS_CONSULARES)]},
    "PENAL_SISTEMA": {"fuentes": [f(LECRIM, [(1, 99)]), f(L4_2015)]},
    "PENAL_PARTES": {"fuentes": [f(LECRIM, [(100, 128), (259, 281)]), f(L4_2015), f(JGRATUITA), f(RD996)]},
    "PENAL_SUMARIO": {"fuentes": [f(LECRIM, [(282, 485)])]},
    "PENAL_CAUTELARES": {"fuentes": [f(LECRIM, [(486, 621)])]},
    "PENAL_INTERMEDIO": {"fuentes": [f(LECRIM, [(622, 679)])]},
    "PENAL_JUICIO": {"fuentes": [f(LECRIM, [(649, 749)])]},
    "PENAL_ABREVIADO": {"fuentes": [f(LECRIM, [(757, 794)])]},
    "PENAL_RAPIDO": {"fuentes": [f(LECRIM, [(795, 803)])]},
    "JURADO": {"fuentes": [f(JURADO)]},
    "VIOLENCIA_MUJER": {"fuentes": [f(LOPJ, [87]), f(LO1_2004, [(43, 72)]), f(LO8_2021)]},
    "MENORES": {"fuentes": [f(MENORES), f(RD1774)]},
    "PENAL_LEVES": {"fuentes": [f(LECRIM, [(962, 977), (983, 999)])]},
    "PENAL_RECURSOS": {"fuentes": [f(LECRIM, [(211, 238), (846, 934), (947, 954)])]},
    "PENAL_EJECUCION": {"fuentes": [f(LECRIM, [(239, 246), (983, 999)]), f(LOGP, [(76, 77)])]},
    "CA_ORGANIZACION": {"fuentes": [f(LJCA, [(1, 17)])]},
    "CA_PARTES": {"fuentes": [f(LJCA, [(18, 42)])]},
    "CA_INTERPOSICION": {"fuentes": [f(LJCA, [(43, 51)])]},
    "CA_DEMANDA": {"fuentes": [f(LJCA, [(52, 77)])]},
    "CA_ABREVIADO": {"fuentes": [f(LJCA, [78])]},
    "CA_RECURSOS": {"fuentes": [f(LJCA, [(79, 102)])]},
    "CA_ESPECIALES": {"fuentes": [f(LJCA, [(114, 127)])]},
    "CA_COMUNES": {"fuentes": [f(LJCA, [(103, 113), (128, 139)])]},
    "CA_TODO": {"fuentes": [f(LJCA)]},
    "LAB_GENERAL": {"fuentes": [f(LRJS, [(1, 62)]), f(JGRATUITA)]},
    "LAB_ORDINARIO": {"fuentes": [f(LRJS, [(63, 102), (189, 228)])]},
    "LAB_ESPECIALES": {"fuentes": [f(LRJS, [(103, 188)])]},
    "LAB_BASICO": {"fuentes": [f(LRJS)]},
    "CONCURSO": {"fuentes": [f(CONC)]},
    "MASC_DECLARATIVOS": {"fuentes": [f(LO1_2025, [(1, 13)]), f(L5_2012), f(LEC, [(248, 298), (399, 447), (748, 827)]), f(LJV)]},
    "EJEC_BASICO": {"fuentes": [f(LEC, [(517, 747)])]},
    "ESPECIALES_CIVIL": {"fuentes": [f(LEC, [(748, 827)])]},
    "PENAL_PROCEDIMIENTOS": {"fuentes": [f(LECRIM, [(259, 803)]), f(JURADO), f(L4_2015)]},
    "PENAL_LEVES_EJEC": {"fuentes": [f(LECRIM, [(239, 246), (615, 621), (795, 803), (962, 977), (983, 999)])]},
    "RECURSOS_CIVIL": {"fuentes": [f(LEC, [(448, 516)]), f(LECRIM, [(211, 238), (846, 934), (947, 954)])]},
    "OFI_1": _ofimatica("tema_01"),
    "OFI_2": _ofimatica("tema_02"),
    "OFI_3": _ofimatica("tema_03"),
    "OFI_4": _ofimatica("tema_04"),
    "OFI_7": _ofimatica("tema_07"),
    "OFI_8": _ofimatica("tema_08"),
}

# Tópico de cada tema (numeración oficial) y bloques (agrupación de la plataforma) de cada cuerpo.
GESTION = ["CE", "IGUALDAD", "GOBIERNO", "TERRITORIAL", "UE", "PJ", "TRIB_SUP", "TRIB_INST", "JUSTICIA_PAZ", "CARTA_PLAN",
           "OFICINA", "LAJ", "CUERPOS", "CUERPOS_I", "CUERPOS_II", "SINDICAL",
           "PARTES", "REPRESENTACION", "JURISDICCION", "ACTOS", "RESOLUCIONES", "COM_TRIBUNALES", "COM_PARTES", "ARCHIVO",
           "DECL_PRELIM", "ORDINARIO", "VERBAL", "DIVISION", "MONITORIO", "MATRIMONIALES", "JV", "RECURSOS", "CASACION",
           "EJEC", "EJEC_DIN", "APREMIO", "EJEC_NO_DIN", "CAUTELARES", "COSTAS",
           "RC_GENERAL", "RC_ASIENTOS", "RC_PUBLICIDAD",
           "PENAL_SISTEMA", "PENAL_PARTES", "PENAL_SUMARIO", "PENAL_CAUTELARES", "PENAL_INTERMEDIO", "PENAL_JUICIO",
           "PENAL_ABREVIADO", "PENAL_RAPIDO", "JURADO", "VIOLENCIA_MUJER", "MENORES", "PENAL_LEVES", "PENAL_RECURSOS",
           "PENAL_EJECUCION",
           "CA_ORGANIZACION", "CA_PARTES", "CA_INTERPOSICION", "CA_DEMANDA", "CA_ABREVIADO", "CA_RECURSOS", "CA_ESPECIALES",
           "CA_COMUNES", "LAB_GENERAL", "LAB_ORDINARIO", "LAB_ESPECIALES", "CONCURSO"]
BLOQUES_GESTION = [("Organización del Estado", 1, 5),
                   ("Organización y funcionamiento de la Administración de Justicia", 6, 24),
                   ("Derecho procesal", 25, 68)]

TRAMITACION = ["CE", "IGUALDAD", "GOBIERNO", "TERRITORIAL", "UE", "PJ", "TRIB_SUP", "TRIB_INST_PAZ", "CARTA_PLAN", "OFICINA", "LAJ",
               "CUERPOS", "CUERPOS_I", "CUERPOS_II", "SINDICAL",
               "MASC_DECLARATIVOS", "EJEC_BASICO", "ESPECIALES_CIVIL", "JV", "PENAL_PROCEDIMIENTOS", "PENAL_LEVES_EJEC",
               "CA_TODO", "LAB_BASICO", "RECURSOS_CIVIL",
               "ACTOS", "RESOLUCIONES", "COM_TRIBUNALES", "COM_PARTES", "RC_GENERAL", "RC_ASIENTOS", "ARCHIVO",
               "OFI_1", "OFI_2", "OFI_3", "OFI_4", "OFI_7", "OFI_8"]
BLOQUES_TRAMITACION = [("Organización del Estado y de la Administración de Justicia", 1, 15),
                       ("Derecho procesal", 16, 31), ("Ofimática", 32, 37)]

AUXILIO = ["CE", "IGUALDAD", "GOBIERNO", "TERRITORIAL", "UE", "PJ", "TRIB_SUP", "TRIB_INST_PAZ", "CARTA", "OFICINA", "LAJ",
           "CUERPOS", "CUERPOS_I", "CUERPOS_II", "SINDICAL",
           "MASC_DECLARATIVOS", "EJEC_BASICO", "PENAL_PROCEDIMIENTOS", "CA_TODO", "LAB_BASICO",
           "ACTOS", "RESOLUCIONES", "COM_TRIBUNALES", "COM_PARTES", "RC_TODO", "ARCHIVO"]
BLOQUES_AUXILIO = [("Organización del Estado y de la Administración de Justicia", 1, 15), ("Derecho procesal", 16, 26)]


def construir(clave, lista, bloques, coleccion):
    """(TEMAS, BLOQUES) de un cuerpo. `clave`: GESTION|TRAMITACION|AUXILIO (programa oficial)."""
    enunciados = PROGRAMA[clave]
    if len(enunciados) != len(lista):
        raise ValueError(f"{clave}: {len(enunciados)} temas en el programa y {len(lista)} en la lista de tópicos")
    temas, bl = {}, {}
    for b, (titulo, ini, fin) in enumerate(bloques, 1):
        bl[f"bloque_{b:02d}"] = titulo
        for n in range(ini, fin + 1):
            top = TOPICOS[lista[n - 1]]
            temas[f"bloque_{b:02d}/tema_{n - ini + 1:02d}"] = {
                "titulo": enunciados[n - 1], "propias": top.get("propias", []),
                "fuentes": top["fuentes"], "copias": top.get("copias", []),
            }
    if sum(fin - ini + 1 for _, ini, fin in bloques) != len(enunciados):
        raise ValueError(f"{clave}: los bloques no cubren todos los temas del programa")
    return temas, bl
