"""Resuelve en la API de datos abiertos del BOE el identificador y el título de una lista de
normas (solo lectura). Sirve para fijar ids verificados antes de cargar temario.

USO: python resolver_normas_boe.py   (sin credenciales; solo internet)"""
import json

import cargar_temario_gace_iii1 as base

NORMAS = [  # (nombre, número, palabras del título)
    ("Ley 52/1997 asistencia jurídica al Estado", "52/1997", "Asistencia Jurídica al Estado"),
    ("RD 1184/2006 Comisión Nacional de Estadística Judicial", "1184/2006", "Estadística Judicial"),
    ("Ley 20/2011 Registro Civil (control)", "20/2011", "del Registro Civil"),
]
_NORMAS_ANTERIORES = [
    ("Ley 9/1987 órganos de representación (palabras exactas)", "9/1987", "determinación de las condiciones de trabajo y participación del personal"),
    ("Ley 4/2015 Estatuto de la víctima del delito", "4/2015", "Estatuto de la víctima del delito"),
    ("RDL 17/1977 sobre relaciones de trabajo", "17/1977", "sobre relaciones de trabajo"),
    ("Ley 5/2012 mediación en asuntos civiles y mercantiles", "5/2012", "mediación en asuntos civiles y mercantiles"),
    ("RD 1450/2005 retribuciones", "1450/2005", "retribuciones de los funcionarios de los Cuerpos"),
    ("Reglamento del Registro Civil 1958", "1958", "Reglamento del Registro Civil"),
    ("RD 1011/2015 (control de título)", "1011/2015", "Portal de Subastas"),
    ("Ley 20/2011 Registro Civil (control)", "20/2011", "del Registro Civil"),
    ("Ley 1/1996 asistencia jurídica gratuita (control)", "1/1996", "asistencia jurídica gratuita"),
    ("LO 5/1985 Régimen Electoral? no: Ley 31/1995 PRL (control)", "31/1995", "Prevención de Riesgos Laborales"),
]

# Ids propuestos a mano, para comprobar su título real (no se fían hasta ver la línea «ID»).
IDS_CANDIDATOS = [(f"Candidato Ley 52/1997 {n}", f"BOE-A-1997-{n}") for n in range(25337, 25342)]


def main():
    import boe_texto
    for nombre, ident in IDS_CANDIDATOS:
        try:
            print(f"ID  {nombre}: {ident} | {(boe_texto.titulo_norma(ident) or '(sin título)')[:110]}")
        except Exception as e:
            print(f"ID? {nombre}: {ident} | {str(e)[:80]}")
    for nombre, numero, palabra in NORMAS:
        try:
            ident, titulo = base.resolver_id_boe(numero=numero, palabras=palabra)
            print(f"OK  {nombre}: {ident} | {titulo[:110]}")
        except Exception as e:
            print(f"??  {nombre}: {str(e)[:100]}")


if __name__ == "__main__":
    main()
