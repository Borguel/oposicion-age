"""Resuelve en la API de datos abiertos del BOE el identificador y el título de una lista de
normas (solo lectura). Sirve para fijar ids verificados antes de cargar temario.

USO: python resolver_normas_boe.py   (sin credenciales; solo internet)"""
import json

import cargar_temario_gace_iii1 as base

NORMAS = [
    ("Ley 9/2017 (LCSP)", "9/2017", "Contratos del Sector Público"),
    ("Ley Orgánica 2/2012", "2/2012", "Estabilidad Presupuestaria y Sostenibilidad"),
    ("Tribunal de Cuentas", "2/1982", "Tribunal de Cuentas"),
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
