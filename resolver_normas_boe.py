"""Resuelve en la API de datos abiertos del BOE el identificador y el título de una lista de
normas (solo lectura). Sirve para fijar ids verificados antes de cargar temario.

USO: python resolver_normas_boe.py   (sin credenciales; solo internet)"""
import json

import cargar_temario_gace_iii1 as base

NORMAS = [  # (vacío a propósito: esta tanda solo comprueba IDS_CANDIDATOS)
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
IDS_CANDIDATOS = [
    ("Plan de Transparencia Judicial", "BOE-A-2005-17951"),
    ("Instrucción 2/2003 CGPJ código de conducta", "BOE-A-2003-4900"),
    ("Instrucción 1/2018 CGPJ medios informáticos", "BOE-A-2018-16846"),
    ("Resolución 15-09-2026 jornada Justicia", "BOE-A-2026-19524"),
    ("Resolución 05-12-1996 jornada y horarios", "BOE-A-1996-28064"),
    ("Resolución 14-04-2026 jornada AGE", "BOE-A-2026-8287"),
    ("RDL 17/1977 relaciones de trabajo", "BOE-A-1977-6061"),
    ("Reglamento Registro Civil 1958", "BOE-A-1958-18486"),
    ("Instrucción DGSJFP 16-09-2021 DICIREG", "BOE-A-2021-15391"),
    ("Instrucción DGSJFP 03-06-2021 matrimonio notarios", "BOE-A-2021-9326"),
    ("Instrucción DGSJFP 09-07-2021 Ministerio Fiscal", "BOE-A-2021-12124"),
    ("Instrucción DGSJFP 25-10-2022 opción nacionalidad", "BOE-A-2022-17470"),
    ("Instrucción DGSJFP 31-07-2023 nacidos sin vida", "BOE-A-2023-18146"),
    ("Instrucción DGSJFP 23-07-2025 traslado inscripciones", "BOE-A-2025-15712"),
    ("Instrucción DGSJFP 09-01-2026 oficinas consulares", "BOE-A-2026-1640"),
]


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
