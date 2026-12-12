"""Auxiliar, bloque II (Actividad administrativa y ofimática), temas 1-4: contenido OFICIAL del
BOE (texto consolidado) + fichas de redacción propia donde no hay norma. Sustituye al material de
Persevera Oposiciones (sin licencia). Enunciados: Anexo I de BOE-A-2026-24839."""
from especificaciones_temario import contenido_aux_bloque2 as propio

COLECCION = "Temario Auxiliar"

LPAC = ("BOE-A-2015-10565", "Ley 39/2015", "39/2015")

TEMAS = {
    "bloque_02/tema_01": {
        "titulo": "Atención al público: acogida e información al ciudadano. Atención de personas con discapacidad.",
        "propias": propio.T1,
        "fuentes": [
            {"boe_id": LPAC[0], "norma": LPAC[1], "guarda_titulo": LPAC[2], "articulos": [12, 13]},
            {"boe_id": "BOE-A-2007-6239", "norma": "Real Decreto 366/2007", "guarda_titulo": "366/2007", "articulos": "todos"},
            {"boe_id": "BOE-A-2013-12632", "norma": "RDLeg 1/2013 (discapacidad)", "guarda_titulo": "discapacidad", "articulos": [(1, 2)]},
        ],
    },
    "bloque_02/tema_02": {
        "titulo": "Los servicios de información administrativa. Información general y particular al ciudadano. Iniciativas. Reclamaciones. Quejas. Peticiones.",
        "propias": propio.T2,
        "fuentes": [
            {"boe_id": "BOE-A-1996-4997", "norma": "Real Decreto 208/1996", "guarda_titulo": "208/1996", "articulos": "todos"},
            {"boe_id": "BOE-A-2001-21090", "norma": "Ley Orgánica 4/2001", "guarda_titulo": "4/2001", "articulos": "todos"},
            {"boe_id": "BOE-A-2005-14836", "norma": "Real Decreto 951/2005 (quejas y sugerencias)", "guarda_titulo": "951/2005", "desde": "^CAP[ÍI]TULO IV$", "hasta": "^CAP[ÍI]TULO V$"},
        ],
    },
    "bloque_02/tema_03": {
        "titulo": "Concepto de documento, registro y archivo. Funciones del registro y del archivo. Clases de archivo y criterios de ordenación.",
        "propias": propio.T3,
        "fuentes": [
            {"boe_id": LPAC[0], "norma": LPAC[1], "guarda_titulo": LPAC[2], "articulos": [16, 17, 26, 70]},
            {"boe_id": "BOE-A-1985-12534", "norma": "Ley 16/1985", "guarda_titulo": "16/1985", "desde": "^TITULO VII$", "hasta": "^TITULO VIII$"},
            {"boe_id": "BOE-A-2011-18541", "norma": "Real Decreto 1708/2011", "guarda_titulo": "1708/2011", "articulos": "todos"},
        ],
    },
    "bloque_02/tema_04": {
        "titulo": "Administración electrónica y servicios al ciudadano. La información administrativa. Análisis de principales páginas web de carácter público. Servicios telemáticos. Oficinas integradas de atención al ciudadano. Ventanilla única empresarial. El Punto de Acceso General de la Administración General del Estado.",
        "propias": propio.T4,
        "fuentes": [
            {"boe_id": LPAC[0], "norma": LPAC[1], "guarda_titulo": LPAC[2], "articulos": [(12, 14), 16]},
            {"boe_id": "BOE-A-2015-10566", "norma": "Ley 40/2015", "guarda_titulo": "40/2015", "articulos": [38, 39]},
            {"boe_id": "BOE-A-2014-10908", "norma": "Orden HAP/1949/2014", "guarda_titulo": "Punto de Acceso General", "articulos": "todos"},
            {"boe_id": "BOE-A-2021-5032", "norma": "Real Decreto 203/2021", "guarda_titulo": "203/2021", "articulos": [(5, 12)]},
            {"boe_id": "BOE-A-2009-18731", "norma": "Ley 17/2009", "guarda_titulo": "17/2009", "articulos": [(17, 18)]},
        ],
    },
}
