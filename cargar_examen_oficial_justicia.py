"""Carga en Firestore los exámenes oficiales de los Cuerpos Generales de
Justicia ya extraídos a `datos_examenes/justicia/*.json`
(ver extraer_examenes_justicia.py), en `examenes_oficiales_<OPOSICION>`.

Qué se carga
  * Primer ejercicio (test) y prueba adicional: un doc `tipo: "pregunta"` por
    pregunta (incluidas las de reserva, que son preguntas válidas), con
    `activa: false` si está anulada o pendiente de revisar su vigencia.
  * Segundo ejercicio (caso práctico): UN doc `tipo: "caso_practico"` por caso,
    con enunciado y sus preguntas; no entra en el Test Oficial porque las
    preguntas dependen del enunciado.
  * Tercer ejercicio: en Tramitación es un test de ofimática (se carga como preguntas); el de Gestión es de
    desarrollo y no se carga.

Ficheros de apoyo opcionales (misma carpeta):
  * temas_<cuerpo>.json        {clave: {"tema": "bloque_XX-tema_XX", ...}}
  * explicaciones_<cuerpo>.json {clave: "texto"}   (si falta, se deja vacío y
    se genera después con regenerar_explicaciones_examenes_oficiales.py)
  * vigencia_<cuerpo>.json     {clave: {"estado": "vigente"|"obsoleta", "nota": ""}}

Solo ESCRIBE si se pasa --subir (sin él, vista previa con recuentos).
Idempotente: usa merge, y no pisa `explicacion` ni `tema_id` si el fichero no
los trae.

Uso:
    python cargar_examen_oficial_justicia.py            # vista previa
    python cargar_examen_oficial_justicia.py --subir
"""
import argparse
import glob
import json
import os
import re
import sys

from extraer_examenes_justicia import clave_pregunta

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DIR_DATOS = os.path.join(BASE_DIR, "datos_examenes", "justicia")

OPOSICION_POR_CUERPO = {
    "gestion": "GESTION_PROCESAL",
    "tramitacion": "TRAMITACION_PROCESAL",
    "auxilio": "AUXILIO_JUDICIAL",
}
NOMBRE_CUERPO = {
    "gestion": "Gestión Procesal",
    "tramitacion": "Tramitación Procesal",
    "auxilio": "Auxilio Judicial",
}
TIPO_EXAMEN = {"ordinario": "ordinario", "incidencias": "incidencias", "adicional": "prueba adicional"}

# Menciones a órganos que la Ley Orgánica 1/2025 transformó (juzgados ->
# secciones de los Tribunales de Instancia): la respuesta oficial puede haber
# dejado de ser válida con la norma actual. Se revisan una a una antes de
# activarlas.
_VIGENCIA = re.compile(
    r"Juzgados?\s+(?:de\s+)?(?:Primera Instancia|Instrucci[oó]n|lo\s|Violencia|Mercantil|Menores|Vigilancia|Social|"
    r"Contencioso|Paz|Penal)|partidos? judiciales?|Audiencias? Provinciales?|Tribunal(?:es)? de Instancia|"
    r"Secci[oó]n(?:es)? de|Juzgados? de\b",
    re.IGNORECASE,
)


def _leer(ruta, defecto):
    if os.path.exists(ruta):
        with open(ruta, encoding="utf-8") as f:
            return json.load(f)
    return defecto


def _cuerpo_de(examen):
    return examen["cuerpo"].split()[0].lower().replace("á", "a").replace("ó", "o")


def nombre_examen(ex):
    base = f"{NOMBRE_CUERPO[_cuerpo_de(ex)]} {ex['convocatoria']} · "
    if ex["examen"] == "adicional":
        return base + "prueba adicional"
    if ex["ejercicio"] == "3":  # Tramitación: test de ofimática (Windows y Microsoft Office)
        return base + f"3er ejercicio · ofimática ({TIPO_EXAMEN[ex['examen']]})"
    return base + f"1er ejercicio ({TIPO_EXAMEN[ex['examen']]})"


def _id_base(ex):
    cuerpo = _cuerpo_de(ex)
    slug = re.sub(r"[^a-z0-9]+", "", ex["convocatoria"].lower().replace("/", "_"))
    return f"{cuerpo[:3]}_{slug}_{ex['examen'][:3]}_{ex['ejercicio'].lower()}"


def requiere_revision_vigencia(p):
    texto = p["pregunta"] + " " + " ".join(p["opciones"].values())
    return bool(_VIGENCIA.search(texto))


def construir_documentos(dir_datos=DIR_DATOS):
    """[(coleccion, doc_id, dict)] listo para escribir. Función pura (sin red)."""
    docs = []
    for cuerpo, opos in OPOSICION_POR_CUERPO.items():
        temas = _leer(os.path.join(dir_datos, f"temas_{cuerpo}.json"), {})
        explic = _leer(os.path.join(dir_datos, f"explicaciones_{cuerpo}.json"), {})
        vigen = _leer(os.path.join(dir_datos, f"vigencia_{cuerpo}.json"), {})
        coleccion = f"examenes_oficiales_{opos}"
        for ruta in sorted(glob.glob(os.path.join(dir_datos, f"justicia_{cuerpo}_*.json"))):
            ex = _leer(ruta, None)
            if ex["ejercicio"] == "2":
                # Un doc por caso práctico (Auxilio tiene 2 casos de ~20 preguntas; Gestión y Tramitación, 1).
                casos = ex.get("casos") or [{"num": None, "enunciado": ex["enunciado_caso"]}]
                for caso in casos:
                    docs.append((coleccion, f"{_id_base(ex)}_caso" + (f"{caso['num']}" if caso["num"] and len(casos) > 1 else ""), {
                        "tipo": "caso_practico",
                        "examen": nombre_examen(ex).replace("1er ejercicio", "2.º ejercicio (caso práctico)"),
                        "convocatoria": ex["convocatoria"],
                        "caso": caso["num"] or 1,
                        "enunciado": caso["enunciado"],
                        "preguntas": [
                            {k: p.get(k) for k in ("numero", "pregunta", "opciones", "respuesta_correcta", "reserva")}
                            for p in ex["preguntas"]
                            if not p["anulada"] and (caso["num"] is None or len(casos) == 1 or p.get("caso") == caso["num"])
                        ],
                        "activa": False,  # fuera de cualquier pool de tests
                    }))
                continue
            for p in ex["preguntas"]:
                k = clave_pregunta(ex, p["numero"])
                activa = not p["anulada"]
                doc = {
                    "tipo": "pregunta",
                    "examen": nombre_examen(ex),
                    "convocatoria": ex["convocatoria"],
                    "numero": p["numero"],
                    "pregunta": p["pregunta"],
                    "opciones": p["opciones"],
                    "respuesta_correcta": p["respuesta_correcta"] or "",
                    "reserva": bool(p["reserva"]),
                    "anulada": bool(p["anulada"]),
                    "psicotecnico": False,
                }
                if k in explic and explic[k]:
                    doc["explicacion"] = explic[k]
                if k in temas and temas[k].get("tema"):
                    doc["tema_id"] = temas[k]["tema"]
                # Convocatorias antiguas (JUS/…, 2017-2022): la ley ha cambiado mucho desde entonces, así que SOLO se publica
                # lo que una revisión de vigencia ha dado por vigente; el resto va a «A revisar».
                antigua = ex["convocatoria"].startswith("JUS/")
                if activa and (requiere_revision_vigencia(p) or antigua):
                    decision = vigen.get(k)
                    estado = (decision or {}).get("estado")
                    doc["revisar_vigencia"] = decision is None
                    if decision and decision.get("nota"):
                        doc["nota_vigencia"] = decision["nota"]
                    if estado == "obsoleta":
                        activa = False
                        doc["estado_revision"] = "descartada"
                        doc["motivo_revision"] = (decision.get("nota") or "Obsoleta por cambios normativos posteriores")[:300]
                    elif estado != "vigente":  # dudosa o aún sin revisar: no se publica, va a «A revisar»
                        activa = False
                        doc["estado_revision"] = "pendiente"
                        doc["motivo_revision"] = ((decision or {}).get("nota")
                                                  or ("Convocatoria antigua: vigencia sin revisar" if antigua
                                                      else "Vigencia sin revisar (LO 1/2025)"))[:300]
                if activa and "PROVISIONAL" in (ex.get("notas") or "").upper():
                    # Solo existe la plantilla provisional: las respuestas pueden cambiar al publicarse la definitiva.
                    activa = False
                    doc["estado_revision"] = "pendiente"
                    doc["motivo_revision"] = "Plantilla provisional: el Tribunal aún no ha publicado la definitiva"
                doc["activa"] = activa
                docs.append((coleccion, f"{_id_base(ex)}_{p['numero']:03d}", doc))
    return docs


def resumen(docs):
    por = {}
    for coleccion, _id, d in docs:
        r = por.setdefault((coleccion, d["examen"]), {"preguntas": 0, "activas": 0, "anuladas": 0, "reserva": 0,
                                                       "revisar_vigencia": 0, "sin_tema": 0, "casos": 0})
        if d["tipo"] == "caso_practico":
            r["casos"] += 1
            continue
        r["preguntas"] += 1
        r["activas"] += d["activa"]
        r["anuladas"] += d["anulada"]
        r["reserva"] += d["reserva"]
        r["revisar_vigencia"] += bool(d.get("revisar_vigencia"))
        r["sin_tema"] += "tema_id" not in d
    return por


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--subir", action="store_true")
    ap.add_argument("--datos", default=DIR_DATOS)
    args = ap.parse_args(argv)
    docs = construir_documentos(args.datos)
    for (coleccion, examen), r in sorted(resumen(docs).items()):
        print(f"{coleccion} | {examen}: " + ", ".join(f"{k}={v}" for k, v in r.items() if v or k == "preguntas"))
    print(f"TOTAL documentos: {len(docs)}")
    if not args.subir:
        print("Vista previa: no se ha escrito nada (usa --subir).")
        return 0

    import firebase_admin
    from dotenv import load_dotenv
    from firebase_admin import credentials, firestore

    load_dotenv()
    if not firebase_admin._apps:
        cred_json = os.getenv("FIREBASE_CREDENTIALS_JSON")
        cred = credentials.Certificate(json.loads(cred_json) if cred_json
                                       else os.getenv("FIREBASE_KEY_PATH", "clave-firebase.json"))
        firebase_admin.initialize_app(cred)
    db = firestore.client()
    lote, n = db.batch(), 0
    for coleccion, doc_id, d in docs:
        lote.set(db.collection(coleccion).document(doc_id), d, merge=True)
        n += 1
        if n % 400 == 0:
            lote.commit()
            lote = db.batch()
    lote.commit()
    print(f"Escritos {n} documentos.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
