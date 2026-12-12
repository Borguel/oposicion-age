"""Resuelve en la API de datos abiertos del BOE el identificador y el título de una lista de
normas (solo lectura). Sirve para fijar ids verificados antes de cargar temario.

USO: python resolver_normas_boe.py   (sin credenciales; solo internet)"""
import json

import cargar_temario_gace_iii1 as base

NORMAS = [
    ("Ley 8/1989 tasas (1)", "8/1989", "Precios Públicos"),
    ("Ley 8/1989 tasas (2)", "8/1989", "Tasas"),
    ("Ley 8/1989 tasas (3)", "13 de abril de 1989", "Tasas y Precios"),
    ("Ley 58/2003", "58/2003", "General Tributaria"),
    ("Ley Orgánica 3/1980", "3/1980", "Consejo de Estado, de 22 de abril"),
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
