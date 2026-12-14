"""Revisa, contra el texto LEGAL VIGENTE de las fichas del temario, las preguntas
de exámenes oficiales de Justicia marcadas `revisar_vigencia` (mencionan órganos
que la Ley Orgánica 1/2025 transformó: juzgados -> secciones de los Tribunales
de Instancia, etc.). SOLO LEE (Firestore y DeepSeek); no escribe nada.

Para cada pregunta, la IA compara la respuesta oficial con el texto vigente del
tema y devuelve un veredicto; la decisión final (vigente/obsoleta) la toma una
persona y se guarda en datos_examenes/justicia/vigencia_<cuerpo>.json.

Uso:  python revisar_vigencia_justicia.py
      python revisar_vigencia_justicia.py --volcar-dudosas [--cuerpo OPOSICION]   (sin IA: imprime cada pregunta
      «dudosa» con el texto legal vigente de las fichas, para decidirla a mano)
"""
import json
import os
import re
import sys
from concurrent.futures import ThreadPoolExecutor

import firebase_admin
from dotenv import load_dotenv
from firebase_admin import credentials, firestore

import cargar_examen_oficial_justicia as carga
from deepseek_utils import call_deepseek_api
from oposiciones import coleccion_temario
from regenerar_explicaciones_examenes_oficiales import _subbloques_del_tema, _texto_legal_para_pregunta

load_dotenv()

OPOSICION = {"examenes_oficiales_GESTION_PROCESAL": "GESTION_PROCESAL",
             "examenes_oficiales_TRAMITACION_PROCESAL": "TRAMITACION_PROCESAL",
             "examenes_oficiales_AUXILIO_JUDICIAL": "AUXILIO_JUDICIAL"}


def _init():
    if not firebase_admin._apps:
        cred_json = os.getenv("FIREBASE_CREDENTIALS_JSON")
        cred = credentials.Certificate(json.loads(cred_json) if cred_json
                                       else os.getenv("FIREBASE_KEY_PATH", "clave-firebase.json"))
        firebase_admin.initialize_app(cred)
    return firestore.client()


def _prompt(d, texto_legal, general=False):
    opciones = "\n".join(f"{k}) {v}" for k, v in d["opciones"].items())
    cabecera = (
        "Una pregunta de un examen oficial de 2017-2022 se redactó con la normativa de entonces, antes de reformas "
        "como la Ley 8/2021 (capacidad jurídica), la LO 8/2021, la Ley 4/2023, el RDL 6/2023 (digitalización), la Ley "
        "Orgánica 1/2025 (Tribunales de Instancia, que sustituye los juzgados por Secciones) y otras. Con el TEXTO LEGAL "
        "VIGENTE que sigue, decide si la respuesta oficial SIGUE siendo correcta con la norma actual."
    ) if general else (
        "Una pregunta de un examen oficial de 2024-2025 se redactó antes de la Ley Orgánica 1/2025, de medidas en "
        "materia de eficiencia del Servicio Público de Justicia, que sustituye los juzgados por Secciones de los "
        "Tribunales de Instancia. Con el TEXTO LEGAL VIGENTE que sigue, decide si la respuesta oficial SIGUE siendo "
        "correcta con la norma actual."
    )
    return (
        "Eres letrado de la Administración de Justicia. " + cabecera + "\n\n"
        f"TEXTO LEGAL VIGENTE:\n{texto_legal or '(no disponible: usa solo la pregunta y decide «dudosa» si no puedes afirmarlo)'}\n\n"
        f"PREGUNTA: {d['pregunta']}\n{opciones}\nRespuesta oficial: {d['respuesta_correcta']}\n\n"
        'Responde SOLO con JSON: {"veredicto": "vigente" | "obsoleta" | "dudosa", "motivo": "una frase con el '
        'artículo que lo justifica"}. «vigente» = la respuesta sigue siendo la correcta con el texto actual '
        "(aunque cambie el nombre del órgano); «obsoleta» = el texto actual da otra respuesta o la opción ya no "
        "existe; «dudosa» = el texto aportado no permite afirmarlo."
    )


def volcar_dudosas(cuerpo=None):
    """Solo lectura y SIN IA: una línea JSON por pregunta dudosa con el texto legal recuperado de las fichas."""
    db = _init()
    n = 0
    for col, doc_id, d in carga.construir_documentos():
        if d.get("tipo") != "pregunta" or d.get("anulada") or d.get("activa"):
            continue
        nota = d.get("nota_vigencia") or ""
        if d.get("estado_revision") != "pendiente" or not nota or nota.startswith("Revisada"):
            continue
        if cuerpo and col != f"examenes_oficiales_{cuerpo}":
            continue
        sub = _subbloques_del_tema(db, OPOSICION[col], d.get("tema_id"))
        texto = _texto_legal_para_pregunta(sub, d["pregunta"], d["opciones"]) if sub else ""
        # Lista (no dict): GitHub enmascara las llaves del log.
        print("DUDOSA " + json.dumps([doc_id, d["pregunta"], [d["opciones"].get(k, "") for k in "ABCD"],
                                      d["respuesta_correcta"], d.get("tema_id"), nota[:160], (texto or "")[:3500]],
                                     ensure_ascii=False))
        n += 1
    print(f"Dudosas volcadas: {n}")
    return 0


def main(general=None, cuerpo=None):
    """general: expresión regular sobre la convocatoria (p. ej. «^JUS/»): revisa TODAS las preguntas de esas
    convocatorias antiguas, no solo las afectadas por la LO 1/2025."""
    db = _init()
    if general:
        docs = [(c, i, d) for c, i, d in carga.construir_documentos()
                if d.get("tipo") == "pregunta" and not d.get("anulada") and re.search(general, d.get("convocatoria", ""))
                and (not cuerpo or c == f"examenes_oficiales_{cuerpo}")
                # ya decididas (vigente → activa; obsoleta → descartada): no se vuelven a pagar a la IA
                and not d.get("activa") and d.get("estado_revision") != "descartada"]
    else:
        docs = [(c, i, d) for c, i, d in carga.construir_documentos() if d.get("revisar_vigencia")]
    print(f"Preguntas a revisar: {len(docs)}")

    def revisar(item):
        col, doc_id, d = item
        opos = OPOSICION[col]
        sub = _subbloques_del_tema(db, opos, d.get("tema_id"))
        texto = _texto_legal_para_pregunta(sub, d["pregunta"], d["opciones"]) if sub else None
        r = None
        for intento in range(3):  # el modelo de razonamiento a veces agota los tokens pensando y devuelve vacío
            bruto = call_deepseek_api(messages=[{"role": "user", "content": _prompt(d, texto, bool(general))}], temperature=0.0,
                                      max_tokens=6000, response_format_json=True, model="deepseek-v4-pro",
                                      thinking_enabled=True, contexto=f"vigencia {doc_id}")
            try:
                limpio = re.sub(r"^```(?:json)?|```$", "", (bruto or "").strip(), flags=re.MULTILINE).strip()
                r = json.loads(limpio)
                break
            except (TypeError, ValueError):
                r = {"veredicto": "dudosa", "motivo": f"respuesta no interpretable: {(bruto or '')[:120]!r}"}
        return doc_id, d, bool(texto), r

    with ThreadPoolExecutor(max_workers=3) as pool:
        for doc_id, d, con_texto, r in pool.map(revisar, docs):
            motivo = re.sub(r"\s+", " ", str(r.get("motivo", "")))[:230]
            print(f"{doc_id} | {r.get('veredicto')} | texto={'sí' if con_texto else 'no'} | {motivo}")
    return 0


if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("--general", help="regex de convocatoria: revisa todas sus preguntas (p. ej. '^JUS/')")
    ap.add_argument("--cuerpo", help="solo esta oposición (p. ej. AUXILIO_JUDICIAL)")
    ap.add_argument("--volcar-dudosas", action="store_true", help="sin IA: vuelca las dudosas con su texto legal")
    a = ap.parse_args()
    sys.exit(volcar_dudosas(a.cuerpo) if a.volcar_dudosas else main(a.general, a.cuerpo))
