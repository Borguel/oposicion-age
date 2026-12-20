"""LIMPIEZA de las cabeceras y pies de página del PDF de origen («NORMATIVA PARA INGRESO EN EL CUERPO DE GESTIÓN DE LA ADMINISTRACIÓN
CIVIL DEL ESTADO / § 2 Constitución Española / – 12 –») que quedaron colados en mitad del texto de las fichas guardadas (sobre todo GACE).
No son texto de la norma y rompen las frases. Ver `boe_texto.quitar_cabeceras_pdf`.

Garantías: --preview no escribe (deja `preview_limpiar_cabeceras_pdf_temario.json`); --aplicar guarda la ficha original en
`backup_limpieza_cabeceras_temario` y solo cambia `texto`. Una ficha que perdería más de un 20 % o quedaría vacía no se toca.
USO:  python limpiar_cabeceras_pdf_temario.py --preview | --aplicar [--oposiciones GACE,AGE]
"""
import argparse
import json
import sys
from datetime import datetime

import boe_texto
import cargar_temario_gace_iii1 as base
from limpiar_notas_temario import recorrer
from oposiciones import OPOSICIONES

COL_BACKUP = "backup_limpieza_cabeceras_temario"
MAX_REDUCCION = 0.2
EXCLUIDAS = {"METRO"}


def n_cabeceras(texto):
    t = texto or ""
    return len(boe_texto._CABECERA_PDF.findall(t)) + len(boe_texto._LINEA_PARAGRAFO.findall(t)) + len(boe_texto._LINEA_PAGINA.findall(t))


def analizar_texto(texto):
    """(texto_limpio, n_cabeceras). Si no hay cabeceras, devuelve el texto sin tocar."""
    n = n_cabeceras(texto)
    return (boe_texto.quitar_cabeceras_pdf(texto), n) if n else (texto, 0)


def es_seguro(original, limpio):
    return bool(limpio.strip()) and len(limpio) >= len(original) * (1 - MAX_REDUCCION)


def procesar(db, coleccion, aplicar=False):
    informe = {"fichas": 0, "afectadas": 0, "cabeceras": 0, "caracteres": 0, "omitidas_por_seguridad": [], "ejemplos": []}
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
        informe["cabeceras"] += n
        informe["caracteres"] += len(original) - len(limpio)
        if len(informe["ejemplos"]) < 4:
            i = original.find("NORMATIVA PARA")
            informe["ejemplos"].append({"ficha": ruta, "antes": original[max(i - 60, 0):i + 200] if i >= 0 else original[:200]})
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
        print(f"{clave}: {r['fichas']} fichas, {r['afectadas']} con cabeceras ({r['cabeceras']} cabeceras, {r['caracteres']} caracteres), "
              f"{len(r['omitidas_por_seguridad'])} omitidas por seguridad" + (" -> LIMPIADAS" if args.aplicar else " (vista previa)"), flush=True)
    with open("preview_limpiar_cabeceras_pdf_temario.json", "w", encoding="utf-8") as f:
        json.dump(informe, f, ensure_ascii=False, indent=1)
    print(json.dumps({k: {"ejemplos": v["ejemplos"][:2], "omitidas": v["omitidas_por_seguridad"][:5]} for k, v in informe.items()}, ensure_ascii=False))


if __name__ == "__main__":
    main()
