"""Cuenta (solo lectura) las preguntas de exámenes oficiales ACTIVAS por oposición, para las cifras de la web.

Una pregunta cuenta si es tipo «pregunta», no está desactivada (`activa` distinto de false) ni anulada. Las reservas no
cuentan salvo que estén activas. Imprime una línea `CONTEO {json}` con, por oposición, el total de preguntas activas y el
número de exámenes distintos. Las cifras se guardan a mano en frontend/assets/datos-preguntas.json (con la fecha) y un test
comprueba que la web coincide con ese fichero.

Uso: python contar_preguntas_oficiales.py   (necesita FIREBASE_CREDENTIALS_JSON o clave-firebase.json)
"""
import json
import os
from datetime import datetime, timezone

import firebase_admin
from dotenv import load_dotenv
from firebase_admin import credentials, firestore

from oposiciones import OPOSICIONES, coleccion_examenes_oficiales

load_dotenv()


def main():
    if not firebase_admin._apps:
        cred_json = os.getenv("FIREBASE_CREDENTIALS_JSON")
        cred = credentials.Certificate(json.loads(cred_json) if cred_json
                                       else os.getenv("FIREBASE_KEY_PATH", "clave-firebase.json"))
        firebase_admin.initialize_app(cred)
    db = firestore.client()
    resultado = {}
    for opos, datos in OPOSICIONES.items():
        if datos.get("oculta"):
            continue
        activas, examenes = 0, set()
        for doc in db.collection(coleccion_examenes_oficiales(opos)).stream():
            d = doc.to_dict() or {}
            if d.get("tipo", "pregunta") != "pregunta" or d.get("activa") is False or d.get("anulada"):
                continue
            activas += 1
            examenes.add(d.get("examen") or d.get("convocatoria") or "?")
        resultado[opos] = {"preguntas_activas": activas, "examenes": len(examenes)}
    # Lista, no dict en el log: GitHub enmascara las llaves del log si el secreto empieza por "{".
    print("CONTEO " + json.dumps({"fecha": datetime.now(timezone.utc).strftime("%Y-%m-%d"), "oposiciones": resultado},
                                 ensure_ascii=False))


if __name__ == "__main__":
    main()
