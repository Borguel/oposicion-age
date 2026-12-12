"""Resuelve en la API de datos abiertos del BOE el identificador y el título de una lista de
normas (solo lectura). Sirve para fijar ids verificados antes de cargar temario.

USO: python resolver_normas_boe.py   (sin credenciales; solo internet)"""
import json

import cargar_temario_gace_iii1 as base

NORMAS = [
    ("Orden 30 julio 1992 (nóminas)", "30 de julio de 1992", "confección de nóminas"),
    ("Orden 30 julio 1992 (retribuciones)", "30 de julio de 1992", "retribuciones"),
    ("Orden 30 julio 1992 (instrucciones)", "30 de julio de 1992", "instrucciones"),
    ("Orden 30 julio 1992 (Hacienda)", "30 de julio de 1992", "Hacienda"),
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
