"""Aplica a Firestore las decisiones tomadas a mano sobre las preguntas de exámenes oficiales de Justicia
que estaban en «A revisar» (revisadas contra el texto consolidado del BOE, sin IA).

Lee datos_examenes/justicia/revision_a_revisar_<cuerpo>.json:
    {"decisiones": {"<doc_id>": {"accion": "publicar|descartar|mantener", "nota": "...",
                                 "pregunta_inicio": "...", "respuesta_original": "B",
                                 "explicacion": "A) ... B) ... C) ... D) ...",      # solo publicar
                                 "opciones": {"B": "texto"},                      # opcional (reformulación)
                                 "respuesta_correcta": "A"}}}                     # opcional (reformulación)

- publicar: activa True, estado_revision «aprobada», explicación nueva. Si cambia la respuesta o una opción se
  guardan los originales (`respuesta_original`, `opciones_originales`).
- descartar: activa False, estado_revision «descartada», con el motivo. Nunca se borra nada.
- mantener: la pregunta sigue en «A revisar» y solo se actualiza el motivo.
Solo toca documentos que sigan en estado «pendiente» y cuyo enunciado y respuesta coincidan con los esperados.

Uso: python aplicar_revision_a_revisar.py <cuerpo> [--subir]   (sin --subir solo cuenta lo que haría)."""
import json
import os
import re
import sys
from pathlib import Path

CUERPOS = {"gestion": "GESTION_PROCESAL", "auxilio": "AUXILIO_JUDICIAL", "tramitacion": "TRAMITACION_PROCESAL"}
CARPETA = Path(__file__).parent / "datos_examenes" / "justicia"
ACCIONES = ("publicar", "descartar", "mantener")
LETRAS = "ABCD"
_PATRON = {letra: re.compile(rf"(?:^|\s){letra}\)") for letra in LETRAS}


def validar_explicacion(texto):
    problemas = []
    if not isinstance(texto, str) or len(texto.strip()) < 120:
        return ["demasiado corta"]
    for letra, patron in _PATRON.items():
        if not patron.search(texto):
            problemas.append(f"falta {letra})")
    if len(texto) > 3500:
        problemas.append("demasiado larga")
    return problemas


def validar_decision(doc_id, d):
    """Lista de problemas de una decisión (vacía = válida)."""
    problemas = []
    if d.get("accion") not in ACCIONES:
        return [f"{doc_id}: acción desconocida {d.get('accion')!r}"]
    if not str(d.get("nota", "")).strip():
        problemas.append(f"{doc_id}: falta la nota/motivo")
    if not d.get("pregunta_inicio") or d.get("respuesta_original") not in tuple(LETRAS):
        problemas.append(f"{doc_id}: faltan pregunta_inicio / respuesta_original (comprobación de seguridad)")
    if d["accion"] == "publicar":
        problemas += [f"{doc_id}: explicación {p}" for p in validar_explicacion(d.get("explicacion"))]
        if "respuesta_correcta" in d and d["respuesta_correcta"] not in tuple(LETRAS):
            problemas.append(f"{doc_id}: respuesta_correcta no válida")
        for letra, texto in (d.get("opciones") or {}).items():
            if letra not in tuple(LETRAS) or not str(texto).strip():
                problemas.append(f"{doc_id}: opción {letra!r} no válida")
    elif any(k in d for k in ("explicacion", "opciones", "respuesta_correcta")):
        problemas.append(f"{doc_id}: solo «publicar» puede cambiar explicación, opciones o respuesta")
    return problemas


def cargar_fichero(cuerpo):
    ruta = CARPETA / f"revision_a_revisar_{cuerpo}.json"
    return json.loads(ruta.read_text(encoding="utf-8")).get("decisiones", {}) if ruta.exists() else {}


def cambios_de(d, actual):
    """Campos de Firestore que hay que escribir para una decisión (actual = documento tal como está)."""
    nota = d["nota"].strip()[:600]
    if d["accion"] == "mantener":
        return {"motivo_revision": nota}
    if d["accion"] == "descartar":
        return {"activa": False, "estado_revision": "descartada", "motivo_revision": nota}
    cambios = {"activa": True, "estado_revision": "aprobada", "motivo_revision": nota, "nota_vigencia": nota,
               "explicacion": d["explicacion"].strip(), "explicacion_pendiente_revision": False,
               "revisar_vigencia": False}
    if "respuesta_correcta" in d and d["respuesta_correcta"] != actual.get("respuesta_correcta"):
        cambios["respuesta_correcta"] = d["respuesta_correcta"]
        cambios["respuesta_original"] = actual.get("respuesta_correcta", "")
    if d.get("opciones"):
        opciones = dict(actual.get("opciones") or {})
        cambios["opciones_originales"] = {k: opciones.get(k, "") for k in d["opciones"]}
        opciones.update(d["opciones"])
        cambios["opciones"] = opciones
    return cambios


def main(cuerpo, subir=False):
    if cuerpo not in CUERPOS:
        print(f"Cuerpo desconocido: {cuerpo}")
        return 2
    decisiones = cargar_fichero(cuerpo)
    problemas = [p for i, d in decisiones.items() for p in validar_decision(i, d)]
    if problemas:
        print("\n".join(problemas))
        return 1
    import firebase_admin
    from dotenv import load_dotenv
    from firebase_admin import credentials, firestore

    from oposiciones import coleccion_examenes_oficiales
    load_dotenv()
    if not firebase_admin._apps:
        cred_json = os.getenv("FIREBASE_CREDENTIALS_JSON")
        cred = credentials.Certificate(json.loads(cred_json) if cred_json
                                       else os.getenv("FIREBASE_KEY_PATH", "clave-firebase.json"))
        firebase_admin.initialize_app(cred)
    db = firestore.client()
    col = db.collection(coleccion_examenes_oficiales(CUERPOS[cuerpo]))
    lote, n_lote = db.batch(), 0
    cuenta = {a: 0 for a in ACCIONES}
    saltadas = 0
    for doc_id, d in decisiones.items():
        ref = col.document(doc_id)
        snap = ref.get()
        actual = snap.to_dict() if snap.exists else None
        if not actual or actual.get("tipo") != "pregunta":
            print(f"SALTADA (no existe o no es pregunta): {doc_id}")
            saltadas += 1
            continue
        if actual.get("estado_revision") != "pendiente":
            print(f"SALTADA (ya no está pendiente: {actual.get('estado_revision')!r}): {doc_id}")
            saltadas += 1
            continue
        inicio = re.sub(r"\s+", " ", actual.get("pregunta") or "")[:70]
        if inicio != d["pregunta_inicio"] or actual.get("respuesta_correcta") != d["respuesta_original"]:
            print(f"SALTADA (el enunciado o la respuesta no coinciden con lo revisado): {doc_id}")
            saltadas += 1
            continue
        cuenta[d["accion"]] += 1
        if subir:
            lote.update(ref, cambios_de(d, actual))
            n_lote += 1
    if subir and n_lote:
        if n_lote > 500:
            raise SystemExit("Más de 500 operaciones: partir el fichero")
        lote.commit()
    print(f"{cuerpo}: publicar {cuenta['publicar']}, descartar {cuenta['descartar']}, mantener {cuenta['mantener']}, "
          f"saltadas {saltadas}{'' if subir else ' (vista previa, no se ha escrito nada)'}")
    return 0


if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    sys.exit(main(args[0] if args else "", "--subir" in sys.argv))
