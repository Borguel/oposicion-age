"""Completa dos temas de Auxiliar que el programa oficial 2026 (BOE-A-2026-24839,
Anexo I, bloque I) describe con más contenido del que tenía la app:

TEMA 10 «La organización de la Unión Europea. El Consejo Europeo, el Consejo, el
Parlamento Europeo, la Comisión Europea y el Tribunal de Justicia de la Unión
Europea»: solo tenía 2 fichas, sin instituciones. Se copian las fichas oficiales
del TUE (arts. 13 a 19) que ya están en GACE bloque II (temas 2 y 3) como `sub_ue_NNN`.

TEMA 11 «Las Leyes del Procedimiento Administrativo Común y del Régimen Jurídico
del Sector Público. El procedimiento administrativo común y sus fases. La revisión
de los actos en vía administrativa: revisión de oficio y recursos administrativos.
El recurso contencioso-administrativo. Actividad administrativa impugnable. Las
partes: capacidad, legitimación, representación y defensa»: la app lo titulaba
«Funcionamiento electrónico del sector público» y le faltaban los arts. 106-117 y
124-126 de la Ley 39/2015 (texto consolidado del BOE, `sub_rev_NNN`) y las fichas de
la Ley 29/1998 sobre ámbito, partes, actividad impugnable e inicio del recurso, que
estaban solo en el tema 4 (se COPIAN como `sub_cca_NNN`; en el 4 no se toca nada).

ADITIVO e IDEMPOTENTE: solo escribe fichas con esos ids y actualiza el título de los
dos temas (con guarda sobre el título actual). No borra nada.

USO:  python completar_temario_auxiliar.py --preview | --subir
"""
import argparse
import json
import re
import sys
from datetime import datetime

import cargar_temario_gace_iii1 as base

COL = "Temario Auxiliar"
BLOQUE = "bloque_01"
TITULO_T10 = ("La organización de la Unión Europea. El Consejo Europeo, el Consejo, el Parlamento Europeo, "
              "la Comisión Europea y el Tribunal de Justicia de la Unión Europea.")
TITULO_T11 = ("Las Leyes del Procedimiento Administrativo Común de las Administraciones Públicas y del Régimen "
              "Jurídico del Sector Público. El procedimiento administrativo común y sus fases. La revisión de los "
              "actos en vía administrativa: revisión de oficio y recursos administrativos. El recurso "
              "contencioso-administrativo. Actividad administrativa impugnable. Las partes: capacidad, "
              "legitimación, representación y defensa.")
LPAC_ID = "BOE-A-2015-10565"
LPAC_ARTICULOS = set(range(106, 118)) | {124, 125, 126}
LJCA_ARTICULOS = set(range(1, 6)) | set(range(18, 31)) | {45, 46}
# (tema de GACE bloque II, id de ficha, artículo del TUE que debe contener)
FUENTES_UE = [("tema_02", "sub_div_001", 13), ("tema_03", "sub_div_001", 14), ("tema_02", "sub_div_002", 15),
              ("tema_02", "sub_div_003", 16), ("tema_02", "sub_div_004", 17), ("tema_02", "sub_div_005", 18),
              ("tema_03", "sub_div_002", 19)]
SALIDA = "preview_completar_temario_auxiliar.json"


def _ref(db, coleccion, bloque, tema):
    return base._subbloques_ref(db, coleccion, bloque, tema)


def _articulos(texto):
    # Encabezados de artículo (al principio de línea, con o sin punto: el TUE los trae sin él).
    return {int(n) for n in re.findall(r"(?m)^\s*Art[ií]culo (\d+)\b", texto)}


def fichas_ue(db):
    salida = []
    for n, (tema, sub_id, articulo) in enumerate(FUENTES_UE, 1):
        d = (_ref(db, base.COL_GACE, "bloque_02", tema).document(sub_id).get().to_dict()) or {}
        texto = d.get("texto") or ""
        if "Tratado de la Unión Europea" not in (d.get("titulo") or "") or articulo not in _articulos(texto):
            raise ValueError(f"GACE {tema}/{sub_id} no es el TUE art. {articulo} esperado.")
        salida.append({"id": f"sub_ue_{n:03d}", "titulo": d["titulo"][:120], "texto": texto,
                       "fuente": f"Copia de Temario GACE/bloque_02/{tema}/{sub_id} (TUE art. {articulo})"})
    return salida


def fichas_ljca(db):
    """Fichas de la Ley 29/1998 de AUX tema 4 que tratan ámbito, partes, actividad impugnable e inicio del recurso."""
    ref = _ref(db, COL, BLOQUE, "tema_04")
    elegidas = []
    for doc in sorted(ref.stream(), key=lambda s: s.id):
        d = doc.to_dict() or {}
        if not (d.get("titulo") or "").startswith("Ley 29/1998"):
            continue
        arts = _articulos(d.get("texto") or "")
        if arts & LJCA_ARTICULOS:
            elegidas.append((doc.id, d, sorted(arts)))
    return [{"id": f"sub_cca_{n:03d}", "titulo": d["titulo"][:120], "texto": d["texto"],
             "fuente": f"Copia de Temario Auxiliar/{BLOQUE}/tema_04/{sid}", "_arts": arts}
            for n, (sid, d, arts) in enumerate(elegidas, 1)]


def fichas_lpac():
    from cargar_temario_boe import dividir_en_subbloques

    def acepta(id_bloque):
        m = re.match(r"^a(\d+)$", id_bloque)
        return bool(m) and int(m.group(1)) in LPAC_ARTICULOS

    titulo, texto, omitidos = base.texto_consolidado(LPAC_ID, acepta_bloque=acepta)
    if not titulo or "39/2015" not in titulo:
        raise ValueError(f"{LPAC_ID} no es la Ley 39/2015 (título del BOE: {titulo!r}).")
    encontrados = _articulos(texto)
    faltan = sorted(LPAC_ARTICULOS - encontrados)
    if faltan:
        raise ValueError(f"No se han descargado los artículos {faltan} de la Ley 39/2015 (omitidos: {omitidos}).")
    return [{"id": f"sub_rev_{i:03d}", "titulo": titulo.strip()[:120], "texto": sb["texto"],
             "fuente": f"BOE legislación consolidada {LPAC_ID}"}
            for i, sb in enumerate(dividir_en_subbloques(texto), 1)]


def comprobar_titulo(db, tema, esperado_contiene, nuevo):
    snap = db.collection(COL).document(BLOQUE).collection("temas").document(tema).get()
    actual = (snap.to_dict() or {}).get("titulo", "") if snap.exists else None
    if actual is None:
        raise ValueError(f"{COL}/{BLOQUE}/{tema} no existe.")
    if actual != nuevo and esperado_contiene.lower() not in actual.lower():
        raise ValueError(f"Título actual inesperado en {tema}: {actual!r}")
    return actual


def subir(db, tema, fichas, titulo):
    ref = _ref(db, COL, BLOQUE, tema)
    fecha = datetime.utcnow().isoformat()
    for f in fichas:
        ref.document(f["id"]).set({"titulo": f["titulo"], "texto": f["texto"], "fuente": f["fuente"], "fecha_ingesta": fecha})
    db.collection(COL).document(BLOQUE).collection("temas").document(tema).update({"titulo": titulo})


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--preview", action="store_true")
    ap.add_argument("--subir", action="store_true")
    args = ap.parse_args()
    if not (args.preview or args.subir):
        sys.exit("Indica --preview o --subir.")
    db = base._db()
    if db is None:
        sys.exit("Sin credenciales de Firebase.")
    titulo10 = comprobar_titulo(db, "tema_10", "Unión Europea", TITULO_T10)
    titulo11 = comprobar_titulo(db, "tema_11", "Funcionamiento electrónico", TITULO_T11)
    ue, cca, rev = fichas_ue(db), fichas_ljca(db), fichas_lpac()
    existentes10 = [s.id for s in _ref(db, COL, BLOQUE, "tema_10").stream()]
    existentes11 = [s.id for s in _ref(db, COL, BLOQUE, "tema_11").stream()]
    informe = {
        "tema_10": {"titulo_actual": titulo10, "fichas_existentes": len(existentes10),
                    "nuevas": [{"id": f["id"], "fuente": f["fuente"], "caracteres": len(f["texto"])} for f in ue]},
        "tema_11": {"titulo_actual": titulo11, "fichas_existentes": len(existentes11),
                    "ya_cargadas": sorted(i for i in existentes11 if i.startswith(("sub_rev_", "sub_cca_"))),
                    "lpac_arts_106_117_124_126": [{"id": f["id"], "caracteres": len(f["texto"]),
                                                    "arts": sorted(_articulos(f["texto"]))} for f in rev],
                    "ley_29_1998_copiadas": [{"id": f["id"], "fuente": f["fuente"], "arts": f["_arts"]} for f in cca]},
    }
    with open(SALIDA, "w", encoding="utf-8") as fh:
        json.dump(informe, fh, ensure_ascii=False, indent=2)
    print(json.dumps(informe, ensure_ascii=False, indent=2))
    if args.subir:
        subir(db, "tema_10", ue, TITULO_T10)
        subir(db, "tema_11", rev + [{k: v for k, v in f.items() if k != "_arts"} for f in cca], TITULO_T11)
        print(f"✅ tema_10: {len(ue)} fichas; tema_11: {len(rev) + len(cca)} fichas y títulos oficiales.")


if __name__ == "__main__":
    main()
