"""Imprime el comienzo del texto vigente de los bloques de una norma del BOE.
Solo lectura.
USO: python ver_bloques_boe.py BOE-A-... 'regex_titulo' [caracteres]
     python ver_bloques_boe.py BOE-A-... 'texto:regex_primera_linea' [caracteres]   (busca en el encabezado del artículo)"""
import re
import sys

import boe_texto
import cargar_temario_gace_iii1 as base


def _texto(boe_id, i):
    xml = base._get(f"{base.BASE_BOE}/legislacion-consolidada/id/{boe_id}/texto/bloque/{i}", accept="application/xml")
    versiones = base._versiones_desde_xml(xml.content)
    return (versiones[0]["texto"] if versiones else ""), versiones


def main(boe_id, patron, n=400):
    por_texto = patron.startswith("texto:")
    regex = re.compile(patron[6:] if por_texto else patron, re.I)
    for i, t in boe_texto.indice(boe_id):
        if not por_texto and not regex.search(t):
            continue
        if por_texto and not re.match(r"^Art[ií]culos?\b", t, re.I):
            continue
        texto, versiones = _texto(boe_id, i)
        plano = " ".join(texto.split())
        if por_texto and not regex.search(plano[:160]):
            continue
        print(f"--- {boe_id} [{i}] {t} (vigente desde {versiones[0]['fecha'] if versiones else '?'})")
        print(plano[:n])


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2], int(sys.argv[3]) if len(sys.argv) > 3 else 400)
