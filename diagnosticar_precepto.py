"""DIAGNÓSTICO de solo lectura de UN precepto guardado frente al texto vigente del BOE: dónde está en las fichas, cómo termina, cómo empieza la ficha
siguiente y en qué palabras difiere del BOE. No escribe nada.
USO:  python diagnosticar_precepto.py OP BLOQUE TEMA "inicio del título de la norma" art:11 [ancla_web]
Con `ancla_web` (p. ej. a207, dtseptima) compara además con el bloque de la página consolidada de la web del BOE (act.php?id=…&tn=1), que SÍ trae
las tablas con sus valores (el XML las aplana y pierde las cifras).
"""
import difflib
import html
import re
import sys
import requests

import auditar_cobertura_temario as aud
import cargar_temario_gace_iii1 as base
import refrescar_articulos_temario as ref


_FIN_ARTICULO = re.compile(r"^(?:Se (?:modifica|modifican|deroga|derogan|a[ñn]ade|a[ñn]aden|introduce|da nueva|suprime|renumera|incorpora|declara)|Redactado|"
                           r"T[eé]ngase|Esta (?:modificaci[óo]n|actualizaci[óo]n)|Seleccionar redacci[óo]n|[ÚU]ltima actualizaci[óo]n|Subir|Con efectos|Correcci[óo]n)", re.I)


def texto_web(boe_id, ancla):
    """Texto del bloque `ancla` de la página consolidada del BOE, con las tablas en filas «celda | celda» y sin las notas finales de historia."""
    r = requests.get("https://www.boe.es/buscar/act.php", params={"id": boe_id, "tn": 1}, headers={"User-Agent": "Mozilla/5.0"}, timeout=180)
    r.raise_for_status()
    h = r.content.decode("utf-8", "ignore")
    i = h.find(f'id="{ancla}"')
    if i < 0:
        return None
    m = re.search(r'<div[^>]*id="[a-z0-9-]+"[^>]*>\s*(?:<[^>]+>\s*)*\[Bloque', h[i + 60:])
    seg = h[i:i + 60 + (m.start() if m else 80000)]
    seg = re.sub(r"</tr>", "\n", seg)
    seg = re.sub(r"</t[dh]>", " | ", seg)
    seg = re.sub(r"</p>|<br ?/?>", "\n", seg)
    t = html.unescape(re.sub(r"<[^>]+>", "", seg))
    lineas = [re.sub(r"[ \t]+", " ", ln).strip() for ln in t.split("\n") if ln.strip()]
    salida = []
    for ln in lineas:
        if ln.startswith("[Bloque") or ln.startswith('id="') or ln == "Jurisprudencia":
            continue
        if _FIN_ARTICULO.match(ln):
            break
        salida.append(ln)
    return "\n".join(salida)


def main():
    if len(sys.argv) not in (6, 7):
        sys.exit(__doc__)
    op, bloque, tema, norma, clave = sys.argv[1:6]
    ancla = sys.argv[6] if len(sys.argv) == 7 else ""
    db = base._db()
    if db is None:
        sys.exit("Sin credenciales de Firebase.")
    temas = [t for t in aud.cargar_desde_firestore(db, {op}) if t["bloque"] == bloque and t["tema"] == tema]
    normas, _ = aud.agrupar_normas(temas[0])
    titulo = next(k for k in normas if k.startswith(norma))
    fichas = normas[titulo]
    boe_id = aud.resolver_boe_id(titulo)
    boe = aud.preceptos_boe(aud._descargar_xml(boe_id))
    vig = boe[clave]["texto"]
    pb = aud.palabras(vig)
    print(f"norma: {titulo[:80]} ({boe_id}); {len(fichas)} fichas; BOE {clave}: {len(pb)} palabras")
    print(f"BOE empieza: {vig[:200]!r}\nBOE termina: {vig[-200:]!r}")
    web = texto_web(boe_id, ancla) if ancla else None
    if ancla:
        print(f"\nWEB ({ancla}): {len(web or '')} caracteres" if web else f"\nWEB: no se encontró el bloque {ancla}")
        if web:
            print("WEB empieza:", repr(web[:200]))
            print("WEB termina:", repr(web[-300:]))
    for i, f in enumerate(fichas):
        for ini, fin, k in ref.segmentos(f["texto"]):
            if k != clave:
                continue
            seg = f["texto"][ini:fin]
            pg = aud.palabras(seg)
            print(f"\n== ficha {f['id']} ({i + 1}/{len(fichas)}) tramo [{ini}:{fin}] de {len(f['texto'])} caracteres; {len(pg)} palabras guardadas")
            print(f"termina: {seg[-250:]!r}")
            if i + 1 < len(fichas):
                sig = fichas[i + 1]["texto"]
                print(f"ficha siguiente ({fichas[i + 1]['id']}) empieza: {sig[:300]!r}")
                print(f"  primera cabecera de precepto en la siguiente: {[(a, k2) for a, _, k2 in ref.segmentos(sig)][:2]}")
            if web:
                # el precepto puede seguir en las fichas siguientes (tablas, apartados): se añade hasta la primera cabecera de otro precepto
                cola = ""
                if fin >= len(f["texto"].rstrip()):
                    for g in fichas[i + 1:i + 6]:
                        cortes = ref.segmentos(g["texto"])
                        cola += "\n" + (g["texto"][:cortes[0][0]] if cortes else g["texto"])
                        if cortes:
                            break
                    print(f"-- continuación en las fichas siguientes: {len(cola)} caracteres; empieza {cola.strip()[:120]!r}; termina {cola.strip()[-200:]!r}")
                pg = aud.palabras(seg + cola)
                pw = aud.palabras(web)
                smw = difflib.SequenceMatcher(None, pw, pg, autojunk=False)
                print(f"-- frente a la WEB (con continuación): {len(pw)} palabras web, {len(pg)} guardadas, parecido {smw.ratio():.3f}")
                n = 0
                for tag, i1, i2, j1, j2 in smw.get_opcodes():
                    if tag == "equal":
                        continue
                    n += 1
                    if n > 25:
                        print("   …")
                        break
                    print(f"   [{tag}] WEB «{' '.join(pw[max(i1 - 2, 0):i2 + 2])[:220]}» | GUARDADO «{' '.join(pg[max(j1 - 2, 0):j2 + 2])[:220]}»")
                print("-- tramo guardado (principio de la tabla):", repr(seg[max(0, seg.lower().find("cuadro")):][:500]))
            sm = difflib.SequenceMatcher(None, pb, pg, autojunk=False)
            print(f"parecido palabra a palabra con el XML: {sm.ratio():.3f}")
            n = 0
            for tag, i1, i2, j1, j2 in sm.get_opcodes():
                if tag == "equal":
                    continue
                n += 1
                if n > 10:
                    print("   …")
                    break
                print(f"   [{tag}] BOE «{' '.join(pb[max(i1 - 2, 0):i2 + 2])[:200]}» | GUARDADO «{' '.join(pg[max(j1 - 2, 0):j2 + 2])[:200]}»")


if __name__ == "__main__":
    main()
