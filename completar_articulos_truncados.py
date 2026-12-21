"""COMPLETA artículos del temario que quedaron CORTADOS al final de una ficha cuya continuación NO está al principio de la ficha siguiente
(la continuación se perdió o está desplazada al principio de otra ficha de la misma norma). Caso típico del texto cargado de PDF.

Para cada artículo/disposición guardado cuyo texto es un PREFIJO estricto del texto vigente del BOE y llega justo al final de su ficha:
  1. se sustituye por el texto vigente completo del BOE;
  2. si el trozo que falta aparece al principio de otra ficha de la misma norma, se quita de allí (para no dejarlo suelto y duplicado).
Garantías: --preview no escribe; --aplicar guarda la ficha anterior en `backup_completar_articulos_truncados` y solo cambia un tramo si su texto
no ha variado desde la vista previa. Sin IA, sin coste.
USO:  python completar_articulos_truncados.py --preview|--aplicar [--oposiciones AGE,GACE] [--export RUTA]
"""
import argparse
import json
import re
import sys
import time
from datetime import datetime

import auditar_cobertura_temario as aud
import auditar_fragmentos_sueltos as frag
import boe_texto
import boe_web
import cargar_temario_gace_iii1 as base
import refrescar_articulos_temario as ref
from oposiciones import OPOSICIONES

COL_BACKUP = "backup_completar_articulos_truncados"
MIN_PALABRAS_CABEZA = 6  # palabras que deben coincidir para dar por buena la continuación desplazada


def _limpio(texto):
    return boe_texto.quitar_cabeceras_pdf(texto or "")


def _tokens(texto):
    return aud._tokens_con_posicion(texto)


def _palabras_de_tokens(toks):
    out = []
    for t, _ in toks:
        out += aud.palabras(t)
    return out


def buscar_continuacion(fichas, idx_origen, resto):
    """Busca en las demás fichas de la norma una que EMPIECE con la continuación de `resto` (palabras normalizadas del BOE que faltan).
    Devuelve (idx_ficha, fin_en_caracteres, n_palabras) con el tramo inicial a quitar, o None."""
    if len(resto) < MIN_PALABRAS_CABEZA:
        return None
    for j, f in enumerate(fichas):
        if j == idx_origen:
            continue
        texto = f["texto"]
        pal, fin = [], None
        for tok, pos in _tokens(texto):
            nuevas = aud.palabras(tok)
            if pal + nuevas != resto[:len(pal) + len(nuevas)]:
                break
            pal += nuevas
            fin = pos + len(tok)
            if len(pal) == len(resto):
                break
        if fin is not None and len(pal) >= MIN_PALABRAS_CABEZA:
            while fin < len(texto) and texto[fin] in ".,;:)»":  # puntuación pegada a la última palabra
                fin += 1
            return j, fin, len(pal)
    return None


def _cabeza_desplazada(fichas, idx_origen, texto_nuevo, minimo=0.9, min_palabras=40):
    """Cabeza de OTRA ficha de la norma (hasta su primera cabecera de precepto) que ya está entera dentro de `texto_nuevo`: es un trozo del mismo precepto que
    quedó desplazado (p. ej. la tabla de una disposición pegada a la ficha de otra). Devuelve el dato de retirada o None."""
    ref_sh = aud._shingles_por_parrafo(texto_nuevo)
    for j, f in enumerate(fichas):
        if j == idx_origen:
            continue
        cortes = ref.segmentos(f["texto"])
        if not cortes or cortes[0][0] <= 0:
            continue
        cabeza = f["texto"][:cortes[0][0]]
        pal = aud.palabras(cabeza)
        if len(pal) < min_palabras:
            continue
        sh = aud._shingles_por_parrafo(cabeza)
        if len(sh & ref_sh) / max(len(sh), 1) >= minimo:
            return {"ficha": f["id"], "palabras": len(pal), "hash_antes": ref._h(cabeza), "texto": cabeza.strip()[:200], "_ini": 0, "_fin": len(cabeza)}
    return None


def _en_medio_de_otra_ficha(fichas, idx_origen, resto, n=8):
    """¿Aparecen las primeras `n` palabras de lo que falta dentro de otra ficha de la norma (no al principio)?"""
    clave = " ".join(resto[:n])
    for j, f in enumerate(fichas):
        if j != idx_origen and clave in " ".join(aud.palabras(f["texto"])):
            return True
    return False


def planificar_norma(fichas, boe, ctx, forzar=(), web_de=None):
    """Acciones de UNA norma de un tema. Devuelve (acciones, manuales). `forzar`: claves «OP/bloque/tema/precepto» que se sustituyen por el texto
    vigente aunque no sean un prefijo del BOE (artículo reformado que queda dentro de una sola ficha y que el refresco no pudo tocar)."""
    acciones, manuales = [], []
    for i, f in enumerate(fichas):
        texto = f["texto"]
        for ini, fin, clave in ref.segmentos(texto):
            if clave not in boe or boe[clave]["derogado"]:
                continue
            clave_completa = f"{ctx['op']}/{ctx['bloque']}/{ctx['tema']}/{clave}"
            if clave_completa in forzar:
                antes = texto[ini:fin]
                ancla = forzar[clave_completa] if isinstance(forzar, dict) else ""
                if ancla:  # texto de la WEB del BOE (trae las tablas con sus cifras; el XML las aplana y pierde los valores)
                    nuevo_texto = (web_de or boe_web.texto_web)(ctx["boe_id"], ancla)
                    sim = max(aud.similitud(nuevo_texto or "", antes)) if nuevo_texto else 0
                    minimo = 0.5
                else:
                    nuevo_texto = boe[clave]["texto"]
                    sim = aud.similitud(nuevo_texto, antes)[0]
                    minimo = 0.8
                if nuevo_texto and aud.palabras(nuevo_texto) == aud.palabras(antes):
                    continue  # ya está igual que el vigente
                if nuevo_texto and sim >= minimo:  # es el mismo precepto (reformado), no otro
                    accion = {**ctx, "ficha": f["id"], "precepto": clave, "hash_antes": ref._h(antes), "antes": antes.strip()[-200:],
                              "palabras_guardadas": len(aud.palabras(antes)), "palabras_boe": len(aud.palabras(nuevo_texto)),
                              "_ini": ini, "_fin": fin, "_nuevo": nuevo_texto.strip() + "\n\n", "retirar": None}
                    if ancla:
                        accion["retirar"] = _cabeza_desplazada(fichas, i, nuevo_texto)
                    acciones.append(accion)
                else:
                    manuales.append({**ctx, "precepto": clave, "motivo": "forzado, pero el texto guardado se parece demasiado poco al vigente: revisar a mano"})
                continue
            if not (fin >= len(texto.rstrip()) and i + 1 < len(fichas) and not ref._empieza_con_cabecera(fichas[i + 1]["texto"])):
                continue
            pg = aud.palabras(_limpio(aud.texto_para_comparar([{"texto": texto[ini:fin]}])))
            pb = aud.palabras(boe[clave]["texto"])
            if not pb or not pg or len(pg) > len(pb):
                continue
            # la ficha puede cortar una palabra por la mitad («interr|upción»): la última palabra guardada es entonces un trozo de la vigente
            if pg == pb[:len(pg)]:
                resto = pb[len(pg):]
            elif pg[:-1] == pb[:len(pg) - 1] and pb[len(pg) - 1].startswith(pg[-1]) and pb[len(pg) - 1] != pg[-1]:
                resto = [pb[len(pg) - 1][len(pg[-1]):]] + pb[len(pg):]
            else:
                continue
            if not resto:
                continue
            # ¿la ficha siguiente continúa donde se cortó? entonces no hay nada que arreglar
            sig = aud.palabras(_limpio(fichas[i + 1]["texto"]))
            if sig[:min(8, len(resto))] == resto[:min(8, len(resto))]:
                continue
            if len(resto) >= 20 and not buscar_continuacion(fichas, i, resto) and _en_medio_de_otra_ficha(fichas, i, resto):
                manuales.append({**ctx, "ficha": f["id"], "precepto": clave,
                                 "motivo": "la continuación está en medio de otra ficha (p. ej. una tabla recolocada): no se toca, revisar a mano"})
                continue
            antes = texto[ini:fin]
            nuevo = boe[clave]["texto"].strip() + "\n\n"
            accion = {**ctx, "ficha": f["id"], "precepto": clave, "hash_antes": ref._h(antes), "antes": antes.strip()[-200:],
                      "palabras_guardadas": len(pg), "palabras_boe": len(pb), "_ini": ini, "_fin": fin, "_nuevo": nuevo, "retirar": None}
            acciones.append(accion)
            cont = buscar_continuacion(fichas, i, resto)
            if cont:
                j, fin_j, n = cont
                trozo = fichas[j]["texto"][:fin_j]
                accion["retirar"] = {"ficha": fichas[j]["id"], "palabras": n, "hash_antes": ref._h(trozo), "texto": trozo.strip()[:200],
                                     "_ini": 0, "_fin": fin_j}
            elif len(resto) > 3:
                manuales.append({**ctx, "precepto": clave, "motivo": f"completado con el BOE, pero la continuación ({len(resto)} palabras) no está al principio de ninguna ficha: revisar si hay texto suelto"})
    return acciones, manuales


_EMPIEZA_CON_CABECERA = re.compile(r"^\s*(?:Disposici[óo]n|Art[íi]culo|ART[ÍI]CULO|DISPOSICI[ÓO]N)\b")


def _cabecera_al_final_de_la_anterior(fichas, idx, boe, clave, ventana=700):
    """¿El título del precepto (p. ej. «Disposición adicional cuadragésima quinta») aparece en el final de la ficha anterior? Entonces el fragmento es SU CUERPO."""
    if idx == 0 or clave not in boe:
        return False
    etiqueta = " ".join(aud.palabras(boe[clave]["texto"].strip().split("\n")[0])[:4])
    cola = " ".join(aud.palabras(fichas[idx - 1]["texto"][-ventana:]))
    return bool(etiqueta) and etiqueta in cola


def planificar_sueltos(fichas, boe, ctx):
    """Acciones para los FRAGMENTOS SUELTOS (ver auditar_fragmentos_sueltos) de UNA norma. Solo se tocan los de clase «duplicado» y «huerfano» (se retiran) y los
    «incompleto» (se completa el precepto al que pertenecen con el texto del BOE y se retira el fragmento). Nunca una cabeza que empieza por una cabecera de
    precepto (puede ser un precepto guardado con una numeración que no se reconoce, p. ej. «Disposición adicional trigésima novena»)."""
    acciones, manuales = [], []
    for r in frag.analizar_norma(fichas, boe):
        cruda = r["_cabeza_cruda"]
        if r["clase"] not in ("duplicado", "huerfano", "incompleto") or _EMPIEZA_CON_CABECERA.match(cruda):
            continue
        f = fichas[r["_idx"]]
        if r["clase"] == "huerfano" and _cabecera_al_final_de_la_anterior(fichas, r["_idx"], boe, r["precepto"]):
            manuales.append({**ctx, "precepto": r["precepto"], "motivo": "la cabecera del precepto está al final de la ficha anterior (numeración no reconocida): es su cuerpo, no se toca"})
            continue
        retirar = {"ficha": f["id"], "palabras": r["palabras"], "hash_antes": ref._h(cruda), "texto": cruda.strip()[:200], "_ini": 0, "_fin": r["_fin"]}
        if r["clase"] in ("duplicado", "huerfano"):
            acciones.append({**ctx, "ficha": f["id"], "precepto": f"suelto:{r['precepto']}", "hash_antes": retirar["hash_antes"], "antes": cruda.strip()[-200:],
                             "palabras_guardadas": r["palabras"], "palabras_boe": 0, "_ini": 0, "_fin": r["_fin"], "_nuevo": "", "retirar": None, "clase": r["clase"]})
            continue
        # incompleto: el precepto debe estar guardado UNA sola vez en la norma para poder completarlo sin ambigüedad
        sitios = [(j, a, b) for j, g in enumerate(fichas) for a, b, k in ref.segmentos(g["texto"]) if k == r["precepto"]]
        if len(sitios) != 1:
            manuales.append({**ctx, "precepto": r["precepto"], "motivo": f"fragmento suelto «incompleto» pero el precepto aparece {len(sitios)} veces: revisar a mano"})
            continue
        j, a, b = sitios[0]
        antes = fichas[j]["texto"][a:b]
        acciones.append({**ctx, "ficha": fichas[j]["id"], "precepto": r["precepto"], "hash_antes": ref._h(antes), "antes": antes.strip()[-200:],
                         "palabras_guardadas": len(aud.palabras(antes)), "palabras_boe": len(aud.palabras(boe[r["precepto"]]["texto"])),
                         "_ini": a, "_fin": b, "_nuevo": boe[r["precepto"]]["texto"].strip() + "\n\n", "retirar": retirar, "clase": "incompleto"})
    return acciones, manuales


def planificar(temas, descargar_xml=None, buscar=None, forzar=(), web_de=None, modo="truncados"):
    descargar_xml = descargar_xml or aud._descargar_xml
    ids, xmls = {}, {}
    acciones, manuales = [], []
    inicio = time.time()
    for t in temas:
        normas, _ = aud.agrupar_normas(t)
        print(f"[{time.time() - inicio:6.0f}s] {t['op']}/{t['bloque']}/{t['tema']}: {len(normas)} normas, {len(t['fichas'])} fichas", flush=True)
        for titulo, fichas in normas.items():
            if titulo not in ids:
                ids[titulo] = aud.resolver_boe_id(titulo, buscar)
            boe_id = ids[titulo]
            if not boe_id or "[inclusi" in titulo.lower():
                continue
            if boe_id not in xmls:
                try:
                    xmls[boe_id] = aud.preceptos_boe(descargar_xml(boe_id))
                except Exception:  # noqa: BLE001
                    xmls[boe_id] = None
            if not xmls[boe_id]:
                continue
            ctx = {"op": t["op"], "bloque": t["bloque"], "tema": t["tema"], "norma": titulo[:150], "boe_id": boe_id}
            a, m = (planificar_sueltos(fichas, xmls[boe_id], ctx) if modo == "sueltos" else planificar_norma(fichas, xmls[boe_id], ctx, forzar, web_de))
            acciones += a
            manuales += m
    return acciones, manuales


def _ediciones(acciones):
    """{(op, bloque, tema, ficha): [(ini, fin, texto_nuevo, hash_antes, etiqueta)]}"""
    ed = {}
    for a in acciones:
        ed.setdefault((a["op"], a["bloque"], a["tema"], a["ficha"]), []).append((a["_ini"], a["_fin"], a["_nuevo"], a["hash_antes"], a["precepto"]))
        r = a.get("retirar")
        if r:
            ed.setdefault((a["op"], a["bloque"], a["tema"], r["ficha"]), []).append((r["_ini"], r["_fin"], "", r["hash_antes"], "retirada de la continuación de " + a["precepto"]))
    return ed


def aplicar_texto(texto, ediciones):
    """Aplica ediciones (de abajo arriba) a un texto. Devuelve (nuevo_texto, aplicadas, omitidas)."""
    nuevo, hechas, omitidas = texto, 0, []
    for ini, fin, repl, h, et in sorted(ediciones, key=lambda e: -e[0]):
        if ref._h(nuevo[ini:fin]) != h:
            omitidas.append({"precepto": et, "motivo": "el texto cambió desde la vista previa"})
            continue
        nuevo = nuevo[:ini] + repl + nuevo[fin:]
        hechas += 1
    return nuevo, hechas, omitidas


def aplicar_acciones(db, acciones):
    fecha = datetime.utcnow().isoformat()
    hechas, omitidas = 0, []
    for (op, bloque, tema, ficha), eds in _ediciones(acciones).items():
        coleccion = OPOSICIONES[op]["coleccion_temario"]
        refd = db.collection(coleccion).document(bloque).collection("temas").document(tema).collection("subbloques").document(ficha)
        snap = refd.get()
        texto = (snap.to_dict() or {}).get("texto", "") if snap.exists else ""
        nuevo, n, om = aplicar_texto(texto, eds)
        omitidas += [{**o, "ficha": f"{op}/{bloque}/{tema}/{ficha}"} for o in om]
        if n:
            db.collection(COL_BACKUP).document(f"{coleccion}__{bloque}__{tema}__{ficha}".replace(" ", "_")).set(
                {"coleccion": coleccion, "bloque": bloque, "tema": tema, "sub": ficha, "datos": snap.to_dict() or {}, "fecha": fecha})
            refd.update({"texto": nuevo})
            hechas += n
    return hechas, omitidas


def _publico(a):
    return {k: v for k, v in a.items() if not k.startswith("_")}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--preview", action="store_true")
    ap.add_argument("--aplicar", action="store_true")
    ap.add_argument("--oposiciones", default="")
    ap.add_argument("--export", default="")
    ap.add_argument("--modo", choices=("truncados", "sueltos"), default="truncados", help="truncados: artículos cortados; sueltos: fragmentos sueltos al principio de una ficha")
    ap.add_argument("--forzar", default="", help="«OP/bloque/tema/art:N» o «OP/bloque/tema/art:N=ancla_web» separados por comas: sustituir por el texto vigente (del XML, o de la web del BOE si hay ancla, con sus tablas) aunque no esté cortado")
    args = ap.parse_args()
    if not (args.preview or args.aplicar):
        sys.exit("Indica --preview o --aplicar.")
    ops = {o.strip() for o in args.oposiciones.split(",") if o.strip()} or None
    db = None
    if args.export:
        if args.aplicar:
            sys.exit("--export solo sirve para --preview.")
        temas = aud.cargar_desde_export(args.export, ops)
    else:
        db = base._db()
        if db is None:
            sys.exit("Sin credenciales de Firebase.")
        temas = aud.cargar_desde_firestore(db, ops)
    forzar = {}
    for e in (x.strip() for x in args.forzar.split(",") if x.strip()):
        clave, _, ancla = e.partition("=")
        forzar[clave.strip()] = ancla.strip()
    acciones, manuales = planificar(temas, forzar=forzar, modo=args.modo)
    print(f"{len(acciones)} artículos a completar, {sum(1 for a in acciones if a.get('retirar'))} con continuación desplazada que se retira, {len(manuales)} avisos")
    with open("preview_completar_articulos_truncados.json", "w", encoding="utf-8") as f:
        json.dump({"acciones": [_publico(a) for a in acciones], "manuales": manuales}, f, ensure_ascii=False, indent=1)
    for a in acciones:
        r = a.get("retirar")
        print(f"- {a['op']}/{a['bloque']}/{a['tema']}/{a['ficha']} {a['norma'][:50]} {a['precepto']} ({a['palabras_guardadas']}→{a['palabras_boe']} palabras)"
              + (f"; retira {r['palabras']} palabras al principio de {r['ficha']}" if r else "; sin continuación suelta"))
        print(f"    termina en: …{a['antes'][-90:]!r}")
        if r:
            print(f"    retira:     «{r['texto'][:90]!r}…»")
    for m in manuales:
        print(f"? {m['op']}/{m['bloque']}/{m['tema']} {m['norma'][:50]} {m['precepto']} -> {m['motivo']}")
    if args.aplicar:
        hechas, omitidas = aplicar_acciones(db, acciones)
        print(f"✅ {hechas} ediciones aplicadas; {len(omitidas)} omitidas: {omitidas[:5]}")


if __name__ == "__main__":
    main()
