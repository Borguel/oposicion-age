"""ALINEA el `titulo` de cada tema con el enunciado OFICIAL literal del programa vigente (convocatorias 2026: BOE-A-2026-24839 para
Auxiliar, Administrativo y GACE; BOE-A-2025-27053 para Auxilio, Tramitación y Gestión). Fuente: `especificaciones_temario/programa_oficial_2026.json`.

Solo cambia el campo `titulo` del tema (no toca fichas ni `titulo_corto`) y solo si la redacción difiere (se ignoran mayúsculas, tildes y
signos). Antes guarda el título anterior en `backup_titulos_temas`. --preview no escribe.
USO:  python alinear_titulos_programa_oficial.py --preview | --aplicar [--oposiciones GACE,AGE]
"""
import argparse
import json
import os
import re
import sys
import unicodedata
from datetime import datetime

import cargar_temario_gace_iii1 as base
from oposiciones import OPOSICIONES

RUTA = os.path.join(os.path.dirname(os.path.abspath(__file__)), "especificaciones_temario", "programa_oficial_2026.json")
COL_BACKUP = "backup_titulos_temas"


def norm(s):
    s = unicodedata.normalize("NFD", (s or "").lower())
    s = "".join(c for c in s if unicodedata.category(c) != "Mn")
    return re.sub(r"[^a-z0-9]+", " ", s).strip()


def cargar_programa():
    with open(RUTA, encoding="utf-8") as f:
        datos = json.load(f)
    return {k: v for k, v in datos.items() if not k.startswith("_")}


def diferencias(programa, actuales):
    """[(bloque/tema, titulo_actual, titulo_oficial)] de los temas cuyo título no coincide con el programa oficial."""
    return [(k, actuales.get(k, ""), oficial) for k, oficial in programa.items() if norm(oficial) != norm(actuales.get(k, ""))]


def leer_titulos(db, coleccion):
    salida = {}
    for bloque in list(db.collection(coleccion).stream()):
        for tema in list(bloque.reference.collection("temas").stream()):
            salida[f"{bloque.id}/{tema.id}"] = (tema.to_dict() or {}).get("titulo", "")
    return salida


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--preview", action="store_true")
    ap.add_argument("--aplicar", action="store_true")
    ap.add_argument("--oposiciones", default="")
    args = ap.parse_args()
    if not (args.preview or args.aplicar):
        sys.exit("Indica --preview o --aplicar.")
    db = base._db()
    if db is None:
        sys.exit("Sin credenciales de Firebase.")
    programa = cargar_programa()
    claves = [c.strip() for c in args.oposiciones.split(",") if c.strip()] or list(programa)
    fecha = datetime.utcnow().isoformat()
    total = 0
    for op in claves:
        if op not in programa or op not in OPOSICIONES:
            sys.exit(f"Oposición no válida: {op}")
        coleccion = OPOSICIONES[op]["coleccion_temario"]
        actuales = leer_titulos(db, coleccion)
        faltan = [k for k in programa[op] if k not in actuales]
        sobran = [k for k in actuales if k not in programa[op]]
        dif = diferencias(programa[op], actuales)
        print(f"{op}: {len(actuales)} temas en la base, {len(programa[op])} en el programa, {len(dif)} con redacción distinta; "
              f"faltan {faltan}; sobran {sobran}", flush=True)
        for k, antes, despues in dif:
            print(f"  - {k}\n      ANTES : {antes[:200]}\n      OFICIAL: {despues[:200]}", flush=True)
            if args.aplicar and k in actuales:
                bloque, tema = k.split("/")
                tema_ref = db.collection(coleccion).document(bloque).collection("temas").document(tema)
                db.collection(COL_BACKUP).document(f"{coleccion}__{bloque}__{tema}".replace(" ", "_")).set(
                    {"coleccion": coleccion, "bloque": bloque, "tema": tema, "titulo_anterior": antes, "fecha": fecha})
                tema_ref.update({"titulo": despues})
                total += 1
    print(f"{'✅ ' + str(total) + ' títulos actualizados' if args.aplicar else 'Vista previa: no se ha escrito nada'}")


if __name__ == "__main__":
    main()
