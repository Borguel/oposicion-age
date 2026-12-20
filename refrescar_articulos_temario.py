"""REFRESCO de artículos DESACTUALIZADOS del temario guardado: cuando el texto guardado de un artículo de una norma del BOE ya no
coincide con el vigente (la norma se reformó después de cargarla, o quedó una versión antigua mezclada), se sustituye ESE artículo por
el texto consolidado vigente del BOE. Lo detecta `auditar_cobertura_temario.comparar_norma` (precepto con etiqueta guardada pero texto
distinto).

Garantías: --preview no escribe (deja `preview_refrescar_articulos_temario.json`); --aplicar guarda el texto anterior de cada ficha en
`backup_refresco_articulos_temario` y solo cambia el campo `texto`; solo toca artículos que están ENTEROS dentro de una ficha
(un artículo partido entre dos fichas, repetido o de una ley modificativa se lista para revisarlo a mano). Sin IA, sin coste.

USO:  python refrescar_articulos_temario.py --preview|--aplicar [--oposiciones AGE,GACE] [--export DIR]   (--export: solo preview)
"""
import argparse
import os
import hashlib
import json
import re
import sys
import time
from datetime import datetime

import auditar_cobertura_temario as aud
import cargar_temario_gace_iii1 as base
from oposiciones import OPOSICIONES

COL_BACKUP = "backup_refresco_articulos_temario"
MIN_CONTENCION = 0.5  # por debajo, el «artículo» guardado probablemente no es el mismo precepto (o es un extracto)
_MODIFICATIVA = re.compile(r"(?:queda|quedan)\s+redactad[oa]s?\s+(?:como\s+sigue|en\s+los\s+siguientes\s+t[ée]rminos)", re.I)


def _h(t):
    return hashlib.sha256((t or "").encode("utf-8")).hexdigest()[:12]


def segmentos(texto):
    """[(inicio, fin, clave)] de los preceptos de UNA ficha. Un encabezado (TÍTULO/CAPÍTULO…) o la siguiente cabecera cierran el anterior."""
    cortes = []
    for rx in (aud._ART_LINEA, aud._ART_PALABRA):
        for m in rx.finditer(texto):
            et = aud.etiqueta_articulo(m.group(1))
            if et:
                cortes.append((m.start(), "art:" + et))
    for m in aud._DISP_LINEA.finditer(texto):
        cortes.append((m.start(), "disp:" + aud.etiqueta_disposicion(m.group(1))))
    cortes.sort()
    encabezados = [m.start() for m in aud._ENCABEZADO.finditer(texto)]
    salida = []
    for i, (ini, clave) in enumerate(cortes):
        fin = cortes[i + 1][0] if i + 1 < len(cortes) else len(texto)
        for h in encabezados:
            if ini < h < fin:
                fin = h
                break
        salida.append((ini, fin, clave))
    return salida


def _empieza_con_cabecera(texto):
    t = (texto or "").lstrip()
    return bool(re.match(r"(?i)^(art[íi]culo\s|disposici[oó]n\s|t[íi]tulo\b|cap[íi]tulo\b|secci[oó]n\b|libro\b|preámbulo|anexo)", t))


def _mismo_encabezado(fichas, clave, boe):
    """¿El artículo guardado lleva el mismo número Y un título parecido al vigente? Entonces es el mismo precepto reescrito por una reforma
    (aunque el cuerpo cambie mucho) y se puede sustituir con seguridad."""
    import difflib
    for f in fichas:
        for ini, fin, k in segmentos(f["texto"]):
            if k == clave:
                guardado = f["texto"][ini:fin].strip().split("\n")[0]
                vigente = boe[clave]["texto"].strip().split("\n")[0]
                a, b = aud.palabras(guardado), aud.palabras(vigente)
                return bool(a and b) and difflib.SequenceMatcher(None, a, b).ratio() >= 0.6
    return False


def planificar_norma(fichas, boe, ctx):
    """Acciones de refresco de UNA norma de un tema. fichas: lista ordenada; boe: preceptos_boe. Devuelve (acciones, manuales)."""
    texto = aud.texto_para_comparar(fichas)
    cmp_ = aud.comparar_norma(texto, boe, set(aud.preceptos_guardados(fichas)))
    acciones, manuales = [], []
    parcial = "[inclusi" in (ctx.get("norma") or "").lower()
    for d in cmp_["alterados"]:
        clave = d["precepto"]
        if parcial or (d["contencion"] < MIN_CONTENCION and not _mismo_encabezado(fichas, clave, boe)):
            manuales.append({**ctx, "precepto": clave, "contencion": d["contencion"],
                             "motivo": "norma de inclusión parcial (solo una parte del precepto): revisar a mano" if parcial
                             else "el texto guardado se parece demasiado poco al vigente: revisar a mano"})
            continue
        if _MODIFICATIVA.search(boe[clave]["texto"]):
            manuales.append({**ctx, "precepto": clave, "contencion": d["contencion"],
                             "motivo": "precepto modificativo (el texto consolidado son instrucciones de reforma de otra norma): revisar a mano"})
            continue
        apariciones = []
        for idx, f in enumerate(fichas):
            for ini, fin, k in segmentos(f["texto"]):
                if k == clave:
                    apariciones.append((idx, ini, fin))
        if len(apariciones) != 1:
            manuales.append({**ctx, "precepto": clave, "motivo": f"aparece {len(apariciones)} veces en el tema: revisar a mano"})
            continue
        idx, ini, fin = apariciones[0]
        f = fichas[idx]
        if fin >= len(f["texto"].rstrip()) and idx + 1 < len(fichas) and not _empieza_con_cabecera(fichas[idx + 1]["texto"]):
            manuales.append({**ctx, "precepto": clave, "motivo": "el artículo continúa en la ficha siguiente: revisar a mano"})
            continue
        antes = f["texto"][ini:fin]
        despues = boe[clave]["texto"].strip() + "\n\n"
        acciones.append({**ctx, "ficha": f["id"], "precepto": clave, "contencion": d["contencion"], "hash_antes": _h(antes),
                         "antes": antes.strip()[:400], "despues": despues.strip()[:400],
                         "dif_boe": aud.fragmento_distinto(despues, antes, 150), "dif_guardado": aud.fragmento_distinto(antes, despues, 150), "_ini": ini, "_fin": fin, "_nuevo": despues,
                         "_ficha_idx": idx})
    return acciones, manuales


def planificar(temas, descargar_xml=None, buscar=None):
    """Plan de refresco para una lista de temas (formato de auditar_cobertura_temario.cargar_*)."""
    descargar_xml = descargar_xml or aud._descargar_xml
    ids, xmls = {}, {}
    acciones, manuales = [], []
    inicio = time.time()
    for t in temas:
        normas, _ = aud.agrupar_normas(t)
        print(f"[{time.time() - inicio:6.0f}s] {t['op']}/{t['bloque']}/{t['tema']}: {len(normas)} normas, {len(t['fichas'])} fichas", flush=True)
        for titulo, fichas in normas.items():
            if titulo not in ids:
                ids[titulo] = aud.resolver_boe_id(titulo, buscar)
            boe_id = ids[titulo]
            if not boe_id:
                continue
            if boe_id not in xmls:
                try:
                    xmls[boe_id] = aud.preceptos_boe(descargar_xml(boe_id))
                except Exception:  # noqa: BLE001
                    xmls[boe_id] = None
            if not xmls[boe_id]:
                continue
            # índice de la ficha dentro del tema entero (las acciones se aplican por ficha, no por grupo de norma)
            ctx = {"op": t["op"], "bloque": t["bloque"], "tema": t["tema"], "norma": titulo[:150], "boe_id": boe_id}
            a, m = planificar_norma(fichas, xmls[boe_id], ctx)
            acciones += a
            manuales += m
    return acciones, manuales


def aplicar_acciones(db, acciones):
    """Aplica las acciones agrupando por ficha (de abajo arriba para no descolocar posiciones). Solo si el texto anterior no ha cambiado."""
    fecha = datetime.utcnow().isoformat()
    por_ficha = {}
    for a in acciones:
        por_ficha.setdefault((a["op"], a["bloque"], a["tema"], a["ficha"]), []).append(a)
    hechas, omitidas = 0, []
    for (op, bloque, tema, ficha), accs in por_ficha.items():
        coleccion = OPOSICIONES[op]["coleccion_temario"]
        ref = db.collection(coleccion).document(bloque).collection("temas").document(tema).collection("subbloques").document(ficha)
        snap = ref.get()
        texto = (snap.to_dict() or {}).get("texto", "") if snap.exists else ""
        nuevo = texto
        n = 0
        for a in sorted(accs, key=lambda x: -x["_ini"]):
            if _h(nuevo[a["_ini"]:a["_fin"]]) != a["hash_antes"]:
                omitidas.append({"ficha": f"{op}/{bloque}/{tema}/{ficha}", "precepto": a["precepto"], "motivo": "el texto cambió desde la vista previa"})
                continue
            nuevo = nuevo[:a["_ini"]] + a["_nuevo"] + nuevo[a["_fin"]:]
            n += 1
        if n:
            db.collection(COL_BACKUP).document(f"{coleccion}__{bloque}__{tema}__{ficha}".replace(" ", "_")).set(
                {"coleccion": coleccion, "bloque": bloque, "tema": tema, "sub": ficha, "datos": snap.to_dict() or {}, "fecha": fecha})
            ref.update({"texto": nuevo})
            hechas += n
    return hechas, omitidas


def _publico(a):
    return {k: v for k, v in a.items() if not k.startswith("_")}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--preview", action="store_true")
    ap.add_argument("--aplicar", action="store_true")
    ap.add_argument("--oposiciones", default="")
    ap.add_argument("--export", default="")
    ap.add_argument("--excluir", default="", help="preceptos que NO se tocan, «BOE-A-xxxx:art:6» separados por comas (p. ej. los que llevan una nota (*) propia)")
    args = ap.parse_args()
    if not (args.preview or args.aplicar):
        sys.exit("Indica --preview o --aplicar.")
    ops = {o.strip() for o in args.oposiciones.split(",") if o.strip()} or None
    db = None
    if args.export:
        if args.aplicar:
            sys.exit("--export solo sirve para --preview.")
        temas = aud.cargar_desde_export(args.export, ops)
    else:
        db = base._db()
        if db is None:
            sys.exit("Sin credenciales de Firebase.")
        temas = aud.cargar_desde_firestore(db, ops)
    acciones, manuales = planificar(temas)
    excluir = {e.strip() for e in args.excluir.split(",") if e.strip()}
    if excluir:
        acciones = [a for a in acciones if f"{a['boe_id']}:{a['precepto']}" not in excluir]
    unicos = {(a["boe_id"], a["precepto"]) for a in acciones}
    print(f"{len(acciones)} artículos a refrescar ({len(unicos)} distintos), {len(manuales)} para revisar a mano")
    with open("preview_refrescar_articulos_temario.json", "w", encoding="utf-8") as f:
        json.dump({"acciones": [_publico(a) for a in acciones], "manuales": manuales}, f, ensure_ascii=False, indent=1)
    for a in acciones:
        print(f"- {a['op']}/{a['bloque']}/{a['tema']}/{a['ficha']} {a['norma'][:60]} {a['precepto']} (c={a['contencion']})")
        if os.environ.get("REFRESCO_DETALLE"):
            print(f"    BOE tiene y falta en lo guardado: {a.get('dif_boe')!r}\n    guardado tiene y no está en el BOE: {a.get('dif_guardado')!r}")
    for m in manuales:
        print(f"? {m['op']}/{m['bloque']}/{m['tema']} {m['norma'][:60]} {m.get('precepto') or m.get('preceptos')} -> {m['motivo']}")
    if args.aplicar:
        hechas, omitidas = aplicar_acciones(db, acciones)
        print(f"✅ {hechas} artículos refrescados; {len(omitidas)} omitidos: {omitidas[:5]}")


if __name__ == "__main__":
    main()
