"""Administrativo (AGE), bloque V (Gestión financiera): contenido OFICIAL del BOE por tema.
Enunciados: Anexo III de BOE-A-2026-24839."""
from especificaciones_temario.aux_bloque1 import CE, TREBEP, f
from especificaciones_temario.titulos_age import TITULOS

COLECCION = "Temario AGE"

LGP = ("BOE-A-2003-21614", "Ley 47/2003", "General Presupuestaria")
LCSP = ("BOE-A-2017-12902", "Ley 9/2017 (contratos del sector público)", "Contratos del Sector Público")
LGS = ("BOE-A-2003-20977", "Ley 38/2003", "General de Subvenciones")
RGS = ("BOE-A-2006-13371", "Real Decreto 887/2006", "Subvenciones")

TEMAS = {
    "bloque_05/tema_01": {
        "titulo": TITULOS["bloque_05/tema_01"], "propias": [],
        "fuentes": [f(CE, [134]), f(LGP, [(1, 4), (26, 41)]),
                    f(("BOE-A-2012-5730", "Ley Orgánica 2/2012", "Estabilidad Presupuestaria"))],
    },
    "bloque_05/tema_02": {
        "titulo": TITULOS["bloque_05/tema_02"], "propias": [], "fuentes": [f(LGP, [(42, 68)])],
    },
    "bloque_05/tema_03": {
        "titulo": TITULOS["bloque_05/tema_03"], "propias": [],
        "fuentes": [f(LGP, [(69, 89), (140, 175)]), f(("BOE-A-1982-11584", "Ley Orgánica 2/1982", "Tribunal de Cuentas"))],
    },
    "bloque_05/tema_04": {
        "titulo": TITULOS["bloque_05/tema_04"], "propias": [],
        "fuentes": [f(TREBEP, [(21, 30)]), f(("BOE-A-2002-10337", "Real Decreto 462/2002", "indemnizaciones")),
                    f(("BOE-A-1992-19493", "Orden de 30 de julio de 1992", "confección de nóminas"))],
    },
    "bloque_05/tema_05": {
        "titulo": TITULOS["bloque_05/tema_05"], "propias": [],
        "fuentes": [f(LGP, [(73, 81)]), f(("BOE-A-1989-14441", "Real Decreto 725/1989", "anticipos de Caja fija")),
                    f(("BOE-A-1987-12158", "Real Decreto 640/1987", "pagos librados"))],
    },
    "bloque_05/tema_06": {
        "titulo": TITULOS["bloque_05/tema_06"], "propias": [],
        "fuentes": [f(LCSP, [(99, 105), 198]), f(LGS), f(RGS)],
    },
}
