"""Añade el contenido sobre «Asistentes de inteligencia artificial en el puesto
de trabajo. Uso responsable y riesgos» (convocatoria 2026, BOE-A-2026-24839) a
los temas de Internet de Auxiliar (bloque_02/tema_12) y Administrativo
(bloque_06/tema_08).

ADITIVO e IDEMPOTENTE: solo
  - actualiza el campo `titulo` de esos dos temas al enunciado oficial 2026, y
  - escribe 4 fichas con id fijo (`sub_ia_001..004`).
Nunca borra ni modifica las fichas existentes (`sub_div_*`), no crea temas que
no existan y no toca ningún otro bloque ni oposición (GACE se hace en la fase
de renumeración del bloque IV). Repetirlo no duplica nada.

El texto está en `contenido_ia_puesto_trabajo.py` (contenido original).

USO:
  python cargar_temario_ia.py --preview   # solo lee Firestore (si hay credenciales) y escribe el informe
  python cargar_temario_ia.py --subir     # escribe de verdad

Variables de entorno: FIREBASE_CREDENTIALS_JSON (o FIREBASE_KEY_PATH).
"""
import argparse
import json
import os
import sys

from contenido_ia_puesto_trabajo import FICHAS_AUX_AGE, TITULO_TEMA_AUX_AGE
from oposiciones import coleccion_temario

DESTINOS = [
    {"op": "AUXILIAR", "bloque_id": "bloque_02", "tema_id": "tema_12"},
    {"op": "AGE", "bloque_id": "bloque_06", "tema_id": "tema_08"},
]
RUTA_PREVIEW = "preview_cargar_temario_ia.json"


def _db():
    import firebase_admin
    from firebase_admin import credentials, firestore

    if not firebase_admin._apps:
        cred_json = os.getenv("FIREBASE_CREDENTIALS_JSON")
        if cred_json:
            cred = credentials.Certificate(json.loads(cred_json))
        else:
            ruta = os.getenv("FIREBASE_KEY_PATH", "clave-firebase.json")
            if not os.path.exists(ruta):
                return None
            cred = credentials.Certificate(ruta)
        firebase_admin.initialize_app(cred)
    return firestore.client()


def _refs(db, destino):
    coleccion = coleccion_temario(destino["op"])
    tema = (db.collection(coleccion).document(destino["bloque_id"])
              .collection("temas").document(destino["tema_id"]))
    return coleccion, tema


def validar_fichas(fichas):
    ids = [f["id"] for f in fichas]
    if len(ids) != len(set(ids)):
        raise ValueError("Ids de ficha duplicados")
    for f in fichas:
        if not f["id"].startswith("sub_ia_") or not f["titulo"].strip() or len(f["texto"]) < 500:
            raise ValueError(f"Ficha inválida: {f['id']}")


def informe(db):
    filas = []
    for d in DESTINOS:
        fila = {**d, "coleccion": coleccion_temario(d["op"]), "titulo_nuevo": TITULO_TEMA_AUX_AGE,
                "fichas_nuevas": [{"id": f["id"], "titulo": f["titulo"], "caracteres": len(f["texto"])}
                                  for f in FICHAS_AUX_AGE]}
        if db is not None:
            _, tema = _refs(db, d)
            snap = tema.get()
            fila["existe"] = snap.exists
            fila["titulo_actual"] = (snap.to_dict() or {}).get("titulo") if snap.exists else None
            existentes = [s.id for s in tema.collection("subbloques").stream()]
            fila["fichas_existentes"] = len(existentes)
            fila["ya_cargadas"] = sorted(i for i in existentes if i.startswith("sub_ia_"))
        filas.append(fila)
    return filas


def subir(db):
    for d in DESTINOS:
        coleccion, tema = _refs(db, d)
        snap = tema.get()
        if not snap.exists:
            raise SystemExit(f"❌ {coleccion}/{d['bloque_id']}/{d['tema_id']} no existe: no se crea nada.")
        if "internet" not in (snap.to_dict() or {}).get("titulo", "").lower():
            raise SystemExit(f"❌ {coleccion}/{d['bloque_id']}/{d['tema_id']} no parece el tema de Internet "
                             f"({(snap.to_dict() or {}).get('titulo')!r}): abortado.")
        tema.update({"titulo": TITULO_TEMA_AUX_AGE})
        for f in FICHAS_AUX_AGE:
            tema.collection("subbloques").document(f["id"]).set({
                "titulo": f["titulo"][:120],
                "texto": f["texto"],
                "fuente": "Contenido original de la plataforma",
            })
        print(f"✅ {coleccion}/{d['bloque_id']}/{d['tema_id']}: título actualizado y {len(FICHAS_AUX_AGE)} fichas escritas.")


def main():
    ap = argparse.ArgumentParser(description="Añadir fichas de IA en el puesto de trabajo (Auxiliar y Administrativo).")
    ap.add_argument("--preview", action="store_true")
    ap.add_argument("--subir", action="store_true")
    args = ap.parse_args()
    if not args.preview and not args.subir:
        print("Indica --preview o --subir.")
        sys.exit(1)
    validar_fichas(FICHAS_AUX_AGE)
    db = _db()
    filas = informe(db)
    with open(RUTA_PREVIEW, "w", encoding="utf-8") as f:
        json.dump(filas, f, ensure_ascii=False, indent=2)
    for fila in filas:
        print(f"• {fila['coleccion']}/{fila['bloque_id']}/{fila['tema_id']}: "
              f"existe={fila.get('existe', '?')} título actual={fila.get('titulo_actual')!r} "
              f"fichas existentes={fila.get('fichas_existentes', '?')} ya cargadas={fila.get('ya_cargadas', [])}")
    print(f"📋 Informe en {RUTA_PREVIEW}. Fichas nuevas por tema: {len(FICHAS_AUX_AGE)}.")
    if args.subir:
        if db is None:
            raise SystemExit("❌ Sin credenciales de Firebase.")
        subir(db)


if __name__ == "__main__":
    main()
