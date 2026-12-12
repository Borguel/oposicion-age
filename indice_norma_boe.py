"""Muestra la estructura (títulos/capítulos y artículos) de normas del BOE, para fijar
especificaciones. Solo lectura. USO: python indice_norma_boe.py BOE-A-... [BOE-A-...]"""
import sys

import boe_texto


def main(ids):
    for boe_id in ids:
        titulo = boe_texto.titulo_norma(boe_id)
        filas = boe_texto.indice(boe_id)
        print(f"\n### {boe_id} | {(titulo or '')[:100]} | {len(filas)} bloques")
        grupo = []
        for i, t in filas:
            if t.lower().startswith("artículo") or t.lower().startswith("articulo"):
                grupo.append(t.replace("Artículo", "Art.").replace("Articulo", "Art."))
            else:
                if grupo:
                    print(f"     [{grupo[0]} .. {grupo[-1]}] ({len(grupo)})")
                    grupo = []
                print(f"  {t[:70]}")
        if grupo:
            print(f"     [{grupo[0]} .. {grupo[-1]}] ({len(grupo)})")


if __name__ == "__main__":
    main(sys.argv[1:])
