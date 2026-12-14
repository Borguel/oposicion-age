"""Aplica a Firestore las explicaciones redactadas a mano (sin IA) de las preguntas
de exámenes oficiales de Justicia que tenían una explicación mínima.

Lee datos_examenes/justicia/explicaciones_manuales_<cuerpo>.json:
    {"explicaciones": {"<doc_id>": "A) ... B) ... C) ... D) ..."},
     "a_revisar":     {"<doc_id>": "motivo"}}

- «explicaciones»: actualiza SOLO `explicacion` y pone `explicacion_pendiente_revision`
  a False. Solo si el documento existe y sigue marcado como pendiente.
- «a_revisar»: la respuesta oficial choca con la ley vigente o hay dudas: la pregunta
  pasa a la zona «A revisar» del admin (activa False, estado_revision pendiente)
  y conserva la marca de explicación pendiente. Nunca se borra nada.

Uso: python aplicar_explicaciones_manuales.py <cuerpo> [--subir]
(sin --subir solo cuenta lo que se haría; no necesita credenciales de escritura
pero sí lee Firestore).
"""
import json
import os
import re
import sys
from pathlib import Path

import firebase_admin
from dotenv import load_dotenv
from firebase_admin import credentials, firestore

from oposiciones import coleccion_examenes_oficiales

load_dotenv()

CUERPOS = {"gestion": "GESTION_PROCESAL", "auxilio": "AUXILIO_JUDICIAL",
           "tramitacion": "TRAMITACION_PROCESAL"}
CARPETA = Path(__file__).parent / "datos_examenes" / "justicia"
_PATRON = {letra: re.compile(rf"(?:^|\s){letra}\)") for letra in "ABCD"}


def validar_explicacion(texto):
    """Devuelve la lista de problemas (vacía = válida)."""
    problemas = []
    if not isinstance(texto, str) or len(texto.strip()) < 120:
        return ["demasiado corta"]
    for letra, patron in _PATRON.items():
        if not patron.search(texto):
            problemas.append(f"falta {letra})")
    if len(texto) > 3500:
        problemas.append("demasiado larga")
    return problemas


def cargar_fichero(cuerpo):
    ruta = CARPETA / f"explicaciones_manuales_{cuerpo}.json"
    if not ruta.exists():
        return {}, {}
    datos = json.loads(ruta.read_text(encoding="utf-8"))
    return datos.get("explicaciones", {}), datos.get("a_revisar", {})


def _db():
    if not firebase_admin._apps:
        cred_json = os.getenv("FIREBASE_CREDENTIALS_JSON")
        cred = credentials.Certificate(json.loads(cred_json) if cred_json
                                       else os.getenv("FIREBASE_KEY_PATH", "clave-firebase.json"))
        firebase_admin.initialize_app(cred)
    return firestore.client()


def main(cuerpo, subir=False):
    if cuerpo not in CUERPOS:
        print(f"Cuerpo desconocido: {cuerpo}")
        return 2
    explicaciones, a_revisar = cargar_fichero(cuerpo)
    malas = {i: validar_explicacion(t) for i, t in explicaciones.items() if validar_explicacion(t)}
    if malas:
        for i, p in malas.items():
            print(f"INVÁLIDA {i}: {', '.join(p)}")
        return 1
    solapadas = set(explicaciones) & set(a_revisar)
    if solapadas:
        print(f"Ids en las dos listas: {sorted(solapadas)[:5]}")
        return 1
    db = _db()
    col = db.collection(coleccion_examenes_oficiales(CUERPOS[cuerpo]))
    escritos = revisar = saltados = 0
    lote = db.batch()
    pendientes_lote = 0
    for doc_id, texto in explicaciones.items():
        ref = col.document(doc_id)
        snap = ref.get()
        d = snap.to_dict() if snap.exists else None
        if not d or d.get("tipo") != "pregunta":
            print(f"SALTADA (no existe o no es pregunta): {doc_id}")
            saltados += 1
            continue
        if not d.get("explicacion_pendiente_revision"):
            print(f"SALTADA (ya no está pendiente): {doc_id}")
            saltados += 1
            continue
        escritos += 1
        if subir:
            lote.update(ref, {"explicacion": texto.strip(), "explicacion_pendiente_revision": False})
            pendientes_lote += 1
    for doc_id, motivo in a_revisar.items():
        ref = col.document(doc_id)
        snap = ref.get()
        if not snap.exists:
            print(f"SALTADA (no existe): {doc_id}")
            saltados += 1
            continue
        revisar += 1
        if subir:
            lote.update(ref, {"activa": False, "estado_revision": "pendiente",
                              "motivo_revision": str(motivo)[:400]})
            pendientes_lote += 1
    if subir and pendientes_lote:
        if pendientes_lote > 500:
            raise SystemExit("Más de 500 operaciones: partir el fichero")
        lote.commit()
    print(f"{cuerpo}: explicaciones a escribir {escritos}, a «A revisar» {revisar}, saltadas {saltados}"
          f"{'' if subir else ' (vista previa, no se ha escrito nada)'}")
    return 0


if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    sys.exit(main(args[0] if args else "", "--subir" in sys.argv))
