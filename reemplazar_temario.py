"""REEMPLAZO de las fichas de un tema por contenido OFICIAL del BOE (texto consolidado, por
artículos) más, si hace falta, fichas de redacción propia. Dirigido por especificaciones en
`especificaciones_temario/`.

Garantías: (1) copia de seguridad de las fichas y del título del tema en
`backup_reemplazo_temario` antes de tocar nada; (2) --preview no escribe; (3) todos los
artículos pedidos tienen que haberse descargado, y el título del BOE tiene que contener lo
esperado (si no, aborta sin escribir); (4) idempotente: repetir produce lo mismo.

USO:  python reemplazar_temario.py ESPEC --preview | --subir
      (ESPEC = módulo de especificaciones, p. ej. aux_bloque2)
"""
import argparse
import importlib
import json
import sys
from datetime import datetime

import boe_texto
import cargar_temario_gace_iii1 as base

COL_BACKUP = "backup_reemplazo_temario"


def seleccionar_copias(fichas_origen, c):
    """Filtra las fichas (id, datos) de un tema origen según la especificación de copia `c`:
    `prefijo_id` (ids que empiezan así), `titulo_contiene` (texto en el título) y `articulos`
    (la ficha contiene alguno de esos «Artículo N»). `minimo`: nº mínimo esperado (guarda)."""
    import re as _re
    elegidas = []
    for fid, datos in sorted(fichas_origen, key=lambda x: x[0]):
        if c.get("prefijo_id") and not fid.startswith(c["prefijo_id"]):
            continue
        if c.get("titulo_contiene") and c["titulo_contiene"].lower() not in (datos.get("titulo") or "").lower():
            continue
        if c.get("titulo_excluye") and c["titulo_excluye"].lower() in (datos.get("titulo") or "").lower():
            continue
        if c.get("articulos"):
            pedidos = set(c["articulos"])
            nums = {int(n) for n in _re.findall(r"(?m)^\s*Art[ií]culo\s+(\d+)\b", datos.get("texto") or "")}
            if not nums & pedidos:
                continue
        elegidas.append((fid, datos))
    if len(elegidas) < c.get("minimo", 1):
        raise ValueError(f"Copia desde {c['coleccion']}/{c['bloque']}/{c['tema']}: {len(elegidas)} fichas (se esperaban al menos {c.get('minimo', 1)}).")
    return elegidas


def construir_fichas(tema_spec, descargar=boe_texto.descargar, dividir=None, leer_origen=None):
    """Devuelve (fichas, informe). Ficha: {id, titulo, texto, fuente}.
    `leer_origen(coleccion, bloque, tema) -> [(id, datos)]` para las copias de fichas oficiales ya cargadas."""
    if dividir is None:
        from cargar_temario_boe import dividir_en_subbloques as dividir
    fichas, informe = [], {"fuentes": []}
    for p in tema_spec.get("propias", []):
        fichas.append({"titulo": p["titulo"][:120], "texto": p["texto"], "fuente": p.get("fuente") or "Contenido original de la plataforma"})
    for c in tema_spec.get("copias", []):
        if leer_origen is None:
            raise ValueError("La especificación pide copias pero no hay forma de leer el origen.")
        for fid, datos in seleccionar_copias(leer_origen(c["coleccion"], c["bloque"], c["tema"]), c):
            fichas.append({"titulo": (datos.get("titulo") or "")[:120], "texto": datos["texto"],
                           "fuente": f"Copia de {c['coleccion']}/{c['bloque']}/{c['tema']}/{fid}"})
        informe.setdefault("copias", []).append({"origen": f"{c['coleccion']}/{c['bloque']}/{c['tema']}"})
    for f in tema_spec.get("fuentes", []):
        titulo, bloques, omitidos, derogados = descargar(f["boe_id"], f.get("articulos"), f.get("desde"), f.get("hasta"))
        if not titulo or f["guarda_titulo"].lower() not in titulo.lower():
            raise ValueError(f"{f['boe_id']}: el BOE devuelve {titulo!r}, se esperaba algo con {f['guarda_titulo']!r}.")
        if omitidos:
            raise ValueError(f"{f['norma']}: no se pudieron descargar bloques: {omitidos}.")
        if not bloques:
            raise ValueError(f"{f['norma']}: no se ha descargado ningún artículo.")
        pedidos = boe_texto._pedidos(f.get("articulos"))
        if pedidos is not None:
            encontrados = set().union(*(boe_texto.numeros_articulo(t) for _, t, _ in bloques))
            derogados_n = set().union(set(), *(boe_texto.numeros_articulo(d) for d in derogados))
            faltan = sorted(pedidos - encontrados - derogados_n)
            if faltan:
                raise ValueError(f"{f['norma']}: faltan los artículos {faltan}.")
        if f.get("sin"):  # artículos que no entran en el tema aunque compartan número (p. ej. «70 ter» dentro del «70»)
            bloques = [b for b in bloques if not any(s.lower() in b[1].lower() for s in f["sin"])]
        texto = "\n\n".join(t for _, _, t in bloques)
        if f.get("limpiar_notas"):
            texto = boe_texto.quitar_notas_consolidadas(texto)
        for sb in dividir(texto):
            fichas.append({"titulo": titulo.strip()[:120], "texto": sb["texto"], "fuente": f"BOE legislación consolidada {f['boe_id']}"})
        informe["fuentes"].append({"norma": f["norma"], "boe_id": f["boe_id"], "articulos": len(bloques),
                                   "encabezados": [t[:60] for _, t, _ in bloques][:40],
                                   "caracteres": len(texto), "derogados_omitidos": derogados})
    prefijo = tema_spec.get("prefijo_id") or ("sub_n_" if tema_spec.get("conservar") else "sub_div_")
    for n, f in enumerate(fichas, 1):
        f["id"] = f"{prefijo}{n:03d}"
    informe["fichas"] = [{"id": f["id"], "titulo": f["titulo"][:70], "caracteres": len(f["texto"]), "fuente": f["fuente"][:50]} for f in fichas]
    return fichas, informe


def _refs(db, coleccion, bloque, tema):
    tema_ref = db.collection(coleccion).document(bloque).collection("temas").document(tema)
    return tema_ref, tema_ref.collection("subbloques")


def _conservada(datos, conservar):
    """¿La ficha existente se conserva? (su título contiene alguna de las cadenas de `conservar`)."""
    t = (datos.get("titulo") or "").lower()
    return any(c.lower() in t for c in (conservar or []))


def aplicar(db, coleccion, bloque, tema, titulo_oficial, fichas, conservar=None, crear_bloques=None):
    """`crear_bloques` ({bloque_id: título}): si se pasa, el bloque y el tema se CREAN cuando no existen
    (alta de una oposición nueva); sin él, un tema inexistente es un error y no se crea nada."""
    tema_ref, subs = _refs(db, coleccion, bloque, tema)
    snap = tema_ref.get()
    if crear_bloques is not None:
        db.collection(coleccion).document(bloque).set({"titulo": crear_bloques[bloque]})  # alta o renombrado del bloque
        if not snap.exists:
            tema_ref.set({"titulo": titulo_oficial})
            snap = tema_ref.get()
    if not snap.exists:
        raise ValueError(f"{coleccion}/{bloque}/{tema} no existe: no se crea nada.")
    fecha = datetime.utcnow().isoformat()
    existentes = list(subs.stream())
    for d in existentes:
        db.collection(COL_BACKUP).document(f"{coleccion}__{bloque}__{tema}__{d.id}".replace(" ", "_")).set(
            {"coleccion": coleccion, "bloque": bloque, "tema": tema, "sub": d.id, "datos": d.to_dict() or {}, "fecha": fecha})
    db.collection(COL_BACKUP).document(f"{coleccion}__{bloque}__{tema}__TEMA".replace(" ", "_")).set(
        {"coleccion": coleccion, "bloque": bloque, "tema": tema, "sub": None, "datos": snap.to_dict() or {}, "fecha": fecha})
    nuevos = {f["id"] for f in fichas}
    for f in fichas:
        subs.document(f["id"]).set({"titulo": f["titulo"], "texto": f["texto"], "fuente": f["fuente"], "fecha_ingesta": fecha})
    for d in existentes:
        if d.id not in nuevos and not _conservada(d.to_dict() or {}, conservar):
            d.reference.delete()
    tema_ref.update({"titulo": titulo_oficial})
    return len(existentes)


def huerfanos(db, coleccion, rutas_validas):
    """Rutas (bloque, tema) existentes en la colección que NO están en la especificación, y bloques sin
    ningún tema válido. Sirve para limpiar una estructura antigua tras reorganizar bloques."""
    validos = {tuple(r.split("/")) for r in rutas_validas}
    bloques_validos = {b for b, _ in validos}
    sobran_temas, sobran_bloques = [], []
    for bd in db.collection(coleccion).stream():
        if bd.id not in bloques_validos:
            sobran_bloques.append(bd.id)
        for td in db.collection(coleccion).document(bd.id).collection("temas").stream():
            if (bd.id, td.id) not in validos:
                sobran_temas.append((bd.id, td.id))
    return sobran_temas, sobran_bloques


def limpiar_huerfanos(db, coleccion, sobran_temas, sobran_bloques):
    """Copia a `backup_reemplazo_temario` y borra los temas (con sus fichas) y bloques que sobran."""
    fecha = datetime.utcnow().isoformat()
    n_fichas = 0
    for bloque, tema in sobran_temas:
        tema_ref, subs = _refs(db, coleccion, bloque, tema)
        for d in subs.stream():
            db.collection(COL_BACKUP).document(f"{coleccion}__{bloque}__{tema}__{d.id}".replace(" ", "_")).set(
                {"coleccion": coleccion, "bloque": bloque, "tema": tema, "sub": d.id, "datos": d.to_dict() or {}, "fecha": fecha})
            d.reference.delete()
            n_fichas += 1
        snap = tema_ref.get()
        db.collection(COL_BACKUP).document(f"{coleccion}__{bloque}__{tema}__TEMA".replace(" ", "_")).set(
            {"coleccion": coleccion, "bloque": bloque, "tema": tema, "sub": None, "datos": snap.to_dict() or {}, "fecha": fecha})
        tema_ref.delete()
    for bloque in sobran_bloques:
        db.collection(coleccion).document(bloque).delete()
    return n_fichas


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("especificacion")
    ap.add_argument("--preview", action="store_true")
    ap.add_argument("--subir", action="store_true")
    ap.add_argument("--limpiar-huerfanos", action="store_true",
                    help="No descarga nada: lista (--preview) o borra con copia de seguridad (--subir) los bloques/temas que ya no están en la especificación")
    ap.add_argument("--solo", default=None, help="Ruta(s) de tema (bloque_02/tema_01) o de bloque entero (bloque_02), separadas por comas")
    args = ap.parse_args()
    if not (args.preview or args.subir):
        sys.exit("Indica --preview o --subir.")
    modulo = importlib.import_module(f"especificaciones_temario.{args.especificacion}")
    db = base._db()
    if db is None:
        sys.exit("Sin credenciales de Firebase.")
    if args.limpiar_huerfanos:
        sobran_temas, sobran_bloques = huerfanos(db, modulo.COLECCION, modulo.TEMAS.keys())
        print(f"Temas que sobran en {modulo.COLECCION}: {len(sobran_temas)} -> {sobran_temas[:60]}")
        print(f"Bloques que sobran: {sobran_bloques}")
        if args.subir:
            n = limpiar_huerfanos(db, modulo.COLECCION, sobran_temas, sobran_bloques)
            print(f"✅ Limpieza: {len(sobran_temas)} temas, {n} fichas y {len(sobran_bloques)} bloques guardados en {COL_BACKUP} y borrados.")
        return
    informe = {}
    construidos = {}
    for ruta, spec in modulo.TEMAS.items():
        if args.solo and not any(ruta == x or ruta.startswith(x + "/") for x in args.solo.split(",")):
            continue
        bloque, tema = ruta.split("/")
        fichas, inf = construir_fichas(spec, leer_origen=lambda c, b, t: [(d.id, d.to_dict() or {}) for d in _refs(db, c, b, t)[1].stream()])
        tema_ref, subs = _refs(db, modulo.COLECCION, bloque, tema)
        actuales = [(d.id, d.to_dict() or {}) for d in subs.stream()]
        inf["fichas_actuales"] = len(actuales)
        if spec.get("conservar"):
            inf["fichas_conservadas"] = sum(1 for _, d in actuales if _conservada(d, spec["conservar"]))
        inf["titulo_nuevo"] = spec["titulo"][:100]
        informe[ruta] = inf
        construidos[ruta] = (spec, fichas)
    with open("preview_reemplazar_temario.json", "w", encoding="utf-8") as f:
        json.dump(informe, f, ensure_ascii=False, indent=2)
    print(json.dumps(informe, ensure_ascii=False, indent=2))
    if args.subir:
        for ruta, (spec, fichas) in construidos.items():
            bloque, tema = ruta.split("/")
            n = aplicar(db, modulo.COLECCION, bloque, tema, spec["titulo"], fichas, spec.get("conservar"),
                         getattr(modulo, "BLOQUES", None))
            print(f"✅ {modulo.COLECCION}/{ruta}: {n} fichas anteriores guardadas en {COL_BACKUP}; {len(fichas)} nuevas.")


if __name__ == "__main__":
    main()
