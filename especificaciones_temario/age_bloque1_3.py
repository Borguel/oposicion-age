"""Administrativo (AGE), bloques I-III: contenido OFICIAL del BOE (texto consolidado) + fichas propias
y copias de fichas oficiales ya cargadas en otros temas. Sustituye al material de manual sin licencia.
Enunciados: Anexo III de BOE-A-2026-24839."""
from especificaciones_temario import aux_bloque1 as A
from especificaciones_temario import aux_bloque2 as A2
from especificaciones_temario import contenido_age as propio_age
from especificaciones_temario import contenido_aux_bloque1 as propio_aux1
from especificaciones_temario import contenido_aux_bloque2 as propio_aux2
from especificaciones_temario.aux_bloque1 import CE, LPAC, LRJSP, f
from especificaciones_temario.titulos_age import TITULOS

COLECCION = "Temario AGE"

LBRL = ("BOE-A-1985-5392", "Ley 7/1985", "Régimen Local")
CC = ("BOE-A-1889-4763", "Código Civil", "Código Civil")
LGOB = ("BOE-A-1997-25336", "Ley 50/1997", "Gobierno")
LO3_2018 = ("BOE-A-2018-16673", "Ley Orgánica 3/2018", "Protección de Datos")
LCSP = ("BOE-A-2017-12902", "Ley 9/2017 (contratos del sector público)", "Contratos del Sector Público")

# Fuentes comunes con Auxiliar (mismo enunciado oficial)
aux = {k: v["fuentes"] for k, v in A.TEMAS.items()}

TEMAS = {
    "bloque_01/tema_01": {
        "titulo": TITULOS["bloque_01/tema_01"], "propias": [],
        "fuentes": [f(CE, [(1, 55), (159, 169)]),
                    f(("BOE-A-1979-23709", "Ley Orgánica 2/1979", "Tribunal Constitucional"), [(1, 26)]),
                    f(("BOE-A-1981-10325", "Ley Orgánica 3/1981", "Defensor del Pueblo"))],
    },
    "bloque_01/tema_02": {
        "titulo": TITULOS["bloque_01/tema_02"], "propias": propio_age.B1_T2_CORONA,
        "fuentes": [f(CE, [(56, 65), 91, 99, 100])],
    },
    "bloque_01/tema_03": {
        "titulo": TITULOS["bloque_01/tema_03"], "propias": [],
        "fuentes": [f(CE, [(66, 96)]),
                    f(("BOE-A-1982-5196", "Reglamento del Congreso de los Diputados", "Congreso de los Diputados"), [(1, 107)]),
                    f(("BOE-A-1994-10830", "Reglamento del Senado", "Reglamento del Senado"), [(1, 103)])],
    },
    "bloque_01/tema_04": {"titulo": TITULOS["bloque_01/tema_04"], "propias": [], "fuentes": aux["bloque_01/tema_04"]},
    "bloque_01/tema_05": {"titulo": TITULOS["bloque_01/tema_05"], "propias": [], "fuentes": aux["bloque_01/tema_05"]},
    "bloque_01/tema_06": {"titulo": TITULOS["bloque_01/tema_06"], "propias": propio_aux1.T6, "fuentes": aux["bloque_01/tema_06"]},
    "bloque_01/tema_07": {"titulo": TITULOS["bloque_01/tema_07"], "propias": [], "fuentes": aux["bloque_01/tema_07"]},
    "bloque_01/tema_08": {"titulo": TITULOS["bloque_01/tema_08"], "propias": [], "fuentes": aux["bloque_01/tema_08"]},
    "bloque_01/tema_09": {"titulo": TITULOS["bloque_01/tema_09"], "propias": [], "fuentes": [f(CE, [(137, 158)])]},
    "bloque_01/tema_10": {"titulo": TITULOS["bloque_01/tema_10"], "propias": [],
                          "fuentes": [f(CE, [(140, 142)]), f(LBRL, [(1, 45)])]},
    "bloque_01/tema_11": {
        "titulo": TITULOS["bloque_01/tema_11"], "propias": propio_age.B1_T11_EFECTOS,
        "copias": [{"coleccion": "Temario GACE", "bloque": "bloque_02", "tema": "tema_02", "prefijo_id": "sub_div_", "minimo": 8},
                   {"coleccion": "Temario GACE", "bloque": "bloque_02", "tema": "tema_03", "articulos": [14, 19, 223, 251, 259, 267], "minimo": 6}],
        "fuentes": [f(CE, [(93, 96)])],
    },
    # ---------------- Bloque II
    "bloque_02/tema_01": {
        "titulo": TITULOS["bloque_02/tema_01"], "propias": propio_aux2.T1 + propio_aux2.T2,
        "fuentes": A2.TEMAS["bloque_02/tema_01"]["fuentes"] + A2.TEMAS["bloque_02/tema_02"]["fuentes"],
    },
    "bloque_02/tema_02": {"titulo": TITULOS["bloque_02/tema_02"], "propias": propio_aux2.T3, "fuentes": A2.TEMAS["bloque_02/tema_03"]["fuentes"]},
    "bloque_02/tema_03": {"titulo": TITULOS["bloque_02/tema_03"], "propias": propio_aux2.T4, "fuentes": A2.TEMAS["bloque_02/tema_04"]["fuentes"]},
    "bloque_02/tema_04": {
        "titulo": TITULOS["bloque_02/tema_04"], "propias": [],
        "copias": [{"coleccion": "Temario GACE", "bloque": "bloque_03", "tema": "tema_08",
                    "titulo_contiene": "2016/679", "articulos": [4, 5, 6, 7, 8, 9, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21, 22, 23,
                                                                   24, 25, 26, 28, 30, 32, 33, 34, 35, 37, 38, 39, 51, 52, 55, 56, 57, 58],
                    "minimo": 10}],
        "fuentes": [f(LO3_2018)],
    },
    # ---------------- Bloque III
    "bloque_03/tema_01": {
        "titulo": TITULOS["bloque_03/tema_01"], "propias": [],
        "fuentes": [f(CE, [9, (81, 92), 97, 103]), f(CC, [(1, 4)]), f(LPAC, [37, (127, 133)]), f(LGOB, [(22, 28)])],
    },
    "bloque_03/tema_02": {"titulo": TITULOS["bloque_03/tema_02"], "propias": [], "fuentes": [f(LPAC, [(34, 52)])]},
    "bloque_03/tema_03": {"titulo": TITULOS["bloque_03/tema_03"], "propias": [], "fuentes": aux["bloque_01/tema_11"]},
    "bloque_03/tema_04": {"titulo": TITULOS["bloque_03/tema_04"], "propias": [], "fuentes": [f(LCSP, [(1, 315)])]},
    "bloque_03/tema_05": {
        "titulo": TITULOS["bloque_03/tema_05"], "propias": propio_age.B3_T5_PROPIAS,
        "fuentes": [f(("BOE-A-2003-20977", "Ley 38/2003", "General de Subvenciones")), f(LBRL, [(84, 88)]), f(CE, [128])],
    },
    "bloque_03/tema_06": {
        "titulo": TITULOS["bloque_03/tema_06"], "propias": [],
        "fuentes": [f(CE, [106]), f(LRJSP, [(32, 37)]), f(LPAC, [61, 67, 81, 91, 92])],
    },
    "bloque_03/tema_07": {"titulo": TITULOS["bloque_03/tema_07"], "propias": [], "fuentes": aux["bloque_01/tema_16"]},
}
