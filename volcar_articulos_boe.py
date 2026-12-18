"""Imprime (solo lectura) el texto CONSOLIDADO y vigente de artículos concretos de normas del BOE.
Sirve para contrastar a mano las preguntas de exámenes oficiales que están en «A revisar».
No escribe nada ni usa IA.

Uso: python volcar_articulos_boe.py BOE-A-2000-323:815,183,451-454 BOE-A-1985-12666:510
Cada argumento es «ID_BOE:lista», con números sueltos o rangos separados por comas."""
import sys

import boe_texto


def parsear(arg):
    """'BOE-A-2000-323:815,451-454' -> ('BOE-A-2000-323', [815, (451, 454)])."""
    if ":" not in arg:
        raise ValueError(f"Falta «:» en {arg!r}")
    boe_id, lista = arg.split(":", 1)
    articulos = []
    for trozo in (t.strip() for t in lista.split(",") if t.strip()):
        if "-" in trozo:
            a, b = trozo.split("-", 1)
            articulos.append((int(a), int(b)))
        else:
            articulos.append(int(trozo))
    if not boe_id.startswith("BOE-") or not articulos:
        raise ValueError(f"Argumento no válido: {arg!r}")
    return boe_id, articulos


def main(args):
    for arg in args:
        boe_id, articulos = parsear(arg)
        titulo, bloques, omitidos, derogados = boe_texto.descargar(boe_id, articulos)
        print(f"\n### NORMA {boe_id} | {(titulo or '')[:140]}")
        for _i, t, texto in bloques:
            print(f"ARTICULO {boe_id} | {t}\n{texto}\n")
        if derogados:
            print(f"DEROGADOS {boe_id}: {', '.join(derogados)}")
        if omitidos:
            print(f"OMITIDOS {boe_id}: {', '.join(omitidos)}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
