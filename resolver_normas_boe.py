"""Resuelve en la API de datos abiertos del BOE el identificador y el título de una lista de
normas (solo lectura). Sirve para fijar ids verificados antes de cargar temario.

USO: python resolver_normas_boe.py   (sin credenciales; solo internet)"""
import json

import cargar_temario_gace_iii1 as base

NORMAS = [
    ("Reglamento orgánico Cuerpos Generales (1)", "1608/2005", "Reglamento Orgánico"),
    ("Reglamento orgánico Cuerpos Generales (2)", "1608/2005", "Cuerpos Generales"),
    ("Ley de Prevención de Riesgos Laborales", "31/1995", "Prevención de Riesgos Laborales"),
    ("Ley Orgánica de Libertad Sindical", "11/1985", "Libertad Sindical"),
    ("Ley Orgánica General Penitenciaria", "1/1979", "Penitenciaria"),
    ("Ley 20/2011 Registro Civil (id)", "20/2011", "del Registro Civil"),
    ("Ley de Enjuiciamiento Criminal (id)", "14 de septiembre de 1882", "Enjuiciamiento Criminal"),
    ("Ley 2/2021? Carta derechos ciudadanos Justicia", "2002", "Carta de Derechos de los Ciudadanos ante la Justicia"),
]


def main():
    for nombre, numero, palabra in NORMAS:
        try:
            ident, titulo = base.resolver_id_boe(numero=numero, palabras=palabra)
            print(f"OK  {nombre}: {ident} | {titulo[:110]}")
        except Exception as e:
            print(f"??  {nombre}: {str(e)[:100]}")


if __name__ == "__main__":
    main()
