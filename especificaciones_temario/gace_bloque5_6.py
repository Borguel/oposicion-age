"""GACE, bloques V (Recursos humanos) y VI (Gestión financiera): se sustituyen los temas mal repartidos
por texto OFICIAL del BOE, conservando las fichas existentes que sí corresponden al tema
(`conservar`: título de ficha). Los temas no listados (V.10) se mantienen.
Enunciados: Anexo VII de BOE-A-2026-24839."""
from especificaciones_temario.aux_bloque1 import CE, TREBEP, f
from especificaciones_temario.titulos_gace import TITULOS

COLECCION = "Temario GACE"

RD364 = ("BOE-A-1995-8729", "Real Decreto 364/1995", "364/1995")
RD365 = ("BOE-A-1995-8730", "Real Decreto 365/1995", "365/1995")
LGP = ("BOE-A-2003-21614", "Ley 47/2003", "General Presupuestaria")
ET = ("BOE-A-2015-11430", "Estatuto de los Trabajadores", "Estatuto de los Trabajadores")

TEMAS = {
    "bloque_05/tema_01": {
        "titulo": TITULOS["bloque_05/tema_01"], "propias": [],
        "fuentes": [f(TREBEP, [(1, 13), (62, 68)])],
        "conservar": ["Resolución de 9 de mayo de 2022"],
    },
    "bloque_05/tema_02": {
        "titulo": TITULOS["bloque_05/tema_02"], "propias": [],
        "fuentes": [f(TREBEP, [(14, 15), (52, 54), (93, 98)]), f(("BOE-A-1986-1216", "Real Decreto 33/1986", "Régimen Disciplinario"))],
    },
    "bloque_05/tema_03": {
        "titulo": TITULOS["bloque_05/tema_03"], "propias": [],
        "fuentes": [f(TREBEP, [(55, 62), (69, 71)]), f(RD364)],
        "conservar": ["Ley 20/2021", "Orden HFP/688/2017"],
    },
    "bloque_05/tema_04": {
        "titulo": TITULOS["bloque_05/tema_04"], "propias": [],
        "fuentes": [f(TREBEP, [(16, 20), (78, 84)]), f(RD364)],
    },
    "bloque_05/tema_05": {
        "titulo": TITULOS["bloque_05/tema_05"], "propias": [],
        "fuentes": [f(TREBEP, [(85, 92)]), f(RD365),
                    f(("BOE-A-1985-151", "Ley 53/1984", "Incompatibilidades")),
                    f(("BOE-A-1985-7820", "Real Decreto 598/1985", "incompatibilidades"))],
    },
    "bloque_05/tema_06": {
        "titulo": TITULOS["bloque_05/tema_06"], "propias": [],
        "fuentes": [f(TREBEP, [(21, 30)]), f(("BOE-A-2002-10337", "Real Decreto 462/2002", "indemnizaciones"))],
    },
    "bloque_05/tema_07": {
        "titulo": TITULOS["bloque_05/tema_07"], "propias": [],
        "fuentes": [f(TREBEP, [7, 11]), f(("BOE-A-2019-7414", "IV Convenio Único", "IV Convenio colectivo único"))],
        "conservar": ["Real Decreto Legislativo 2/2015", "Real Decreto-ley 32/2021"],
    },
    "bloque_05/tema_08": {
        "titulo": TITULOS["bloque_05/tema_08"], "propias": [],
        "fuentes": [f(TREBEP, [(31, 46)]), f(("BOE-A-1985-16660", "Ley Orgánica 11/1985", "Libertad Sindical"))],
        "conservar": ["Real Decreto Legislativo 2/2015", "Real Decreto-ley 17/1977", "Real Decreto-ley 32/2021"],
    },
    "bloque_05/tema_09": {
        "titulo": TITULOS["bloque_05/tema_09"], "propias": [],
        "fuentes": [f(("BOE-A-2000-12140", "Real Decreto Legislativo 4/2000", "Seguridad Social de los Funcionarios")),
                    f(("BOE-A-2003-7527", "Real Decreto 375/2003", "Mutualismo Administrativo")),
                    f(("BOE-A-1987-12636", "Real Decreto Legislativo 670/1987", "Clases Pasivas"))],
    },
    "bloque_06/tema_01": {
        "titulo": TITULOS["bloque_06/tema_01"], "propias": [],
        "fuentes": [f(CE, [134]), f(LGP, [(1, 4), (26, 41)]),
                    f(("BOE-A-2012-5730", "Ley Orgánica 2/2012", "Estabilidad Presupuestaria"))],
    },
    "bloque_06/tema_02": {
        "titulo": TITULOS["bloque_06/tema_02"], "propias": [],
        "fuentes": [f(CE, [134]), f(LGP, [(26, 41)])],
        "conservar": ["Resolución de 20 de enero de 2014", "Orden HAP/1724/2015"],
    },
    "bloque_06/tema_03": {
        "titulo": TITULOS["bloque_06/tema_03"], "propias": [],
        "fuentes": [f(LGP, [(42, 68)])],
        "conservar": ["Orden HFP/147/2022", "Orden de 1 de febrero de 1996", "Real Decreto 612/1997"],
    },
    "bloque_06/tema_04": {
        "titulo": TITULOS["bloque_06/tema_04"], "propias": [],
        "fuentes": [f(LGP, [(140, 175)]), f(("BOE-A-1982-11584", "Ley Orgánica 2/1982", "Tribunal de Cuentas"))],
        "conservar": ["Real Decreto 2188/1995", "Orden HAP/1724/2015"],
    },
    "bloque_06/tema_05": {
        "titulo": TITULOS["bloque_06/tema_05"], "propias": [],
        "fuentes": [f(LGP, [(69, 89)])],
        "conservar": ["Orden EHA/1037/2010", "Ley 38/2003", "Real Decreto 887/2006"],
    },
    "bloque_06/tema_06": {
        "titulo": TITULOS["bloque_06/tema_06"], "propias": [],
        "fuentes": [f(LGP, [(73, 81)]), f(("BOE-A-1989-14441", "Real Decreto 725/1989", "anticipos de Caja fija")),
                    f(("BOE-A-1987-12158", "Real Decreto 640/1987", "pagos librados"))],
        "conservar": ["Orden EHA/1037/2010", "Resolución de 20 de enero de 2014"],
    },
    "bloque_06/tema_07": {
        "titulo": TITULOS["bloque_06/tema_07"], "propias": [],
        "fuentes": [f(("BOE-A-2003-23186", "Ley 58/2003", "General Tributaria"), [(1, 35)]),
                    f(("BOE-A-1989-8508", "Ley 8/1989", "Tasas y Precios Públicos"))],
        "conservar": ["Orden EHA/1037/2010", "Resolución de 20 de enero de 2014"],
    },
    "bloque_06/tema_08": {
        "titulo": TITULOS["bloque_06/tema_08"], "propias": [],
        "fuentes": [f(TREBEP, [(21, 30)]), f(("BOE-A-2002-10337", "Real Decreto 462/2002", "indemnizaciones")),
                    f(("BOE-A-1992-19493", "Orden de 30 de julio de 1992", "confección de nóminas"))],
        "conservar": ["Real Decreto Legislativo 8/2015"],
    },
}
