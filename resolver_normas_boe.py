"""Resuelve en la API de datos abiertos del BOE el identificador y el título de una lista de
normas (solo lectura). Sirve para fijar ids verificados antes de cargar temario.

USO: python resolver_normas_boe.py   (sin credenciales; solo internet)"""
import json

import cargar_temario_gace_iii1 as base

NORMAS = [
    ("Ley General Tributaria", "58/2003", "General Tributaria"),
    ("Ley 8/1989 tasas y precios públicos", "8/1989", "Tasas y de los Precios Públicos"),
    ("LO 3/1980 Consejo de Estado", "3/1980", "Consejo de Estado"),
    ("RD 1674/1980 Reglamento Consejo de Estado", "1674/1980", "Consejo de Estado"),
    ("Ley 35/2006 IRPF", "35/2006", "Renta de las Personas Físicas"),
    ("Ley 37/1992 IVA", "37/1992", "Valor Añadido"),
    ("Ley 27/2014 IS", "27/2014", "Impuesto sobre Sociedades"),
    ("Ley 33/2003 Patrimonio AAPP", "33/2003", "Patrimonio de las Administraciones"),
    ("Ley Expropiación Forzosa 1954", "16 de diciembre de 1954", "Expropiación Forzosa"),
    ("Ley 20/2021 estabilización", "20/2021", "reducción de la temporalidad"),
    ("RD 2271/2004 discapacidad empleo", "2271/2004", "discapacidad"),
    ("RD 1/2013 discapacidad", "1/2013", "discapacidad"),
    ("RDLey 17/1977", "17/1977", "relaciones de trabajo"),
    ("LO 11/1985 libertad sindical", "11/1985", "Libertad Sindical"),
    ("Ley 7/2007?? RD 861/1986", "861/1986", "retribuciones"),
    ("Ley 20/2013 unidad de mercado", "20/2013", "unidad de mercado"),
    ("Ley 4/2007?", "42/2007", "Patrimonio Natural"),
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
