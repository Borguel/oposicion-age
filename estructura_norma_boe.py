"""Muestra la ESTRUCTURA con nombres (Libro/Título/Capítulo + rango de artículos) de normas del BOE.
Solo lectura. Sirve para fijar rangos de artículos fiables en las especificaciones de temario.
USO: python estructura_norma_boe.py BOE-A-... [BOE-A-...]"""
import re
import sys

import boe_texto


def main(ids):
    for boe_id in ids:
        titulo = boe_texto.titulo_norma(boe_id)
        print(f"\n### {boe_id} | {(titulo or '')[:110]}")
        filas = boe_texto.indice(boe_id)
        grupo = []

        def cerrar():
            if grupo:
                print(f"     arts {grupo[0]}..{grupo[-1]} ({len(grupo)})")
                grupo.clear()

        for i, t in filas:
            if re.match(r"^Art([ií]culos?)?\.?\s", t, re.I):
                n = boe_texto.numero_articulo(t)
                grupo.append(n if n is not None else t[:20])
                continue
            cerrar()
            if re.match(r"^(LIBRO|T[IÍ]TULO|CAP[IÍ]TULO|SECCI[OÓ]N|PARTE|Preámbulo|DISPOSICI)", t, re.I) or len(t) < 40:
                try:
                    vs = boe_texto._bloque(boe_id, i)
                    cuerpo = " ".join((vs[0]["texto"] if vs else "").split())
                except Exception:
                    cuerpo = ""
                sangria = "  " if re.match(r"^(LIBRO|PARTE)", t, re.I) else "    "
                print(f"{sangria}{t[:30]} :: {cuerpo[:110]}")
        cerrar()


if __name__ == "__main__":
    main(sys.argv[1:])
