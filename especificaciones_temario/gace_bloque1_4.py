"""GACE, bloques I y IV: se sustituyen los temas con poco contenido o mal repartidos por texto OFICIAL
del BOE (mismas selecciones que Administrativo cuando el enunciado coincide). Los temas no listados
aquí se mantienen. Enunciados: Anexo VII de BOE-A-2026-24839."""
from especificaciones_temario import contenido_age as propio_age
from especificaciones_temario import contenido_gace as propio
from especificaciones_temario.aux_bloque1 import CE, LPAC, LRJSP, f
from especificaciones_temario.titulos_gace import TITULOS

COLECCION = "Temario GACE"

CC = ("BOE-A-1889-4763", "Código Civil", "Código Civil")
LGOB = ("BOE-A-1997-25336", "Ley 50/1997", "Gobierno")
LCSP = ("BOE-A-2017-12902", "Ley 9/2017 (contratos del sector público)", "Contratos del Sector Público")
LBRL = ("BOE-A-1985-5392", "Ley 7/1985", "Régimen Local")

TEMAS = {
    "bloque_01/tema_01": {
        "titulo": TITULOS["bloque_01/tema_01"], "propias": propio.B1_T1_ESTRUCTURA,
        "fuentes": [f(CE, [(1, 9), (166, 169)])],
    },
    "bloque_01/tema_04": {
        "titulo": TITULOS["bloque_01/tema_04"], "propias": propio_age.B1_T2_CORONA,
        "fuentes": [f(CE, [(56, 65), 91, 99, 100])],
    },
    "bloque_01/tema_05": {
        "titulo": TITULOS["bloque_01/tema_05"], "propias": [],
        "fuentes": [f(CE, [(66, 96)]),
                    f(("BOE-A-1982-5196", "Reglamento del Congreso de los Diputados", "Congreso de los Diputados"), [(1, 107)]),
                    f(("BOE-A-1994-10830", "Reglamento del Senado", "Reglamento del Senado"), [(1, 103)])],
    },
    "bloque_04/tema_01": {
        "titulo": TITULOS["bloque_04/tema_01"], "propias": [],
        "fuentes": [f(CE, [9, (81, 92)]), f(CC, [(1, 4)]), f(LPAC, [37])],
    },
    "bloque_04/tema_02": {
        "titulo": TITULOS["bloque_04/tema_02"], "propias": [],
        "fuentes": [f(CE, [(93, 97), 103, 106]), f(CC, [(1, 4)]), f(LPAC, [(127, 133)]), f(LGOB, [(22, 28)])],
    },
    "bloque_04/tema_05": {
        "titulo": TITULOS["bloque_04/tema_05"], "propias": [], "fuentes": [f(LCSP, [(12, 27)])],
    },
    "bloque_04/tema_06": {
        "titulo": TITULOS["bloque_04/tema_06"], "propias": propio_age.B3_T5_PROPIAS,
        "fuentes": [f(("BOE-A-2003-20977", "Ley 38/2003", "General de Subvenciones")), f(LBRL, [(84, 88)]), f(CE, [128])],
    },
    "bloque_04/tema_10": {
        "titulo": TITULOS["bloque_04/tema_10"], "propias": [],
        "fuentes": [f(LPAC), f(LRJSP, [(1, 53)])],
    },
    "bloque_04/tema_11": {
        "titulo": TITULOS["bloque_04/tema_11"], "propias": [],
        "fuentes": [f(CE, [105]), f(LPAC, [(13, 14), (21, 24), (53, 54), (106, 126)])],
    },
}
