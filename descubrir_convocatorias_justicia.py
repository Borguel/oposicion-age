"""Descubrimiento (SOLO LECTURA) de las convocatorias de los Cuerpos Generales de Justicia en el
sumario del BOE: lista las disposiciones cuyo título coincide con el patrón en las fechas dadas y,
si se pide, cuenta los temas del anexo de cada PDF.

USO: python descubrir_convocatorias_justicia.py FECHA [FECHA ...] [--patron REGEX] [--pdf]
     (FECHA = AAAAMMDD)
"""
import argparse
import io
import re

import requests

import cargar_temario_gace_iii1 as base

PATRON = r"(Auxilio Judicial|Tramitaci[oó]n Procesal|Gesti[oó]n Procesal)"


def _items(dato, salida):
    if isinstance(dato, dict):
        if "identificador" in dato and "titulo" in dato:
            salida.append(dato)
        for v in dato.values():
            _items(v, salida)
    elif isinstance(dato, list):
        for v in dato:
            _items(v, salida)
    return salida


def _url_pdf(item):
    u = item.get("url_pdf")
    if isinstance(u, dict):
        u = u.get("texto")
    return u or ""


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("fechas", nargs="+")
    ap.add_argument("--patron", default=PATRON)
    ap.add_argument("--pdf", action="store_true")
    a = ap.parse_args()
    rx = re.compile(a.patron, re.I)
    for fecha in a.fechas:
        try:
            dato = base._get(f"{base.BASE_BOE}/boe/sumario/{fecha}").json()
        except Exception as e:
            print(f"{fecha}: sin sumario ({type(e).__name__})")
            continue
        vistos = set()
        for it in _items(dato, []):
            if it["identificador"] in vistos or not rx.search(it["titulo"]):
                continue
            vistos.add(it["identificador"])
            print(f"{fecha} {it['identificador']} | {it['titulo'][:200]} | {_url_pdf(it)}")
            if a.pdf and _url_pdf(it):
                try:
                    import pypdf

                    r = requests.get(_url_pdf(it), timeout=90)
                    r.raise_for_status()
                    lector = pypdf.PdfReader(io.BytesIO(r.content))
                    texto = "\n".join((p.extract_text() or "") for p in lector.pages)
                    temas = re.findall(r"(?m)^\s*Tema\s+(\d+)\.", texto)
                    print(f"    páginas={len(lector.pages)} temas_detectados={len(temas)} (último: {temas[-1] if temas else '-'})")
                except Exception as e:
                    print(f"    PDF no legible: {type(e).__name__}: {str(e)[:80]}")


if __name__ == "__main__":
    main()
