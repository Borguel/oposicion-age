"""MUESTRA de preguntas generadas por el flujo verificado (generar -> verificar)
SOLO sobre las fichas de «asistentes de IA en el puesto de trabajo»
(`sub_ia_*`) de Auxiliar (b02/t12), Administrativo (b06/t08) y GACE (b04/t12).

Sirve para revisar a mano la calidad antes de publicar una práctica. NO escribe
en el banco de preguntas ni en ninguna otra colección: solo lee fichas y
produce un JSON.

USO:  python muestra_preguntas_ia.py --por-cuerpo 12
Necesita FIREBASE_CREDENTIALS_JSON y DEEPSEEK_API_KEY.
"""
import argparse
import json
import os
import threading
from concurrent.futures import ThreadPoolExecutor

OBJETIVOS = [
    {"oposicion": "AUXILIAR", "coleccion": "Temario Auxiliar", "tema": "bloque_02-tema_12"},
    {"oposicion": "AGE", "coleccion": "Temario AGE", "tema": "bloque_06-tema_08"},
    {"oposicion": "GACE", "coleccion": "Temario GACE", "tema": "bloque_04-tema_12"},
]
SALIDA = "muestra_preguntas_ia.json"


def _db():
    import firebase_admin
    from firebase_admin import credentials, firestore

    if not firebase_admin._apps:
        cred = credentials.Certificate(json.loads(os.environ["FIREBASE_CREDENTIALS_JSON"]))
        firebase_admin.initialize_app(cred)
    return firestore.client()


def muestra(db, objetivo, cantidad, paralelo=4):
    from generador_preguntas_verificado import _generar_pregunta_verificada
    from utils import obtener_subbloques_individuales
    from coste_ia import AcumuladorTokens

    subs = [s for s in obtener_subbloques_individuales(db, [objetivo["tema"]], coleccion=objetivo["coleccion"])
            if "-sub_ia_" in s["etiqueta"]]
    if not subs:
        raise SystemExit(f"Sin fichas sub_ia_* en {objetivo['coleccion']}/{objetivo['tema']}")
    acumulador = AcumuladorTokens()
    usados, aceptadas, lock = set(), set(), threading.Lock()

    def una(_):
        try:
            return _generar_pregunta_verificada(
                subs, objetivo["tema"], objetivo["oposicion"], usados, aceptadas, lock,
                on_usage=acumulador.add, db=None)
        except Exception as e:  # una pregunta que falla no tira la muestra
            return {"error": f"{type(e).__name__}: {str(e)[:200]}"}

    with ThreadPoolExecutor(max_workers=paralelo) as ex:
        resultados = list(ex.map(una, range(cantidad)))
    buenas = [r for r in resultados if r and "error" not in r]
    return {
        **objetivo, "fichas_usadas": [s["etiqueta"] for s in subs], "pedidas": cantidad,
        "aceptadas": len(buenas), "descartadas_o_error": cantidad - len(buenas),
        "tokens": {"entrada": acumulador.tin, "salida": acumulador.tout, "llamadas": acumulador.llamadas},
        "preguntas": buenas,
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--por-cuerpo", type=int, default=12)
    args = ap.parse_args()
    db = _db()
    informe = [muestra(db, o, args.por_cuerpo) for o in OBJETIVOS]
    with open(SALIDA, "w", encoding="utf-8") as f:
        json.dump(informe, f, ensure_ascii=False, indent=2)
    for i in informe:
        print(f"{i['oposicion']}: {i['aceptadas']}/{i['pedidas']} aceptadas, tokens {i['tokens']}")
    # También por el registro, para poder revisarlas sin descargar el artefacto.
    for i in informe:
        for n, q in enumerate(i["preguntas"], 1):
            fuentes = "; ".join(f"{f.get('ficha')}" for f in q.get("fuentes") or [])
            print(f"\n@@ {i['oposicion']} #{n} [{q.get('tipo_pregunta')}] fuentes: {fuentes}")
            print(f"P: {q.get('pregunta')}")
            for letra, texto in (q.get("opciones") or {}).items():
                print(f"  {letra}) {texto}")
            print(f"CORRECTA: {q.get('respuesta_correcta')}")
            print(f"EXPL: {q.get('explicacion')}")


if __name__ == "__main__":
    main()
