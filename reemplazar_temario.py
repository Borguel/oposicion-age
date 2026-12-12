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


def construir_fichas(tema_spec, descargar=boe_texto.descargar, dividir=None):
    """Devuelve (fichas, informe). Ficha: {id, titulo, texto, fuente}."""
    if dividir is None:
        from cargar_temario_boe import dividir_en_subbloques as dividir
    fichas, informe = [], {"fuentes": []}
    for p in tema_spec.get("propias", []):
        fichas.append({"titulo": p["titulo"][:120], "texto": p["texto"], "fuente": "Contenido original de la plataforma"})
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
            encontrados = {boe_texto.numero_articulo(t) for _, t, _ in bloques}
            faltan = sorted(pedidos - encontrados - {boe_texto.numero_articulo(d) for d in derogados})
            if faltan:
                raise ValueError(f"{f['norma']}: faltan los artículos {faltan}.")
        texto = "\n\n".join(t for _, _, t in bloques)
        for sb in dividir(texto):
            fichas.append({"titulo": titulo.strip()[:120], "texto": sb["texto"], "fuente": f"BOE legislación consolidada {f['boe_id']}"})
        informe["fuentes"].append({"norma": f["norma"], "boe_id": f["boe_id"], "articulos": len(bloques),
                                   "encabezados": [t[:60] for _, t, _ in bloques][:40],
                                   "caracteres": len(texto), "derogados_omitidos": derogados})
    for n, f in enumerate(fichas, 1):
        f["id"] = f"sub_div_{n:03d}"
    informe["fichas"] = [{"id": f["id"], "titulo": f["titulo"][:70], "caracteres": len(f["texto"]), "fuente": f["fuente"][:50]} for f in fichas]
    return fichas, informe


def _refs(db, coleccion, bloque, tema):
    tema_ref = db.collection(coleccion).document(bloque).collection("temas").document(tema)
    return tema_ref, tema_ref.collection("subbloques")


def aplicar(db, coleccion, bloque, tema, titulo_oficial, fichas):
    tema_ref, subs = _refs(db, coleccion, bloque, tema)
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
        if d.id not in nuevos:
            d.reference.delete()
    tema_ref.update({"titulo": titulo_oficial})
    return len(existentes)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("especificacion")
    ap.add_argument("--preview", action="store_true")
    ap.add_argument("--subir", action="store_true")
    ap.add_argument("--solo", default=None, help="Ruta de un solo tema (p. ej. bloque_02/tema_01)")
    args = ap.parse_args()
    if not (args.preview or args.subir):
        sys.exit("Indica --preview o --subir.")
    modulo = importlib.import_module(f"especificaciones_temario.{args.especificacion}")
    db = base._db()
    if db is None:
        sys.exit("Sin credenciales de Firebase.")
    informe = {}
    construidos = {}
    for ruta, spec in modulo.TEMAS.items():
        if args.solo and args.solo != ruta:
            continue
        bloque, tema = ruta.split("/")
        fichas, inf = construir_fichas(spec)
        tema_ref, subs = _refs(db, modulo.COLECCION, bloque, tema)
        inf["fichas_actuales"] = len(list(subs.stream()))
        inf["titulo_nuevo"] = spec["titulo"][:100]
        informe[ruta] = inf
        construidos[ruta] = (spec, fichas)
    with open("preview_reemplazar_temario.json", "w", encoding="utf-8") as f:
        json.dump(informe, f, ensure_ascii=False, indent=2)
    print(json.dumps(informe, ensure_ascii=False, indent=2))
    if args.subir:
        for ruta, (spec, fichas) in construidos.items():
            bloque, tema = ruta.split("/")
            n = aplicar(db, modulo.COLECCION, bloque, tema, spec["titulo"], fichas)
            print(f"✅ {modulo.COLECCION}/{ruta}: {n} fichas anteriores guardadas en {COL_BACKUP}; {len(fichas)} nuevas.")


if __name__ == "__main__":
    main()
