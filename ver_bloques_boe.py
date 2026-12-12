"""Imprime el comienzo del texto vigente de los bloques de una norma del BOE cuyo título cumple
una regex. Solo lectura. USO: python ver_bloques_boe.py BOE-A-... 'regex' [caracteres]"""
import re
import sys

import boe_texto
import cargar_temario_gace_iii1 as base


def main(boe_id, patron, n=400):
    for i, t in boe_texto.indice(boe_id):
        if not re.search(patron, t, re.I):
            continue
        xml = base._get(f"{base.BASE_BOE}/legislacion-consolidada/id/{boe_id}/texto/bloque/{i}", accept="application/xml")
        versiones = base._versiones_desde_xml(xml.content)
        texto = versiones[0]["texto"] if versiones else ""
        print(f"--- {boe_id} [{i}] {t} (versiones: {len(versiones)}, vigente desde {versiones[0]['fecha'] if versiones else '?'})")
        print(" ".join(texto.split())[:n])


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2], int(sys.argv[3]) if len(sys.argv) > 3 else 400)
