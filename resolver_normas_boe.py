"""Resuelve en la API de datos abiertos del BOE el identificador y el título de una lista de
normas (solo lectura). Sirve para fijar ids verificados antes de cargar temario.

USO: python resolver_normas_boe.py   (sin credenciales; solo internet)"""
import json

import cargar_temario_gace_iii1 as base

NORMAS = [
    ("Real Decreto 208/1996", "208/1996", "información administrativa"),
    ("Real Decreto 366/2007", "366/2007", "accesibilidad"),
    ("Ley Orgánica 4/2001", "4/2001", "petición"),
    ("Real Decreto 951/2005", "951/2005", "calidad"),
    ("Ley 16/1985", "16/1985", "Patrimonio Histórico"),
    ("Real Decreto 1708/2011", "1708/2011", "Archivos"),
    ("Ley 17/2009", "17/2009", "actividades de servicios"),
    ("Real Decreto Legislativo 1/2013", "1/2013", "discapacidad"),
    ("Ley 7/1985", "7/1985", "Régimen Local"),
    ("Ley Orgánica 6/1985", "6/1985", "Poder Judicial"),
    ("Ley Orgánica 2/1979", "2/1979", "Tribunal Constitucional"),
    ("Ley Orgánica 3/1981", "3/1981", "Defensor del Pueblo"),
    ("Ley 50/1997", "50/1997", "Gobierno"),
    ("Constitución Española", "1978", "Constitución"),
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
