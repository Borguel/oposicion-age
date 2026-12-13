"""Descarga (SOLO LECTURA) el texto de un documento del BOE no consolidado (XML oficial de boe.es) y lo
imprime, opcionalmente recortado entre dos expresiones regulares. Sirve para disposiciones antiguas que la
API de legislación consolidada no tiene (p. ej. el Acuerdo del CGPJ BOE-A-1995-17001).

USO: python texto_documento_boe.py BOE-A-... [--desde REGEX] [--hasta REGEX]"""
import argparse
import re
import xml.etree.ElementTree as ET

import requests


def texto(boe_id):
    r = requests.get(f"https://www.boe.es/diario_boe/xml.php?id={boe_id}", timeout=90, headers={"Accept": "application/xml"})
    r.raise_for_status()
    raiz = ET.fromstring(r.content)
    nodo = raiz.find(".//texto")
    if nodo is None:
        print("TAGS:", sorted({e.tag for e in raiz.iter()}))
        print("MUESTRA:", r.text[:1500])
        raise SystemExit("El XML no trae <texto>.")
    if not list(nodo.iter("p")):
        print("TEXTO sin <p>; etiquetas:", sorted({e.tag for e in nodo.iter()})[:30], "| muestra:", "".join(nodo.itertext())[:800])
    lineas = []
    for p in nodo.iter():
        if p.tag in ("p", "blockquote") or p.tag.startswith("p"):
            t = " ".join("".join(p.itertext()).split())
            if t and p.tag == "p":
                lineas.append(t)
    return lineas


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("boe_id")
    ap.add_argument("--desde")
    ap.add_argument("--hasta")
    a = ap.parse_args()
    lineas = texto(a.boe_id)
    print(f"##### {a.boe_id}: {len(lineas)} párrafos, {sum(map(len, lineas))} caracteres")
    ini, fin = 0, len(lineas)
    if a.desde:
        ini = next(i for i, l in enumerate(lineas) if re.search(a.desde, l, re.I))
    if a.hasta:
        fin = next(i for i in range(ini + 1, len(lineas)) if re.search(a.hasta, lineas[i], re.I))
    print(f"##### recorte: párrafos {ini}..{fin}")
    for l in lineas[ini:fin]:
        print(l)


if __name__ == "__main__":
    main()
