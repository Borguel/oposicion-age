"""Administrativo (AGE), bloque IV (Gestión de personal): contenido OFICIAL del BOE por tema.
Enunciados: Anexo III de BOE-A-2026-24839."""
from especificaciones_temario.aux_bloque1 import CE, TREBEP, f
from especificaciones_temario.titulos_age import TITULOS

COLECCION = "Temario AGE"

RD364 = ("BOE-A-1995-8729", "Real Decreto 364/1995", "364/1995")
RD365 = ("BOE-A-1995-8730", "Real Decreto 365/1995", "365/1995")
RCP = ("BOE-A-2000-1007", "Real Decreto 2073/1999", "Registro Central de Personal")
ET = ("BOE-A-2015-11430", "Estatuto de los Trabajadores", "Estatuto de los Trabajadores")
LGSS = ("BOE-A-2015-11724", "Ley General de la Seguridad Social", "Seguridad Social")

TEMAS = {
    "bloque_04/tema_01": {
        "titulo": TITULOS["bloque_04/tema_01"], "propias": [],
        "fuentes": [f(TREBEP, [(1, 13)]), f(RCP, desde="^REGLAMENTO$")],
    },
    "bloque_04/tema_02": {
        "titulo": TITULOS["bloque_04/tema_02"], "propias": [],
        "fuentes": [f(CE, [14, 23, 103]), f(TREBEP, [(55, 62), 70]), f(RD364)],
    },
    "bloque_04/tema_03": {
        "titulo": TITULOS["bloque_04/tema_03"], "propias": [],
        "fuentes": [f(TREBEP, [(8, 12), (55, 62)])],
    },
    "bloque_04/tema_04": {
        "titulo": TITULOS["bloque_04/tema_04"], "propias": [],
        "fuentes": [f(TREBEP, [(62, 68), (85, 92)]), f(RD365)],
    },
    "bloque_04/tema_05": {
        "titulo": TITULOS["bloque_04/tema_05"], "propias": [],
        "fuentes": [f(TREBEP, [(14, 20), (52, 54), (78, 84)]), f(RD364)],
    },
    "bloque_04/tema_06": {
        "titulo": TITULOS["bloque_04/tema_06"], "propias": [],
        "fuentes": [f(("BOE-A-1985-151", "Ley 53/1984", "Incompatibilidades")),
                    f(("BOE-A-1985-7820", "Real Decreto 598/1985", "incompatibilidades")),
                    f(("BOE-A-1986-1216", "Real Decreto 33/1986", "Régimen Disciplinario")),
                    f(TREBEP, [(93, 98)])],
    },
    "bloque_04/tema_07": {
        "titulo": TITULOS["bloque_04/tema_07"], "propias": [],
        "fuentes": [f(("BOE-A-2000-12140", "Real Decreto Legislativo 4/2000", "Seguridad Social de los Funcionarios")),
                    f(("BOE-A-2003-7527", "Real Decreto 375/2003", "Mutualismo Administrativo")),
                    f(("BOE-A-1987-12636", "Real Decreto Legislativo 670/1987", "Clases Pasivas"))],
    },
    "bloque_04/tema_08": {
        "titulo": TITULOS["bloque_04/tema_08"], "propias": [],
        "fuentes": [f(TREBEP, [7, 11]), f(ET, [(4, 5)]),
                    f(("BOE-A-2019-7414", "IV Convenio Único", "IV Convenio colectivo único"))],
    },
    "bloque_04/tema_09": {
        "titulo": TITULOS["bloque_04/tema_09"], "propias": [],
        "fuentes": [f(LGSS, [(42, 65), (169, 182), (193, 215), (216, 234)])],
    },
}
