"""LIMPIEZA de los GUIONES BLANDOS (U+00AD) que el BOE y los PDF de origen dejaron dentro de las palabras de las fichas guardadas («artícu­lo»).
Son invisibles pero rompen la búsqueda y la comparación con el BOE. Si el guion blando está al final de línea («artícu­\nlo») se une la palabra.

Garantías: --preview no escribe (deja `preview_limpiar_guiones_blandos_temario.json`); --aplicar guarda la ficha original en
`backup_limpieza_guiones_blandos_temario` y solo cambia `texto`.
USO:  python limpiar_guiones_blandos_temario.py --preview | --aplicar [--oposiciones GACE,AGE]
"""
import argparse
import json
import re
import sys
from datetime import datetime

import cargar_temario_gace_iii1 as base
from limpiar_notas_temario import recorrer
from oposiciones import OPOSICIONES

COL_BACKUP = "backup_limpieza_guiones_blandos_temario"
MAX_REDUCCION = 0.05
_SALTO = re.compile("\u00ad[ \\t]*\\n[ \\t]*")
EXCLUIDAS = {"METRO"}


def analizar_texto(texto):
    """(texto_limpio, n_guiones_blandos). Si no hay ninguno, devuelve el texto sin tocar."""
    t = texto or ""
    n = t.count("\u00ad")
    return (_SALTO.sub("", t).replace("\u00ad", ""), n) if n else (texto, 0)


def es_seguro(original, limpio):
    return bool(limpio.strip()) and len(limpio) >= len(original) * (1 - MAX_REDUCCION)


def procesar(db, coleccion, aplicar=False):
    informe = {"fichas": 0, "afectadas": 0, "guiones": 0, "caracteres": 0, "omitidas_por_seguridad": [], "ejemplos": []}
    fecha = datetime.utcnow().isoformat()
    for bloque, tema, ref, fid, datos in recorrer(db, coleccion):
        informe["fichas"] += 1
        original = datos.get("texto") or ""
        limpio, n = analizar_texto(original)
        if not n:
            continue
        ruta = f"{bloque}/{tema}/{fid}"
        if not es_seguro(original, limpio):
            informe["omitidas_por_seguridad"].append({"ficha": ruta, "antes": len(original), "despues": len(limpio)})
            continue
        informe["afectadas"] += 1
        informe["guiones"] += n
        informe["caracteres"] += len(original) - len(limpio)
        if len(informe["ejemplos"]) < 4:
            i = original.find("\u00ad")
            informe["ejemplos"].append({"ficha": ruta, "antes": original[max(i - 40, 0):i + 60]})
        if aplicar:
            db.collection(COL_BACKUP).document(f"{coleccion}__{bloque}__{tema}__{fid}".replace(" ", "_")).set(
                {"coleccion": coleccion, "bloque": bloque, "tema": tema, "sub": fid, "datos": datos, "fecha": fecha})
            ref.update({"texto": limpio})
    return informe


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
    claves = [c.strip() for c in args.oposiciones.split(",") if c.strip()] or [c for c in OPOSICIONES if c not in EXCLUIDAS]
    informe = {}
    for clave in claves:
        if clave not in OPOSICIONES or clave in EXCLUIDAS:
            sys.exit(f"Oposición no válida o excluida: {clave}")
        r = procesar(db, OPOSICIONES[clave]["coleccion_temario"], aplicar=args.aplicar)
        informe[clave] = r
        print(f"{clave}: {r['fichas']} fichas, {r['afectadas']} con guiones blandos ({r['guiones']} guiones, {r['caracteres']} caracteres), "
              f"{len(r['omitidas_por_seguridad'])} omitidas por seguridad" + (" -> LIMPIADAS" if args.aplicar else " (vista previa)"), flush=True)
    with open("preview_limpiar_guiones_blandos_temario.json", "w", encoding="utf-8") as f:
        json.dump(informe, f, ensure_ascii=False, indent=1)
    print(json.dumps({k: {"ejemplos": v["ejemplos"][:2], "omitidas": v["omitidas_por_seguridad"][:5]} for k, v in informe.items()}, ensure_ascii=False))


if __name__ == "__main__":
    main()
