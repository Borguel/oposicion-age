"""RECONSTRUYE los textos del TUE y del TFUE guardados en el temario a partir del texto consolidado OFICIAL de EUR-Lex.

Por qué: las fichas heredadas de esos Tratados venían de un PDF con «roturas» (palabras partidas como «pod rán», «Comisió n»,
«qu e»), cabeceras del DOUE («ES 7.6.2016 Diario Oficial de la Unión Europea C 202/23») colgadas en mitad de las frases y versiones
anteriores. Se conservan EXACTAMENTE los artículos que cada tema ya tenía (y su orden), pero con el texto limpio y vigente de
`especificaciones_temario/tratados_ue_consolidados_articulos.json` (TUE 15-03-2025, TFUE 01-09-2024).

Garantías: --preview no escribe; --aplicar guarda cada ficha anterior en `backup_reconstruccion_tratados_ue` antes de reescribir
o borrar; si un tema contiene algo que no sean artículos numerados del Tratado (protocolos, anexos…) o un artículo que no está en el
texto oficial, NO se toca y se lista. Sin IA, sin coste.
USO:  python reconstruir_tratados_ue.py --preview | --aplicar [--oposiciones GACE,AGE]
"""
import argparse
import json
import os
import re
import sys
from datetime import datetime

import auditar_cobertura_temario as aud
import cargar_temario_gace_iii1 as base
import refrescar_articulos_temario as ref
from oposiciones import OPOSICIONES

RUTA = os.path.join(os.path.dirname(os.path.abspath(__file__)), "especificaciones_temario", "tratados_ue_consolidados_articulos.json")
COL_BACKUP = "backup_reconstruccion_tratados_ue"
MAX_FICHA = 6500
TRATADOS = {"TUE": re.compile(r"^Tratado de la Uni[oó]n Europea", re.I), "TFUE": re.compile(r"^Tratado de Funcionamiento", re.I)}


def cargar_articulos():
    with open(RUTA, encoding="utf-8") as f:
        return {k: v for k, v in json.load(f).items() if not k.startswith("_")}


def etiquetas_en_orden(fichas):
    """Artículos (en orden de aparición, sin repetir) de un grupo de fichas; None si hay algo que no sea un artículo numerado."""
    vistos, orden = set(), []
    for f in fichas:
        for _ini, _fin, clave in ref.segmentos(f["texto"]):
            if not clave.startswith("art:"):
                return None
            if clave not in vistos:
                vistos.add(clave)
                orden.append(clave[4:])
    return orden


def texto_articulo(num, art):
    cab = "\n".join(art.get("enc") or [])
    return (cab + "\n\n" if cab else "") + f"Artículo {num}\n" + art["texto"]


def trocear(bloques, maximo=MAX_FICHA):
    """Agrupa artículos completos en fichas de hasta `maximo` caracteres (un artículo largo va solo)."""
    fichas, actual = [], ""
    for b in bloques:
        if actual and len(actual) + len(b) + 2 > maximo:
            fichas.append(actual)
            actual = ""
        actual += ("\n\n" if actual else "") + b
    if actual:
        fichas.append(actual)
    return fichas


def planificar_grupo(fichas, articulos):
    """Devuelve (acciones, motivo_manual). acciones: [{'tipo','ficha','texto'}] (reescribir / crear / borrar)."""
    orden = etiquetas_en_orden(fichas)
    if not orden:
        return [], "no hay artículos numerados que reconstruir o hay otro contenido (protocolos, anexos…)"
    faltan = [n for n in orden if n not in articulos]
    if faltan:
        return [], f"artículos que no están en el texto oficial consolidado: {faltan}"
    nuevos = trocear([texto_articulo(n, articulos[n]) for n in orden])
    ids = [f["id"] for f in fichas]
    acciones = []
    for i, texto in enumerate(nuevos):
        if i < len(ids):
            acciones.append({"tipo": "reescribir", "ficha": ids[i], "texto": texto})
        else:
            acciones.append({"tipo": "crear", "ficha": f"{ids[-1]}_{i - len(ids) + 1}", "texto": texto, "titulo": fichas[0]["titulo"]})
    for sobra in ids[len(nuevos):]:
        acciones.append({"tipo": "borrar", "ficha": sobra})
    return acciones, None


def planificar(temas, tratados):
    plan, manuales = [], []
    for t in temas:
        for nombre, rx in TRATADOS.items():
            grupo = [f for f in t["fichas"] if rx.match(f["titulo"] or "")]
            if not grupo:
                continue
            acciones, motivo = planificar_grupo(grupo, tratados[nombre])
            clave = {"op": t["op"], "bloque": t["bloque"], "tema": t["tema"], "tratado": nombre, "fichas_antes": len(grupo)}
            if motivo:
                manuales.append({**clave, "motivo": motivo})
            else:
                plan.append({**clave, "acciones": acciones, "fichas_despues": sum(1 for a in acciones if a["tipo"] != "borrar"),
                             "antes": {f["id"]: f["texto"] for f in grupo}})
    return plan, manuales


def aplicar(db, plan):
    fecha = datetime.utcnow().isoformat()
    n = 0
    for p in plan:
        coleccion = OPOSICIONES[p["op"]]["coleccion_temario"]
        subs = db.collection(coleccion).document(p["bloque"]).collection("temas").document(p["tema"]).collection("subbloques")
        for a in p["acciones"]:
            antes = p["antes"].get(a["ficha"])
            if antes is not None:
                snap = subs.document(a["ficha"]).get()
                actual = (snap.to_dict() or {}).get("texto") if snap.exists else None
                if actual is not None and actual.strip() != antes.strip():
                    print(f"  ! {p['op']}/{p['bloque']}/{p['tema']}/{a['ficha']}: cambió desde la vista previa, se omite", flush=True)
                    continue
                db.collection(COL_BACKUP).document(f"{coleccion}__{p['bloque']}__{p['tema']}__{a['ficha']}".replace(" ", "_")).set(
                    {"coleccion": coleccion, "bloque": p["bloque"], "tema": p["tema"], "sub": a["ficha"], "datos": (snap.to_dict() or {}) if snap.exists else {}, "fecha": fecha})
            if a["tipo"] == "reescribir":
                subs.document(a["ficha"]).update({"texto": a["texto"], "fecha_actualizacion": fecha})
            elif a["tipo"] == "crear":
                subs.document(a["ficha"]).set({"titulo": a["titulo"], "texto": a["texto"], "fuente": "EUR-Lex, versión consolidada oficial", "fecha_ingesta": fecha})
            elif a["tipo"] == "borrar":
                subs.document(a["ficha"]).delete()
            n += 1
    return n


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--preview", action="store_true")
    ap.add_argument("--aplicar", action="store_true")
    ap.add_argument("--oposiciones", default="")
    ap.add_argument("--export", default="")
    args = ap.parse_args()
    if not (args.preview or args.aplicar):
        sys.exit("Indica --preview o --aplicar.")
    ops = {o.strip() for o in args.oposiciones.split(",") if o.strip()} or None
    db = None
    if args.export:
        if args.aplicar:
            sys.exit("--export solo sirve con --preview.")
        temas = aud.cargar_desde_export(args.export, ops)
    else:
        db = base._db()
        if db is None:
            sys.exit("Sin credenciales de Firebase.")
        temas = aud.cargar_desde_firestore(db, ops)
    plan, manuales = planificar(temas, cargar_articulos())
    for p in plan:
        print(f"{p['op']}/{p['bloque']}/{p['tema']} {p['tratado']}: {p['fichas_antes']} fichas -> {p['fichas_despues']} "
              f"({sum(1 for a in p['acciones'] if a['tipo']=='borrar')} a borrar)", flush=True)
    for m in manuales:
        print(f"? {m['op']}/{m['bloque']}/{m['tema']} {m['tratado']}: {m['motivo']}", flush=True)
    if args.aplicar:
        print(f"✅ {aplicar(db, plan)} operaciones aplicadas")
    else:
        print("Vista previa: no se ha escrito nada")


if __name__ == "__main__":
    main()
