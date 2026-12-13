"""Resuelve en la API de datos abiertos del BOE el identificador y el título de una lista de
normas (solo lectura). Sirve para fijar ids verificados antes de cargar temario.

USO: python resolver_normas_boe.py   (sin credenciales; solo internet)"""
import json

import cargar_temario_gace_iii1 as base

NORMAS = [
    ("Ley de Enjuiciamiento Civil", "1/2000", "Enjuiciamiento Civil"),
    ("Ley de Enjuiciamiento Criminal", "1882", "Enjuiciamiento Criminal"),
    ("Ley reguladora jurisdicción social", "36/2011", "jurisdicción social"),
    ("Ley del Registro Civil", "20/2011", "Registro Civil"),
    ("Ley Jurisdicción Voluntaria", "15/2015", "Jurisdicción Voluntaria"),
    ("Texto refundido Ley Concursal", "1/2020", "Concursal"),
    ("LO Tribunal del Jurado", "5/1995", "Tribunal del Jurado"),
    ("LO responsabilidad penal menores", "5/2000", "responsabilidad penal de los menores"),
    ("Estatuto Orgánico Ministerio Fiscal", "50/1981", "Ministerio Fiscal"),
    ("LO medidas eficiencia Justicia", "1/2025", "eficiencia del Servicio Público de Justicia"),
    ("Reglamento ingreso provisión Cuerpos Generales Justicia", "1451/2005", "ingreso, provisión de puestos de trabajo y promoción profesional"),
    ("Reglamento orgánico Cuerpos Generales", "1608/2005", "Reglamento Orgánico del Cuerpo de Gestión"),
    ("Ley 18/2011 TIC Justicia", "18/2011", "tecnologías de la información y la comunicación en la Administración de Justicia"),
    ("Ley Orgánica 5/2024 derecho de defensa", "5/2024", "Derecho de Defensa"),
    ("Ley Orgánica 10/1995 Código Penal", "10/1995", "Código Penal"),
    ("Ley 1/1996 asistencia jurídica gratuita", "1/1996", "Asistencia Jurídica Gratuita"),
    ("Ley 5/2015?", "7/2015", "Registro Civil"),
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
