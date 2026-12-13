"""Resuelve en la API de datos abiertos del BOE el identificador y el título de una lista de
normas (solo lectura). Sirve para fijar ids verificados antes de cargar temario.

USO: python resolver_normas_boe.py   (sin credenciales; solo internet)"""
import json

import cargar_temario_gace_iii1 as base

NORMAS = [
    ("Ley 20/2011 Registro Civil", "20/2011", "Registro Civil"),
    ("RD estructura orgánica Ministerio Presidencia, Justicia y Relaciones con las Cortes", "1009/2023", "estructura orgánica básica"),
    ("RD 1/2024? estructura Ministerio (alternativa)", "1/2024", "estructura"),
    ("Ley 9/1987 órganos de representación", "9/1987", "órganos de representación"),
    ("RDL 17/1977 relaciones de trabajo (huelga)", "17/1977", "relaciones de trabajo"),
    ("Ley 29/2015 cooperación jurídica internacional civil", "29/2015", "cooperación jurídica"),
    ("Ley 10/2012 tasas Administración de Justicia", "10/2012", "tasas"),
    ("RD 467/2006 depósitos y consignaciones judiciales", "467/2006", "depósitos"),
    ("Ley 4/2015 Estatuto de la víctima", "4/2015", "víctima"),
    ("LO 8/2021 protección infancia", "8/2021", "infancia"),
    ("RD 1774/2004 reglamento LO 5/2000", "1774/2004", "responsabilidad penal"),
    ("RD 796/2005 régimen disciplinario funcionarios Justicia", "796/2005", "disciplinario"),
    ("Ley 6/2020 servicios electrónicos de confianza", "6/2020", "confianza"),
    ("LO 3/2018 protección de datos", "3/2018", "protección de datos"),
    ("LO 7/2021 protección de datos penales", "7/2021", "protección de datos"),
    ("RD 1011/2015 Portal de Subastas", "1011/2015", "subastas"),
    ("RD 996/2003 reglamento asistencia jurídica gratuita", "996/2003", "asistencia jurídica gratuita"),
    ("RD 1450/2005 retribuciones Cuerpos Justicia", "1450/2005", "retribuciones"),
    ("Ley 5/2012 mediación", "5/2012", "mediación"),
    ("RD 396/2013 comité técnico estatal administración judicial electrónica", "396/2013", "judicial electrónica"),
    ("RD 1065/2015 LexNET (control)", "1065/2015", "LexNET"),
    ("Ley 50/1981 Estatuto Ministerio Fiscal (control)", "50/1981", "Fiscal"),
    ("LO 4/2000 extranjería (control no necesario)", "4/2000", "extranjeros"),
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
