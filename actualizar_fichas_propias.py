"""ACTUALIZA fichas PROPIAS del temario (y añade normas del BOE por artículos) según una especificación de
`especificaciones_temario/` (p. ej. actualizacion_gobierno_abierto_agenda2030). Garantías: --preview no escribe; --aplicar guarda antes el texto
anterior de cada ficha que cambia en `backup_actualizacion_fichas_propias`; una ficha solo se reemplaza si su texto actual coincide con
el esperado (`hash_antes`), así nunca se pisa un cambio posterior; es idempotente (repetir no duplica).
Operaciones: `reemplazar` (ficha entera, con hash_antes), `sustituir` (cambios puntuales viejo->nuevo; omite la ficha si falta el texto esperado), `recortar` (quita un tramo entre dos marcas), `crear`, `fuentes`.
USO:  python actualizar_fichas_propias.py ESPEC --preview | --aplicar
"""
import argparse
import hashlib
import importlib
import sys
from datetime import datetime

import cargar_temario_gace_iii1 as base
from oposiciones import OPOSICIONES

COL_BACKUP = "backup_actualizacion_fichas_propias"


def hash_texto(t):
    return hashlib.sha256((t or "").strip().encode("utf-8")).hexdigest()[:12]


def planificar(op_spec, leer_ficha, construir_fichas=None):
    """Acciones de UNA operación. leer_ficha(ficha_id) -> texto actual o None si no existe. Devuelve lista de dicts {tipo, ficha, ...}."""
    acciones = []
    for fid, r in (op_spec.get("reemplazar") or {}).items():
        actual = leer_ficha(fid)
        if actual is None:
            acciones.append({"tipo": "omitida", "ficha": fid, "motivo": "la ficha no existe"})
        elif hash_texto(actual) == hash_texto(r["texto"]):
            acciones.append({"tipo": "sin_cambio", "ficha": fid})
        elif hash_texto(actual) != r["hash_antes"]:
            acciones.append({"tipo": "omitida", "ficha": fid, "motivo": "el texto actual no es el esperado (cambió después de la auditoría)"})
        else:
            acciones.append({"tipo": "reemplazar", "ficha": fid, "titulo": r["titulo"], "texto": r["texto"], "antes": actual})
    for fid, c in (op_spec.get("sustituir") or {}).items():
        # cambios puntuales «viejo -> nuevo» dentro del texto actual (sin tocar el resto de la ficha ni su título)
        actual = leer_ficha(fid)
        if actual is None:
            acciones.append({"tipo": "omitida", "ficha": fid, "motivo": "la ficha no existe"})
            continue
        texto, faltan = actual, []
        for viejo, nuevo in c["cambios"]:
            if viejo in texto:
                texto = texto.replace(viejo, nuevo)
            elif nuevo not in texto:
                faltan.append(viejo[:60])
        if faltan:
            acciones.append({"tipo": "omitida", "ficha": fid, "motivo": "no se encuentra el texto esperado: " + " | ".join(faltan)})
        elif texto == actual:
            acciones.append({"tipo": "sin_cambio", "ficha": fid})
        else:
            acciones.append({"tipo": "reemplazar", "ficha": fid, "titulo": None, "texto": texto, "antes": actual,
                             "n_cambios": sum(1 for v, _ in c["cambios"] if v in actual)})
    for fid, c in (op_spec.get("recortar") or {}).items():
        # quita el tramo que empieza en `desde` y llega hasta (sin incluir) `hasta`; ambos deben aparecer UNA sola vez y el tramo no puede pasar de `max`
        actual = leer_ficha(fid)
        if actual is None:
            acciones.append({"tipo": "omitida", "ficha": fid, "motivo": "la ficha no existe"})
        elif actual.count(c["desde"]) == 0 and actual.count(c["hasta"]) == 1:
            acciones.append({"tipo": "sin_cambio", "ficha": fid})
        elif actual.count(c["desde"]) != 1 or actual.count(c["hasta"]) != 1 or actual.index(c["desde"]) >= actual.index(c["hasta"]):
            acciones.append({"tipo": "omitida", "ficha": fid, "motivo": "no se encuentran (una sola vez y en orden) los extremos del tramo a quitar"})
        else:
            i, j = actual.index(c["desde"]), actual.index(c["hasta"])
            if j - i > c.get("max", 6000):
                acciones.append({"tipo": "omitida", "ficha": fid, "motivo": f"el tramo a quitar tiene {j - i} caracteres, más del máximo previsto"})
            else:
                acciones.append({"tipo": "reemplazar", "ficha": fid, "titulo": None, "texto": (actual[:i] + actual[j:]).strip(), "antes": actual, "n_cambios": 1,
                                 "quitado": actual[i:j][:300]})
    for fid, c in (op_spec.get("crear") or {}).items():
        actual = leer_ficha(fid)
        acciones.append({"tipo": "sin_cambio", "ficha": fid} if actual is not None and hash_texto(actual) == hash_texto(c["texto"])
                        else {"tipo": "crear", "ficha": fid, "titulo": c["titulo"], "texto": c["texto"], "fuente": c["fuente"], "antes": actual})
    if op_spec.get("fuentes") and construir_fichas:
        fichas, _ = construir_fichas({"fuentes": op_spec["fuentes"], "prefijo_id": op_spec.get("prefijo_id", "sub_n_")})
        for f in fichas:
            actual = leer_ficha(f["id"])
            if actual is not None and hash_texto(actual) == hash_texto(f["texto"]):
                acciones.append({"tipo": "sin_cambio", "ficha": f["id"]})
            else:
                acciones.append({"tipo": "crear", "ficha": f["id"], "titulo": f["titulo"], "texto": f["texto"], "fuente": f["fuente"], "antes": actual})
    return acciones


def aplicar_acciones(db, coleccion, bloque, tema, acciones):
    subs = db.collection(coleccion).document(bloque).collection("temas").document(tema).collection("subbloques")
    fecha = datetime.utcnow().isoformat()
    n = 0
    for a in acciones:
        if a["tipo"] not in ("reemplazar", "crear"):
            continue
        if a.get("antes") is not None:
            db.collection(COL_BACKUP).document(f"{coleccion}__{bloque}__{tema}__{a['ficha']}".replace(" ", "_")).set(
                {"coleccion": coleccion, "bloque": bloque, "tema": tema, "sub": a["ficha"], "texto_anterior": a["antes"], "fecha": fecha})
        if a["tipo"] == "reemplazar":
            cambios = {"texto": a["texto"], "fecha_actualizacion": fecha}
            if a["titulo"] is not None:
                cambios["titulo"] = a["titulo"]
            subs.document(a["ficha"]).update(cambios)
        else:
            subs.document(a["ficha"]).set({"titulo": a["titulo"], "texto": a["texto"], "fuente": a["fuente"], "fecha_ingesta": fecha})
        n += 1
    return n


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("especificacion")
    ap.add_argument("--preview", action="store_true")
    ap.add_argument("--aplicar", action="store_true")
    args = ap.parse_args()
    if not (args.preview or args.aplicar):
        sys.exit("Indica --preview o --aplicar.")
    modulo = importlib.import_module(f"especificaciones_temario.{args.especificacion}")
    db = base._db()
    if db is None:
        sys.exit("Sin credenciales de Firebase.")
    from reemplazar_temario import construir_fichas
    total = 0
    for spec in modulo.OPERACIONES:
        coleccion = OPOSICIONES[spec["op"]]["coleccion_temario"]
        subs = db.collection(coleccion).document(spec["bloque"]).collection("temas").document(spec["tema"]).collection("subbloques")

        def leer(fid, subs=subs):
            snap = subs.document(fid).get()
            return (snap.to_dict() or {}).get("texto", "") if snap.exists else None
        acciones = planificar(spec, leer, construir_fichas)
        resumen = {}
        for a in acciones:
            resumen[a["tipo"]] = resumen.get(a["tipo"], 0) + 1
        print(f"{spec['op']}/{spec['bloque']}/{spec['tema']}: {resumen}", flush=True)
        for a in acciones:
            if a["tipo"] in ("omitida",):
                print(f"   ! {a['ficha']}: {a['motivo']}", flush=True)
            elif a["tipo"] in ("reemplazar", "crear"):
                print(f"   - {a['tipo']} {a['ficha']} «{(a['titulo'] or '(título sin cambios)')[:70]}» ({len(a['texto'])} caracteres"
                      + (f", {a['n_cambios']} cambios puntuales" if a.get("n_cambios") else "") + ")", flush=True)
        if args.aplicar:
            total += aplicar_acciones(db, coleccion, spec["bloque"], spec["tema"], acciones)
    print(f"✅ {total} fichas escritas" if args.aplicar else "Vista previa: no se ha escrito nada")


if __name__ == "__main__":
    main()
