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


def imprimir_programa(boe_id, fecha):
    """Imprime los encabezados de bloque y el texto completo de cada tema del PDF (solo lectura)."""
    import pypdf

    anio, mes, dia = fecha[:4], fecha[4:6], fecha[6:]
    url = f"https://www.boe.es/boe/dias/{anio}/{mes}/{dia}/pdfs/{boe_id}.pdf"
    r = requests.get(url, timeout=90)
    r.raise_for_status()
    lector = pypdf.PdfReader(io.BytesIO(r.content))
    texto = "\n".join((p.extract_text() or "") for p in lector.pages)
    lineas = [l.strip() for l in texto.splitlines()]
    actual = None
    for l in lineas:
        if re.match(r"^(ANEXO|Anexo|PROGRAMA|Programa|BLOQUE|Bloque|PARTE|Parte|CUERPO DE|Cuerpo de)\b", l) and len(l) < 160:
            if actual:
                print(" ".join(actual)[:4000])
                actual = None
            print(f"##### {l}")
            continue
        m = re.match(r"^Tema\s+(\d+)\.\s*(.*)", l)
        if m:
            if actual:
                print(" ".join(actual)[:4000])
            actual = [f"T{m.group(1)}.", m.group(2)]
        elif actual is not None:
            if re.match(r"^(Página|BOLET|Núm|cve:|Verificable|https://www.boe)", l) or not l:
                continue
            actual.append(l)
    if actual:
        print(" ".join(actual)[:4000])


def imprimir_bases(boe_id, fecha, maximo=90000):
    """Imprime el texto de las bases (antes del programa de temas) de un PDF del BOE (solo lectura)."""
    import pypdf

    anio, mes, dia = fecha[:4], fecha[4:6], fecha[6:]
    url = f"https://www.boe.es/boe/dias/{anio}/{mes}/{dia}/pdfs/{boe_id}.pdf"
    r = requests.get(url, timeout=90)
    r.raise_for_status()
    lector = pypdf.PdfReader(io.BytesIO(r.content))
    texto = "\n".join((p.extract_text() or "") for p in lector.pages)
    corte = re.search(r"(?m)^\s*Tema\s+1\.", texto)
    cuerpo = texto[: corte.start()] if corte else texto
    print(f"BASES {boe_id}: {len(lector.pages)} paginas, {len(texto)} caracteres, impresos {min(len(cuerpo), maximo)}")
    print(cuerpo[:maximo])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("fechas", nargs="+")
    ap.add_argument("--patron", default=PATRON)
    ap.add_argument("--pdf", action="store_true")
    ap.add_argument("--bases", default=None, help="Id BOE-A-... del que imprimir el texto de las bases (antes del programa)")
    ap.add_argument("--programa", default=None, help="Id BOE-A-... del que imprimir el programa (temas completos)")
    a = ap.parse_args()
    if a.bases:
        return imprimir_bases(a.bases, a.fechas[0])
    if a.programa:
        return imprimir_programa(a.programa, a.fechas[0])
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
