"""LIMPIEZA de las notas de «historia legislativa» que el BOE incrusta en el texto consolidado y que quedaron en las fichas ya
guardadas del temario («Se modifica el apartado 2 por el art. 128.1 del Real Decreto-ley 6/2023… Ref. BOE-A-…»).
No son texto de la norma y no sirven para estudiar. Solo se quitan líneas que EMPIEZAN como una de esas notas
(`boe_texto.quitar_notas_consolidadas`), el articulado no se toca.

Garantías: --preview no escribe nada y deja `preview_limpiar_notas_temario.json` (por oposición: fichas afectadas, líneas y
caracteres que se quitarían, ejemplos); --aplicar guarda antes cada ficha original en `backup_limpieza_notas_temario` y solo
cambia el campo `texto`. Una ficha cuyo texto se reduciría más de `--max-reduccion` (por defecto un 50 %) o quedaría vacío NO se toca
y se lista para revisarla. Las preguntas ya generadas no se tocan.

FICHAS «SOLO NOTAS» (las que el umbral deja fuera): con `--max-reduccion 0.95` se limpian las que conservan articulado (p. ej. un artículo
con muchas reformas) y con `--retirar-vacias` (solo con --aplicar) se BORRA la ficha que quedaría vacía —solo notas de historia legislativa,
sin articulado— si no es la única de su tema y ninguna pregunta del banco la tiene como origen; antes se guarda su documento íntegro en
`backup_fichas_solo_notas`.

USO:  python limpiar_notas_temario.py --preview | --aplicar [--oposiciones AGE,GACE] [--max-reduccion 0.95] [--retirar-vacias]
"""
import argparse
import json
import sys
from datetime import datetime

import boe_texto
import cargar_temario_gace_iii1 as base
from oposiciones import OPOSICIONES

COL_BACKUP = "backup_limpieza_notas_temario"
COL_BACKUP_VACIAS = "backup_fichas_solo_notas"
MAX_REDUCCION = 0.5  # una ficha que perdería más de esta fracción de su texto se deja sin tocar (revisión manual)
MOTIVO_PREGUNTAS = "alguna pregunta del banco la usa como origen"
MIN_PALABRAS_RESTANTES = 3  # con umbral alto, lo que queda tras limpiar debe ser al menos esto (no un residuo)


def analizar_texto(texto):
    """(texto_limpio, lineas_quitadas) de una ficha."""
    texto = texto or ""
    limpio = boe_texto.quitar_notas_consolidadas(texto, conservar_efecto_pendiente=True)
    quitadas = [ln.strip() for ln in texto.split("\n") if ln.strip() and boe_texto.es_nota_consolidada(ln, conservar_efecto_pendiente=True)]
    return limpio, quitadas


def notas_conservadas(texto):
    """Líneas que parecen nota pero avisan de un efecto pendiente: se conservan y se listan en la vista previa."""
    return [ln.strip() for ln in (texto or "").split("\n")
            if boe_texto.es_nota_consolidada(ln) and not boe_texto.es_nota_consolidada(ln, conservar_efecto_pendiente=True)]


def es_seguro(original, limpio, max_reduccion=MAX_REDUCCION):
    """El cambio solo se aplica si queda texto y no se pierde más de `max_reduccion` del original. Con un umbral alto (>0,5) se
    exige además que queden al menos MIN_PALABRAS_RESTANTES palabras."""
    if not limpio.strip():
        return False
    if max_reduccion > MAX_REDUCCION and len(limpio.split()) < MIN_PALABRAS_RESTANTES:
        return False
    return len(limpio) >= len(original) * (1 - max_reduccion)


def motivo_no_retirable(db, oposicion, coleccion, bloque, tema, fid, n_fichas_tema):
    """None si la ficha vacía (solo notas) se puede borrar; si no, el motivo. Condiciones: no es la única ficha de su tema y ninguna
    pregunta del banco de la oposición la tiene en `fichas_origen`."""
    if n_fichas_tema <= 1:
        return "es la única ficha del tema"
    etiqueta = f"{bloque}-{tema}-{fid}"
    try:
        from banco_preguntas_ia import coleccion_banco_preguntas
        consulta = db.collection(coleccion_banco_preguntas(oposicion)).where("fichas_origen", "array_contains", etiqueta).limit(1)
        if any(True for _ in consulta.stream()):
            return MOTIVO_PREGUNTAS
    except Exception as e:  # sin poder comprobarlo, no se borra
        return f"no se pudo comprobar las preguntas ({type(e).__name__})"
    return None


def recorrer(db, coleccion):
    """Genera (bloque_id, tema_id, ref_ficha, id_ficha, datos) de todas las fichas de una colección de temario."""
    # Cada nivel se lee ENTERO antes de recorrerlo: un stream de Firestore abierto mientras se escribe durante minutos acaba en
    # DEADLINE_EXCEEDED (visto con GACE, 2.489 fichas).
    for bloque in list(db.collection(coleccion).stream()):
        for tema in list(bloque.reference.collection("temas").stream()):
            for ficha in list(tema.reference.collection("subbloques").stream()):
                yield bloque.id, tema.id, ficha.reference, ficha.id, ficha.to_dict() or {}


def procesar(db, coleccion, aplicar=False, max_reduccion=MAX_REDUCCION, retirar_vacias=False, oposicion=None, permitir_con_preguntas=()):
    informe = {"fichas": 0, "afectadas": 0, "lineas": 0, "caracteres": 0, "omitidas_por_seguridad": [], "ejemplos": [], "conservadas": 0, "ejemplos_conservadas": [], "por_tema": {}, "abiertas": 0, "ejemplos_abiertas": [],
               "solo_notas_vacias": 0, "solo_notas_retiradas": 0, "solo_notas_no_retirables": [], "ejemplos_vacias": [], "ejemplos_parciales_altas": [], "parciales_altas": 0}
    fecha = datetime.utcnow().isoformat()
    # Se lee TODO antes de escribir (un stream abierto durante minutos de escrituras acaba en DEADLINE_EXCEEDED) y así se cuenta cuántas fichas tiene cada tema.
    fichas_todas = list(recorrer(db, coleccion))
    por_tema = {}
    for bloque, tema, _ref, _fid, _datos in fichas_todas:
        por_tema[(bloque, tema)] = por_tema.get((bloque, tema), 0) + 1
    for bloque, tema, ref, fid, datos in fichas_todas:
        informe["fichas"] += 1
        original = datos.get("texto") or ""
        limpio, quitadas = analizar_texto(original)
        for ln_cons in notas_conservadas(original):
            informe["conservadas"] += 1
            if len(informe["ejemplos_conservadas"]) < 8:
                informe["ejemplos_conservadas"].append({"ficha": f"{bloque}/{tema}/{fid}", "linea": ln_cons[:260]})
        if not quitadas or limpio == original.strip():
            continue
        ruta = f"{bloque}/{tema}/{fid}"
        # notas que acaban en «Redacción anterior: "» (la redacción vieja iba en párrafos aparte): se anota qué hay justo después para comprobar que no queda texto suelto
        lineas_orig = original.split("\n")
        for k, ln_orig in enumerate(lineas_orig):
            if ln_orig.rstrip().endswith('Redacción anterior: "') and boe_texto.es_nota_consolidada(ln_orig, conservar_efecto_pendiente=True):
                informe["abiertas"] += 1
                if len(informe["ejemplos_abiertas"]) < 6:
                    siguiente = next((x.strip() for x in lineas_orig[k + 1:] if x.strip()), "")
                    informe["ejemplos_abiertas"].append({"ficha": ruta, "siguiente": siguiente[:200]})
        if not limpio.strip():
            # FICHA «SOLO NOTAS»: todas sus líneas son notas de historia legislativa, sin articulado.
            informe["solo_notas_vacias"] += 1
            if len(informe["ejemplos_vacias"]) < 6:
                informe["ejemplos_vacias"].append({"ficha": ruta, "caracteres": len(original), "empieza": original.strip()[:120]})
            if not retirar_vacias:
                informe["omitidas_por_seguridad"].append({"ficha": ruta, "antes": len(original), "despues": 0})
                continue
            motivo = motivo_no_retirable(db, oposicion, coleccion, bloque, tema, fid, por_tema[(bloque, tema)])
            if motivo == MOTIVO_PREGUNTAS and ruta in permitir_con_preguntas:
                motivo = None  # decisión expresa del dueño tras revisar esas preguntas contra el BOE (las preguntas NO se tocan)
            if motivo:
                informe["solo_notas_no_retirables"].append({"ficha": ruta, "motivo": motivo})
                continue
            informe["solo_notas_retiradas"] += 1
            por_tema[(bloque, tema)] -= 1
            if aplicar:
                db.collection(COL_BACKUP_VACIAS).document(f"{coleccion}__{bloque}__{tema}__{fid}".replace(" ", "_").replace("/", "_")).set(
                    {"coleccion": coleccion, "bloque": bloque, "tema": tema, "sub": fid, "datos": datos, "fecha": fecha})
                ref.delete()
            continue
        if not es_seguro(original, limpio, max_reduccion):
            informe["omitidas_por_seguridad"].append({"ficha": ruta, "antes": len(original), "despues": len(limpio)})
            continue
        if len(limpio) < len(original) * (1 - MAX_REDUCCION):
            # solo se limpia por haber subido el umbral: ficha con articulado y más de la mitad de notas
            informe["parciales_altas"] += 1
            if len(informe["ejemplos_parciales_altas"]) < 6:
                informe["ejemplos_parciales_altas"].append({"ficha": ruta, "antes": len(original), "despues": len(limpio), "queda": limpio[:120]})
        informe["afectadas"] += 1
        informe["lineas"] += len(quitadas)
        informe["caracteres"] += len(original) - len(limpio)
        informe["por_tema"][f"{bloque}/{tema}"] = informe["por_tema"].get(f"{bloque}/{tema}", 0) + 1
        if len(informe["ejemplos"]) < 6:
            informe["ejemplos"].append({"ficha": ruta, "lineas_quitadas": [ln[:200] for ln in quitadas[:3]]})
        if aplicar:
            db.collection(COL_BACKUP).document(f"{coleccion}__{bloque}__{tema}__{fid}".replace(" ", "_").replace("/", "_")).set(
                {"coleccion": coleccion, "bloque": bloque, "tema": tema, "sub": fid, "datos": datos, "fecha": fecha})
            ref.update({"texto": limpio})
    return informe


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--preview", action="store_true")
    ap.add_argument("--aplicar", action="store_true")
    ap.add_argument("--oposiciones", default="", help="Claves separadas por comas (por defecto todas)")
    ap.add_argument("--max-reduccion", type=float, default=MAX_REDUCCION, help="fracción máxima de texto que puede perder una ficha (0-1; defecto 0,5)")
    ap.add_argument("--permitir-con-preguntas", default="", help="rutas bloque/tema/sub (separadas por comas) de fichas solo-notas que se retiran aunque alguna pregunta las cite, tras revisarlas")
    ap.add_argument("--retirar-vacias", action="store_true", help="borrar (con copia en backup_fichas_solo_notas) las fichas que solo contienen notas")
    args = ap.parse_args()
    if not 0 < args.max_reduccion <= 1:
        sys.exit("--max-reduccion debe estar entre 0 (excluido) y 1.")
    if args.retirar_vacias and not args.aplicar and not args.preview:
        sys.exit("--retirar-vacias va con --preview o --aplicar.")
    if not (args.preview or args.aplicar):
        sys.exit("Indica --preview o --aplicar.")
    db = base._db()
    if db is None:
        sys.exit("Sin credenciales de Firebase.")
    claves = [c.strip() for c in args.oposiciones.split(",") if c.strip()] or list(OPOSICIONES)
    desconocidas = [c for c in claves if c not in OPOSICIONES]
    if desconocidas:
        sys.exit(f"Oposiciones desconocidas: {desconocidas}")
    informe = {}
    for clave in claves:
        coleccion = OPOSICIONES[clave]["coleccion_temario"]
        informe[clave] = {"coleccion": coleccion, **procesar(db, coleccion, aplicar=args.aplicar, max_reduccion=args.max_reduccion, retirar_vacias=args.retirar_vacias, oposicion=clave,
                                                          permitir_con_preguntas={r.strip() for r in args.permitir_con_preguntas.split(",") if r.strip()})}
        r = informe[clave]
        print(f"{clave}: {r['fichas']} fichas, {r['afectadas']} con notas ({r['lineas']} líneas, {r['caracteres']} caracteres), "
              f"{len(r['omitidas_por_seguridad'])} omitidas por seguridad, {r['conservadas']} notas conservadas por efecto pendiente, {r['abiertas']} acaban en «Redacción anterior: \"», "
              f"{r['solo_notas_vacias']} fichas solo-notas ({r['solo_notas_retiradas']} {'retiradas' if args.aplicar else 'a retirar'}, {len(r['solo_notas_no_retirables'])} no retirables), "
              f"{r['parciales_altas']} con articulado y >50 % de notas" + (" -> LIMPIADAS" if args.aplicar else " (vista previa)"))
    with open("preview_limpiar_notas_temario.json", "w", encoding="utf-8") as f:
        json.dump(informe, f, ensure_ascii=False, indent=2)
    print(json.dumps({k: {"conservadas": v["ejemplos_conservadas"], "omitidas": v["omitidas_por_seguridad"][:10], "abiertas": v["ejemplos_abiertas"], "ejemplos_vacias": v["ejemplos_vacias"], "no_retirables": v["solo_notas_no_retirables"], "ejemplos_parciales_altas": v["ejemplos_parciales_altas"]} for k, v in informe.items()}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
