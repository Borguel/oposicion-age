"""Guarda `titulo_corto` en los documentos de tema de Firestore (ver
especificaciones_temario/titulos_cortos.py). Solo añade ese campo (update): no toca
`titulo` (enunciado oficial) ni las fichas. Idempotente.

Uso:  python aplicar_titulos_cortos.py            # vista previa
      python aplicar_titulos_cortos.py --subir
"""
import json
import os
import sys

import firebase_admin
from dotenv import load_dotenv
from firebase_admin import credentials, firestore

from especificaciones_temario.titulos_cortos import todos
from oposiciones import coleccion_temario

load_dotenv()


def main(subir):
    if not firebase_admin._apps:
        cred_json = os.getenv("FIREBASE_CREDENTIALS_JSON")
        cred = credentials.Certificate(json.loads(cred_json) if cred_json
                                       else os.getenv("FIREBASE_KEY_PATH", "clave-firebase.json"))
        firebase_admin.initialize_app(cred)
    db = firestore.client()
    total = 0
    for opos, titulos in todos().items():
        col = coleccion_temario(opos)
        existentes = {}
        for bloque in db.collection(col).stream():
            for tema in db.collection(col).document(bloque.id).collection("temas").stream():
                existentes[f"{bloque.id}/{tema.id}"] = tema.to_dict() or {}
        faltan = [k for k in titulos if k not in existentes]
        sobran = [k for k in existentes if k not in titulos]
        cambios = [k for k in titulos if k in existentes and existentes[k].get("titulo_corto") != titulos[k]]
        print(f"[{opos}] temas en Firestore: {len(existentes)} · con título corto previsto: {len(titulos)} · "
              f"a escribir: {len(cambios)} · sin tema en Firestore: {faltan} · sin título corto: {sobran}")
        if subir:
            for k in cambios:
                bloque, tema = k.split("/")
                db.collection(col).document(bloque).collection("temas").document(tema).update({"titulo_corto": titulos[k]})
            total += len(cambios)
    print(f"{'Escritos' if subir else 'A escribir (vista previa)'}: {total if subir else 'ver arriba'}")
    return 0


if __name__ == "__main__":
    sys.exit(main("--subir" in sys.argv))
