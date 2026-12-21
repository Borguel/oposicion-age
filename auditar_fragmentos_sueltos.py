"""AUDITORÍA (solo lectura) de FRAGMENTOS SUELTOS: texto que está al principio de una ficha (antes de su primera cabecera de precepto) y que NO es la continuación
del último precepto de la ficha anterior. Suele ser texto de otro precepto desplazado al cargar el PDF (p. ej. el principio de la ficha tras el art. 11 del RDLeg
2/2015 era un trozo del art. 12). Para cada uno se averigua a qué precepto del BOE pertenece y se clasifica:
  continuacion  el texto es del mismo precepto que acaba la ficha anterior (artículo partido, quizá con redacción antigua): normal.
  duplicado     pertenece a un precepto que YA está guardado en su sitio con ese mismo texto: sobra.
  incompleto    pertenece a un precepto guardado cuyo texto no lo incluye: ese precepto está incompleto (falta este trozo).
  huerfano      pertenece a un precepto del BOE que no está guardado en esa norma.
  desconocido   no se reconoce en ningún precepto vigente.
USO:  python auditar_fragmentos_sueltos.py [--oposiciones GACE,AGE] [--export RUTA]
"""
import argparse
import collections
import sys

import auditar_cobertura_temario as aud
import cargar_temario_gace_iii1 as base
import refrescar_articulos_temario as ref

MIN_PALABRAS = 25
UMBRAL = 0.9


def _contenido(frag_palabras, texto_palabras):
    """Fracción de los grupos de 4 palabras de `frag` que aparecen en `texto`."""
    f = aud._shingles(frag_palabras)
    return len(f & aud._shingles(texto_palabras)) / max(len(f), 1)


def clasificar_cabeza(cabeza, clave_prev, boe, guardados):
    """(clase, clave) de una cabeza suelta. `guardados`: {clave: texto guardado de la norma}."""
    pal = aud.palabras(cabeza)
    if clave_prev in boe and _contenido(pal, aud.palabras(boe[clave_prev]["texto"])) >= UMBRAL:
        return "continuacion", clave_prev
    mejor, mejor_c = None, 0.0
    for k, v in boe.items():
        if v["derogado"]:
            continue
        c = _contenido(pal, aud.palabras(v["texto"]))
        if c > mejor_c:
            mejor, mejor_c = k, c
    if mejor is None or mejor_c < UMBRAL:
        return "desconocido", None
    if mejor not in guardados:
        return "huerfano", mejor
    return ("duplicado" if _contenido(pal, aud.palabras(guardados[mejor])) >= UMBRAL else "incompleto"), mejor


def analizar_norma(fichas, boe):
    """Lista de dicts {ficha, palabras, clase, precepto, empieza} de las cabezas sueltas de una norma."""
    guardados = aud.preceptos_guardados(fichas)
    salida = []
    prev_clave = None
    for i, f in enumerate(fichas):
        texto = f["texto"]
        cortes = ref.segmentos(texto)
        if i > 0 and cortes and cortes[0][0] > 0 and prev_clave is not None:
            cabeza = aud.texto_para_comparar([{"texto": texto[:cortes[0][0]]}])
            if len(aud.palabras(cabeza)) >= MIN_PALABRAS:
                clase, clave = clasificar_cabeza(cabeza, prev_clave, boe, guardados)
                if clase != "continuacion":
                    salida.append({"ficha": f["id"], "palabras": len(aud.palabras(cabeza)), "clase": clase, "precepto": clave,
                                   "empieza": " ".join(cabeza.split())[:90], "_idx": i, "_fin": cortes[0][0], "_cabeza_cruda": texto[:cortes[0][0]]})
        if cortes:
            prev_clave = cortes[-1][2]
    return salida


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--oposiciones", default="")
    ap.add_argument("--export", default="")
    args = ap.parse_args()
    ops = {o.strip() for o in args.oposiciones.split(",") if o.strip()} or None
    if args.export:
        temas = aud.cargar_desde_export(args.export, ops)
    else:
        db = base._db()
        if db is None:
            sys.exit("Sin credenciales de Firebase.")
        temas = aud.cargar_desde_firestore(db, ops)
    ids, xmls = {}, {}
    total = collections.Counter()
    for t in temas:
        if t["op"] in aud.EXCLUIDAS:
            continue
        normas, _ = aud.agrupar_normas(t)
        for titulo, fichas in normas.items():
            if titulo not in ids:
                ids[titulo] = aud.resolver_boe_id(titulo)
            bid = ids[titulo]
            if not bid:
                continue
            if bid not in xmls:
                try:
                    xmls[bid] = aud.preceptos_boe(aud._descargar_xml(bid))
                except Exception:  # noqa: BLE001
                    xmls[bid] = None
            if not xmls[bid]:
                continue
            for r in analizar_norma(fichas, xmls[bid]):
                total[r["clase"]] += 1
                print(f"[{r['clase']}] {t['op']}/{t['bloque']}/{t['tema']}/{r['ficha']} {titulo[:45]} → {r['precepto']} ({r['palabras']} palabras): {r['empieza']!r}", flush=True)
    print("RESUMEN:", dict(total))


if __name__ == "__main__":
    main()
