"""LIMPIEZA de las notas de «historia legislativa» que el BOE incrusta en el texto consolidado y que quedaron en las fichas ya
guardadas del temario («Se modifica el apartado 2 por el art. 128.1 del Real Decreto-ley 6/2023… Ref. BOE-A-…»).
No son texto de la norma y no sirven para estudiar. Solo se quitan líneas que EMPIEZAN como una de esas notas
(`boe_texto.quitar_notas_consolidadas`), el articulado no se toca.

Garantías: --preview no escribe nada y deja `preview_limpiar_notas_temario.json` (por oposición: fichas afectadas, líneas y
caracteres que se quitarían, ejemplos); --aplicar guarda antes cada ficha original en `backup_limpieza_notas_temario` y solo
cambia el campo `texto`. Una ficha cuyo texto se reduciría más de un 50 % o quedaría vacío NO se toca y se lista para revisarla.
Las preguntas ya generadas no se tocan.

USO:  python limpiar_notas_temario.py --preview | --aplicar [--oposiciones AGE,GACE]
"""
import argparse
import json
import sys
from datetime import datetime

import boe_texto
import cargar_temario_gace_iii1 as base
from oposiciones import OPOSICIONES

COL_BACKUP = "backup_limpieza_notas_temario"
MAX_REDUCCION = 0.5  # una ficha que perdería más de esta fracción de su texto se deja sin tocar (revisión manual)


def analizar_texto(texto):
    """(texto_limpio, lineas_quitadas) de una ficha."""
    texto = texto or ""
    limpio = boe_texto.quitar_notas_consolidadas(texto, conservar_efecto_pendiente=True)
    quitadas = [ln.strip() for ln in texto.split("\n") if ln.strip() and boe_texto.es_nota_consolidada(ln, conservar_efecto_pendiente=True)]
    return limpio, quitadas


def notas_conservadas(texto):
    """Líneas que parecen nota pero avisan de un efecto pendiente: se conservan y se listan en la vista previa."""
    return [ln.strip() for ln in (texto or "").split("\n")
            if boe_texto.es_nota_consolidada(ln) and not boe_texto.es_nota_consolidada(ln, conservar_efecto_pendiente=True)]


def es_seguro(original, limpio):
    """El cambio solo se aplica si queda texto y no se pierde más de MAX_REDUCCION del original."""
    return bool(limpio.strip()) and len(limpio) >= len(original) * (1 - MAX_REDUCCION)


def recorrer(db, coleccion):
    """Genera (bloque_id, tema_id, ref_ficha, id_ficha, datos) de todas las fichas de una colección de temario."""
    # Cada nivel se lee ENTERO antes de recorrerlo: un stream de Firestore abierto mientras se escribe durante minutos acaba en
    # DEADLINE_EXCEEDED (visto con GACE, 2.489 fichas).
    for bloque in list(db.collection(coleccion).stream()):
        for tema in list(bloque.reference.collection("temas").stream()):
            for ficha in list(tema.reference.collection("subbloques").stream()):
                yield bloque.id, tema.id, ficha.reference, ficha.id, ficha.to_dict() or {}


def procesar(db, coleccion, aplicar=False):
    informe = {"fichas": 0, "afectadas": 0, "lineas": 0, "caracteres": 0, "omitidas_por_seguridad": [], "ejemplos": [], "conservadas": 0, "ejemplos_conservadas": [], "por_tema": {}, "abiertas": 0, "ejemplos_abiertas": []}
    fecha = datetime.utcnow().isoformat()
    for bloque, tema, ref, fid, datos in recorrer(db, coleccion):
        informe["fichas"] += 1
        original = datos.get("texto") or ""
        limpio, quitadas = analizar_texto(original)
        for ln_cons in notas_conservadas(original):
            informe["conservadas"] += 1
            if len(informe["ejemplos_conservadas"]) < 8:
                informe["ejemplos_conservadas"].append({"ficha": f"{bloque}/{tema}/{fid}", "linea": ln_cons[:260]})
        if not quitadas or limpio == original.strip():
            continue
        ruta = f"{bloque}/{tema}/{fid}"
        # notas que acaban en «Redacción anterior: "» (la redacción vieja iba en párrafos aparte): se anota qué hay justo después para comprobar que no queda texto suelto
        lineas_orig = original.split("\n")
        for k, ln_orig in enumerate(lineas_orig):
            if ln_orig.rstrip().endswith('Redacción anterior: "') and boe_texto.es_nota_consolidada(ln_orig, conservar_efecto_pendiente=True):
                informe["abiertas"] += 1
                if len(informe["ejemplos_abiertas"]) < 6:
                    siguiente = next((x.strip() for x in lineas_orig[k + 1:] if x.strip()), "")
                    informe["ejemplos_abiertas"].append({"ficha": ruta, "siguiente": siguiente[:200]})
        if not es_seguro(original, limpio):
            informe["omitidas_por_seguridad"].append({"ficha": ruta, "antes": len(original), "despues": len(limpio)})
            continue
        informe["afectadas"] += 1
        informe["lineas"] += len(quitadas)
        informe["caracteres"] += len(original) - len(limpio)
        informe["por_tema"][f"{bloque}/{tema}"] = informe["por_tema"].get(f"{bloque}/{tema}", 0) + 1
        if len(informe["ejemplos"]) < 6:
            informe["ejemplos"].append({"ficha": ruta, "lineas_quitadas": [ln[:200] for ln in quitadas[:3]]})
        if aplicar:
            db.collection(COL_BACKUP).document(f"{coleccion}__{bloque}__{tema}__{fid}".replace(" ", "_").replace("/", "_")).set(
                {"coleccion": coleccion, "bloque": bloque, "tema": tema, "sub": fid, "datos": datos, "fecha": fecha})
            ref.update({"texto": limpio})
    return informe


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--preview", action="store_true")
    ap.add_argument("--aplicar", action="store_true")
    ap.add_argument("--oposiciones", default="", help="Claves separadas por comas (por defecto todas)")
    args = ap.parse_args()
    if not (args.preview or args.aplicar):
        sys.exit("Indica --preview o --aplicar.")
    db = base._db()
    if db is None:
        sys.exit("Sin credenciales de Firebase.")
    claves = [c.strip() for c in args.oposiciones.split(",") if c.strip()] or list(OPOSICIONES)
    desconocidas = [c for c in claves if c not in OPOSICIONES]
    if desconocidas:
        sys.exit(f"Oposiciones desconocidas: {desconocidas}")
    informe = {}
    for clave in claves:
        coleccion = OPOSICIONES[clave]["coleccion_temario"]
        informe[clave] = {"coleccion": coleccion, **procesar(db, coleccion, aplicar=args.aplicar)}
        r = informe[clave]
        print(f"{clave}: {r['fichas']} fichas, {r['afectadas']} con notas ({r['lineas']} líneas, {r['caracteres']} caracteres), "
              f"{len(r['omitidas_por_seguridad'])} omitidas por seguridad, {r['conservadas']} notas conservadas por efecto pendiente, {r['abiertas']} acaban en «Redacción anterior: \"»" + (" -> LIMPIADAS" if args.aplicar else " (vista previa)"))
    with open("preview_limpiar_notas_temario.json", "w", encoding="utf-8") as f:
        json.dump(informe, f, ensure_ascii=False, indent=2)
    print(json.dumps({k: {"conservadas": v["ejemplos_conservadas"], "omitidas": v["omitidas_por_seguridad"][:10], "abiertas": v["ejemplos_abiertas"]} for k, v in informe.items()}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
