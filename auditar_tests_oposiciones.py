"""AUDITORÍA de calidad de los tests: genera un test pequeño por oposición con el MISMO flujo que usa la web (generar -> verificar con
DeepSeek) y lo analiza: formato, opciones, explicaciones, sesgos y señales de preguntas malas (historia legislativa, referencias al
«texto», etc.). No escribe NADA en Firestore ni en el banco de preguntas: solo lee fichas y escribe un JSON + el registro.

USO:  python auditar_tests_oposiciones.py [--preguntas 10] [--oposiciones AGE,GACE,...]
Necesita FIREBASE_CREDENTIALS_JSON y DEEPSEEK_API_KEY. Respeta la regla de tarifa (ver tarifa_deepseek.py): lanzar en hora barata.
"""
import argparse
import json
import os
import random
import re
import threading
from concurrent.futures import ThreadPoolExecutor

from oposiciones import OPOSICIONES, coleccion_temario, num_opciones

SALIDA = "auditoria_tests_oposiciones.json"
SENALES = {
    "historia_legislativa": r"\bmodific(?:ó|a|ó el|ado|ación)\b.*\b(?:art\.|artículo)|redactad[oa] por|\bRef\. BOE|disposición (?:final|transitoria|adicional) \d",
    "refiere_al_texto": r"\b(?:el|según el|conforme al) (?:texto|fragmento|documento|apartado anterior)(?! refundido| articulado)\b",
    "todas_o_ninguna": r"\b(?:todas las anteriores|ninguna de las anteriores|a y b|b y c)\b",
}


def _db():
    import firebase_admin
    from firebase_admin import credentials, firestore

    if not firebase_admin._apps:
        firebase_admin.initialize_app(credentials.Certificate(json.loads(os.environ["FIREBASE_CREDENTIALS_JSON"])))
    return firestore.client()


def temas_de(db, coleccion):
    """[(bloque_id, tema_id)] de la colección."""
    salida = []
    for b in sorted(db.collection(coleccion).stream(), key=lambda d: d.id):
        for t in sorted(db.collection(coleccion).document(b.id).collection("temas").stream(), key=lambda d: d.id):
            salida.append((b.id, t.id))
    return salida


def analizar(pregunta, oposicion):
    """Señales automáticas de calidad de UNA pregunta (lista de textos; vacía = sin avisos)."""
    from utils import parsear_explicacion_por_opcion

    avisos = []
    n = num_opciones(oposicion)
    ops = pregunta.get("opciones") or {}
    letras = ["A", "B", "C", "D"][:n]
    if list(ops) != letras:
        avisos.append(f"opciones {list(ops)} (se esperaban {letras})")
    if pregunta.get("respuesta_correcta") not in ops:
        avisos.append("respuesta_correcta no está entre las opciones")
    if parsear_explicacion_por_opcion(pregunta.get("explicacion"), n) is None:
        avisos.append("la explicación no sigue el formato A) ... B) ... por letra")
    textos = [str(v).strip().lower() for v in ops.values()]
    if len(set(textos)) != len(textos):
        avisos.append("opciones repetidas")
    if ops and pregunta.get("respuesta_correcta") in ops:
        longitudes = {k: len(str(v)) for k, v in ops.items()}
        if max(longitudes, key=longitudes.get) == pregunta["respuesta_correcta"] and sorted(longitudes.values())[-1] > 1.25 * sorted(longitudes.values())[-2]:
            avisos.append("la correcta es claramente la más larga")
    total = f"{pregunta.get('pregunta', '')} {' '.join(map(str, ops.values()))} {pregunta.get('explicacion', '')}"
    for nombre, patron in SENALES.items():
        if re.search(patron, total, re.IGNORECASE):
            avisos.append(f"señal: {nombre}")
    if len(pregunta.get("pregunta", "")) > 420:
        avisos.append("enunciado muy largo (>420 caracteres)")
    return avisos


def auditar_oposicion(db, oposicion, cantidad, paralelo=4):
    from coste_ia import AcumuladorTokens
    from generador_preguntas_verificado import _generar_pregunta_verificada
    from utils import obtener_subbloques_individuales

    coleccion = coleccion_temario(oposicion)
    temas = temas_de(db, coleccion)
    random.shuffle(temas)
    elegidos = []
    for bloque, tema in temas:
        ruta = f"{bloque}-{tema}"
        subs = obtener_subbloques_individuales(db, [ruta], coleccion=coleccion)
        if subs:
            elegidos.append((ruta, subs))
        if len(elegidos) == cantidad:
            break
    acum = AcumuladorTokens()
    usados, aceptadas, lock = set(), set(), threading.Lock()

    def una(par):
        ruta, subs = par
        try:
            p = _generar_pregunta_verificada(subs, ruta, oposicion, usados, aceptadas, lock, on_usage=acum.add, db=None)
            return {"tema": ruta, "pregunta": p} if p else {"tema": ruta, "error": "descartada tras los reintentos"}
        except Exception as e:
            return {"tema": ruta, "error": f"{type(e).__name__}: {str(e)[:160]}"}

    with ThreadPoolExecutor(max_workers=paralelo) as ex:
        resultados = list(ex.map(una, elegidos))
    for r in resultados:
        r["avisos"] = analizar(r["pregunta"], oposicion) if r.get("pregunta") else []
    return {"oposicion": oposicion, "coleccion": coleccion, "temas_con_contenido": len(elegidos),
            "tokens": {"entrada": acum.tin, "salida": acum.tout, "llamadas": acum.llamadas}, "resultados": resultados}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--preguntas", type=int, default=10)
    ap.add_argument("--oposiciones", default=",".join(OPOSICIONES))
    args = ap.parse_args()
    db = _db()
    informe = []
    for op in [o.strip() for o in args.oposiciones.split(",") if o.strip()]:
        if op not in OPOSICIONES:
            print(f"(se ignora {op}: no existe)")
            continue
        informe.append(auditar_oposicion(db, op, args.preguntas))
    with open(SALIDA, "w", encoding="utf-8") as f:
        json.dump(informe, f, ensure_ascii=False, indent=2)
    for i in informe:
        ok = [r for r in i["resultados"] if r.get("pregunta")]
        con_avisos = [r for r in ok if r["avisos"]]
        print(f"\n######## {i['oposicion']}: {len(ok)}/{len(i['resultados'])} generadas, {len(con_avisos)} con avisos automáticos, tokens {i['tokens']}")
        for n, r in enumerate(i["resultados"], 1):
            if not r.get("pregunta"):
                print(f"\n@@ {i['oposicion']} #{n} [{r['tema']}] SIN PREGUNTA: {r['error']}")
                continue
            q = r["pregunta"]
            print(f"\n@@ {i['oposicion']} #{n} [{r['tema']}] [{q.get('tipo_pregunta')}]")
            print(f"P: {q.get('pregunta')}")
            for letra, texto in (q.get("opciones") or {}).items():
                print(f"  {letra}) {texto}")
            print(f"CORRECTA: {q.get('respuesta_correcta')}")
            print(f"EXPL: {q.get('explicacion')}")
            if r["avisos"]:
                print(f"AVISOS: {'; '.join(r['avisos'])}")


if __name__ == "__main__":
    main()
