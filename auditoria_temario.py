"""AUDITORÍA de SOLO LECTURA del temario (las tres oposiciones): por tema, nº de fichas,
caracteres y normas, con avisos de «fino», normas repartidas por muchos temas y fichas con
formato de manual (posible procedencia ajena). No escribe nada. Resumen por el registro.

USO: python auditoria_temario.py --preview   (FIREBASE_CREDENTIALS_JSON)
"""
import argparse
import json
import os
import re
from collections import Counter, defaultdict

from oposiciones import OPOSICIONES, coleccion_temario

SALIDA = "auditoria_temario.json"
UMBRAL_FINO = 10000
_NORMA = re.compile(r"^((?:Ley Orgánica|Ley|Real Decreto(?:-ley| Legislativo)?|Orden|Reglamento \(UE\)|Decreto)\s+[\w./-]+?\d+/\d+|Constitución Española|Tratado[^,.(]{0,40}|[^,.]{0,40})")
_MANUAL = re.compile(r"(•|^\s*\d+\.\s+[A-ZÁÉÍÓÚ ]{6,}|Título provisional|División automática)", re.M)


def _db():
    import firebase_admin
    from firebase_admin import credentials, firestore

    if not firebase_admin._apps:
        firebase_admin.initialize_app(credentials.Certificate(json.loads(os.environ["FIREBASE_CREDENTIALS_JSON"])))
    return firestore.client()


def norma_de(titulo):
    t = re.sub(r"\s*\[Inclusi[oó]n.*?\]", "", titulo or "").strip()
    m = _NORMA.match(t)
    return (m.group(1) if m else t)[:40].strip()


def auditar(db):
    informe = {}
    for op in OPOSICIONES:
        coleccion = coleccion_temario(op)
        temas, por_norma = [], defaultdict(Counter)
        for bloque in sorted(db.collection(coleccion).stream(), key=lambda d: d.id):
            refs = db.collection(coleccion).document(bloque.id).collection("temas")
            for tema in sorted(refs.stream(), key=lambda d: d.id):
                fichas = [s.to_dict() or {} for s in refs.document(tema.id).collection("subbloques").stream()]
                normas = Counter(norma_de(f.get("titulo")) for f in fichas)
                clave = f"{bloque.id}-{tema.id}"
                for n, c in normas.items():
                    por_norma[n][clave] += c
                manual = sum(1 for f in fichas if _MANUAL.search((f.get("titulo") or "") + "\n" + (f.get("texto") or "")[:600]))
                chars = sum(len(f.get("texto") or "") for f in fichas)
                temas.append({"tema": clave, "titulo": (tema.to_dict() or {}).get("titulo", "")[:90], "fichas": len(fichas),
                              "caracteres": chars, "normas": dict(normas.most_common(4)),
                              "fino": chars < UMBRAL_FINO, "fichas_formato_manual": manual})
        repartidas = {n: dict(c) for n, c in por_norma.items() if len(c) >= 4 and re.search(r"\d+/\d+", n)}
        informe[op] = {"temas": temas, "normas_en_4_o_mas_temas": repartidas}
    return informe


def resumen(informe):
    for op, d in informe.items():
        print(f"\n===== {op}")
        print("COMPOSICIÓN POR TEMA (fichas, miles de caracteres, normas principales con nº de fichas):")
        for t in d["temas"]:
            normas = "; ".join(f"{n[:34]}×{c}" for n, c in t["normas"].items())
            print(f"  {t['tema'].replace('bloque_', 'b').replace('tema_', 't')} {t['fichas']}f {t['caracteres'] // 1000}k | {t['titulo'][:42]} | {normas}")
        print("FINOS (<10.000 caracteres):")
        for t in d["temas"]:
            if t["fino"]:
                print(f"  {t['tema']} fichas={t['fichas']} chars={t['caracteres']} :: {t['titulo']}")
        print("CON FICHAS DE FORMATO MANUAL:")
        for t in d["temas"]:
            if t["fichas_formato_manual"]:
                print(f"  {t['tema']} {t['fichas_formato_manual']}/{t['fichas']} fichas :: {t['titulo'][:60]}")
        print("NORMAS REPARTIDAS EN >=4 TEMAS:")
        for n, c in sorted(d["normas_en_4_o_mas_temas"].items()):
            print(f"  {n}: " + ", ".join(f"{k.replace('bloque_', 'b').replace('tema_', 't')}={v}" for k, v in sorted(c.items())))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--preview", action="store_true", required=True)
    ap.parse_args()
    informe = auditar(_db())
    with open(SALIDA, "w", encoding="utf-8") as f:
        json.dump(informe, f, ensure_ascii=False, indent=2)
    resumen(informe)


if __name__ == "__main__":
    main()
