"""INVENTARIO DE SOLO LECTURA del impacto de renumerar GACE según el programa
oficial 2026 (ver mapa_temas_gace_2026.py). No escribe nada en Firestore y el
informe no contiene datos personales (ni uid, ni email: solo recuentos).

Cuenta, por tema de GACE afectado (bloque IV y III.1):
  - fichas del temario (y, en III.1, cuántas son de Administración electrónica);
  - preguntas de exámenes oficiales (examenes_oficiales_GACE);
  - preguntas del banco de IA (banco_preguntas_ia_GACE);
  - propuestas de cambio de temario (cambios_temario_propuestos);
  - datos de usuarios con oposición GACE: estadísticas por tema, preguntas de
    tests ya hechos, preguntas falladas y favoritas.

USO:  python inventario_temas_gace.py --preview
Escribe informe_inventario_temas_gace.json y lo resume por pantalla.
"""
import argparse
import json
import os
from collections import Counter

from mapa_temas_gace_2026 import es_ficha_de_admin_electronica, traducir_tema_id

OPOSICION = "GACE"
SALIDA = "informe_inventario_temas_gace.json"


def _db():
    import firebase_admin
    from firebase_admin import credentials, firestore

    if not firebase_admin._apps:
        cred_json = os.getenv("FIREBASE_CREDENTIALS_JSON")
        if cred_json:
            cred = credentials.Certificate(json.loads(cred_json))
        else:
            cred = credentials.Certificate(os.getenv("FIREBASE_KEY_PATH", "clave-firebase.json"))
        firebase_admin.initialize_app(cred)
    return firestore.client()


def _afectado(tema_id):
    """True si el id cambia de significado con la renumeración."""
    return bool(tema_id) and (tema_id.startswith("bloque_04-") or tema_id == "bloque_03-tema_01")


def _ordenado(counter):
    return dict(sorted(counter.items()))


def inventario_temario(db):
    out = {}
    base = db.collection("Temario GACE")
    for bloque_id, temas in (("bloque_04", None), ("bloque_03", ["tema_01"])):
        refs = base.document(bloque_id).collection("temas")
        for tema in refs.stream():
            if temas and tema.id not in temas:
                continue
            fichas = [s.to_dict() or {} for s in refs.document(tema.id).collection("subbloques").stream()]
            clave = f"{bloque_id}-{tema.id}"
            out[clave] = {
                "titulo": (tema.to_dict() or {}).get("titulo", ""),
                "fichas": len(fichas),
                "fichas_admin_electronica": sum(1 for f in fichas if es_ficha_de_admin_electronica(f.get("titulo"))),
                "normas": _ordenado(Counter((f.get("titulo") or "").split(",")[0][:50] for f in fichas)) if bloque_id == "bloque_03" else {},
            }
    return dict(sorted(out.items()))


def contar_preguntas(db, coleccion):
    c = Counter()
    for d in db.collection(coleccion).stream():
        tid = (d.to_dict() or {}).get("tema_id")
        if _afectado(tid):
            c[tid] += 1
    return _ordenado(c)


def contar_propuestas(db):
    c = Counter()
    for d in db.collection("cambios_temario_propuestos").where("oposicion", "==", OPOSICION).stream():
        x = d.to_dict() or {}
        clave = f"{x.get('bloque_id')}/{x.get('tema_id')}"
        if x.get("bloque_id") == "bloque_04" or clave == "bloque_03/tema_01":
            c[f"{clave} [{x.get('estado', '?')}]"] += 1
    return _ordenado(c)


def inventario_usuarios(db):
    res = {"usuarios_con_gace": 0, "usuarios_con_stats_afectadas": 0, "stats_por_tema": Counter(),
           "tests_gace": 0, "preguntas_en_tests_por_tema": Counter(), "falladas_por_tema": Counter(),
           "favoritas_por_tema": Counter()}
    for u in db.collection("usuarios").stream():
        datos = u.to_dict() or {}
        stats = ((datos.get("estadisticas") or {}).get(OPOSICION)) or {}
        ref = u.reference
        tests = list(ref.collection("tests").where("oposicion", "==", OPOSICION).stream())
        falladas = list(ref.collection("preguntas_falladas").where("oposicion", "==", OPOSICION).stream())
        favoritas = list(ref.collection("preguntas_favoritas").where("oposicion", "==", OPOSICION).stream())
        if not (stats or tests or falladas or favoritas):
            continue
        res["usuarios_con_gace"] += 1
        afectadas = [t for t in (stats.get("rendimiento_por_tema") or {}) if _afectado(t)]
        afectadas += [t for t in (stats.get("temas_test") or []) if _afectado(t) and t not in afectadas]
        if afectadas:
            res["usuarios_con_stats_afectadas"] += 1
            res["stats_por_tema"].update(set(afectadas))
        res["tests_gace"] += len(tests)
        for t in tests:
            for p in (t.to_dict() or {}).get("preguntas") or []:
                if _afectado(p.get("tema_id")):
                    res["preguntas_en_tests_por_tema"][p["tema_id"]] += 1
        for d in falladas:
            if _afectado((d.to_dict() or {}).get("tema_id")):
                res["falladas_por_tema"][d.to_dict()["tema_id"]] += 1
        for d in favoritas:
            if _afectado((d.to_dict() or {}).get("tema_id")):
                res["favoritas_por_tema"][d.to_dict()["tema_id"]] += 1
    for k in ("stats_por_tema", "preguntas_en_tests_por_tema", "falladas_por_tema", "favoritas_por_tema"):
        res[k] = _ordenado(res[k])
    return res


def main():
    ap = argparse.ArgumentParser(description="Inventario de solo lectura de datos afectados por la renumeración de GACE.")
    ap.add_argument("--preview", action="store_true", required=True)
    ap.parse_args()
    db = _db()
    informe = {
        "temario": inventario_temario(db),
        "examenes_oficiales": contar_preguntas(db, "examenes_oficiales_GACE"),
        "banco_ia": contar_preguntas(db, "banco_preguntas_ia_GACE"),
        "propuestas_cambio_temario": contar_propuestas(db),
        "usuarios": inventario_usuarios(db),
        "traduccion_ejemplo": {t: traducir_tema_id(t) for t in ("bloque_04-tema_02", "bloque_04-tema_12")},
    }
    with open(SALIDA, "w", encoding="utf-8") as f:
        json.dump(informe, f, ensure_ascii=False, indent=2)
    print(json.dumps(informe, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
