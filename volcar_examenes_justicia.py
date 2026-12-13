"""Vuelca (solo lectura) las preguntas de Justicia ya cargadas en Firestore con su
explicación, para revisarlas a mano. Una línea JSON por pregunta en el log.
Uso: python volcar_examenes_justicia.py [OPOSICION]"""
import json
import os
import sys

import firebase_admin
from dotenv import load_dotenv
from firebase_admin import credentials, firestore

from oposiciones import coleccion_examenes_oficiales

load_dotenv()


def main(opos="GESTION_PROCESAL"):
    if not firebase_admin._apps:
        cred_json = os.getenv("FIREBASE_CREDENTIALS_JSON")
        cred = credentials.Certificate(json.loads(cred_json) if cred_json
                                       else os.getenv("FIREBASE_KEY_PATH", "clave-firebase.json"))
        firebase_admin.initialize_app(cred)
    db = firestore.client()
    for doc in db.collection(coleccion_examenes_oficiales(opos)).stream():
        d = doc.to_dict() or {}
        if d.get("tipo") != "pregunta":
            continue
        # Lista (no dict): GitHub enmascara las llaves del log porque el secreto de
        # Firebase es un JSON que empieza por "{".
        o = d.get("opciones") or {}
        print("VOLCADO " + json.dumps([doc.id, d.get("pregunta"), [o.get(k, "") for k in "ABCD"],
                                       d.get("respuesta_correcta"), d.get("explicacion", ""), d.get("tema_id"),
                                       d.get("activa"), d.get("nota_vigencia", "")], ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main(*(sys.argv[1:2] or [])))
