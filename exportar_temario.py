"""Copia legible del temario y de lo pendiente de revisar, para guardarla en
GitHub (rama `temario-export`) cada día.

Por qué existe: el temario vive SOLO en Firestore y quien lo mantiene no es
jurista. Con esta copia (a) el temario tiene historial por diff y copia de
seguridad, y (b) Claude puede leerlo y revisar los cambios ANTES de aplicarlos
sin acceso a la base de datos. Solo lectura sobre Firestore.

generar_export(db) devuelve {"archivos": {ruta: texto}, "resumen": {...}}:
- <OPO>/<bloque>/<tema>.md  una por tema, con todas sus fichas
- INDICE.md                 árbol completo con nº de fichas y tamaño
- INFORME.md                comprobaciones de coherencia (vacíos, duplicados,
                            derogados, y si cada tema contiene de verdad la ley
                            que la vigilancia le asigna)
- PENDIENTES.md             propuestas de cambio y avisos oficiales por revisar
"""
import hashlib
import logging
import re
from datetime import datetime, timedelta

from oposiciones import OPOSICIONES, coleccion_temario
from vigilancia_boe import LEYES_VIGILADAS, ficha_coincide_con_ley

logger = logging.getLogger(__name__)

_MIN_CARACTERES_FICHA = 150
_PATRON_DEROGADO = re.compile(r"\(derogad[oa]\)|queda\s+derogad[oa]|derogad[oa]\s+por", re.IGNORECASE)
_MAX_TEXTO_PENDIENTE = 3000


def _hash(texto):
    return hashlib.sha256((texto or "").encode("utf-8")).hexdigest()[:12]


def _limpio(texto, limite=None):
    t = (texto or "").strip()
    return t if not limite or len(t) <= limite else t[:limite] + " […recortado]"


def _leer_temario(db):
    """Devuelve una lista de temas: dicts con op, bloque_id, tema_id, títulos,
    publicado y fichas (id, titulo, texto, fuente, fecha_ingesta)."""
    temas = []
    for op in OPOSICIONES:
        coleccion = coleccion_temario(op)
        for bloque in sorted(db.collection(coleccion).stream(), key=lambda d: d.id):
            bdatos = bloque.to_dict() or {}
            refs_temas = db.collection(coleccion).document(bloque.id).collection("temas")
            for tema in sorted(refs_temas.stream(), key=lambda d: d.id):
                tdatos = tema.to_dict() or {}
                fichas = []
                for sub in sorted(refs_temas.document(tema.id).collection("subbloques").stream(), key=lambda d: d.id):
                    d = sub.to_dict() or {}
                    fichas.append({
                        "id": sub.id, "titulo": (d.get("titulo") or "").strip(), "texto": d.get("texto") or "",
                        "fuente": d.get("fuente") or "", "fecha_ingesta": d.get("fecha_ingesta") or "",
                    })
                temas.append({
                    "op": op, "bloque_id": bloque.id, "tema_id": tema.id,
                    "bloque_titulo": bdatos.get("titulo", bloque.id), "tema_titulo": tdatos.get("titulo", tema.id),
                    "publicado": bool(tdatos.get("publicado", True)) and bool(bdatos.get("publicado", True)),
                    "fichas": fichas,
                })
    return temas


def _md_tema(t):
    lineas = [
        f"# {t['tema_titulo']}",
        "",
        f"- Oposición: **{t['op']}** · bloque: `{t['bloque_id']}` ({t['bloque_titulo']}) · tema: `{t['tema_id']}`",
        f"- Publicado: {'sí' if t['publicado'] else 'NO (borrador)'} · fichas: {len(t['fichas'])}",
        "",
    ]
    if not t["fichas"]:
        lineas.append("_Este tema no tiene fichas._")
    for f in t["fichas"]:
        lineas += [
            f"## Ficha `{f['id']}` — {f['titulo'] or '(sin título)'}",
            f"<!-- hash:{_hash(f['texto'])} · fuente: {f['fuente'] or '-'} · ingesta: {f['fecha_ingesta'] or '-'} -->",
            "",
            f["texto"].strip(),
            "",
        ]
    return "\n".join(lineas).rstrip() + "\n"


def _md_indice(temas):
    lineas = ["# Índice del temario", "", f"_Generado: {datetime.utcnow().isoformat(timespec='minutes')} UTC_", ""]
    por_op = {}
    for t in temas:
        por_op.setdefault(t["op"], []).append(t)
    for op, lista in por_op.items():
        lineas += [f"## {op} — {OPOSICIONES[op]['nombre']}", "", "| Bloque | Tema | Fichas | Caracteres | Publicado |", "|---|---|---|---|---|"]
        for t in lista:
            caracteres = sum(len(f["texto"]) for f in t["fichas"])
            lineas.append(
                f"| {t['bloque_id']} | [{t['tema_id']}]({op}/{t['bloque_id']}/{t['tema_id']}.md) {t['tema_titulo'][:70]} "
                f"| {len(t['fichas'])} | {caracteres:,} | {'sí' if t['publicado'] else 'no'} |".replace(",", ".")
            )
        lineas.append("")
    return "\n".join(lineas)


def informe_coherencia(temas):
    """Comprobaciones automáticas del temario. Devuelve (markdown, nº_alertas)."""
    alertas = 0
    secciones = []
    informativos = []

    def seccion(titulo, items, vacio="Sin hallazgos."):
        nonlocal alertas
        alertas += len(items)
        cuerpo = "\n".join(f"- {i}" for i in items) if items else f"_{vacio}_"
        secciones.append(f"## {titulo} ({len(items)})\n\n{cuerpo}\n")

    def donde(t, f=None):
        base = f"`{t['op']}/{t['bloque_id']}/{t['tema_id']}`"
        return base + (f" ficha `{f['id']}`" if f else "")

    seccion("Temas sin fichas", [donde(t) + f" — {t['tema_titulo'][:80]}" for t in temas if not t["fichas"]])
    seccion("Fichas sin título", [donde(t, f) for t in temas for f in t["fichas"] if not f["titulo"]],
            "Todas las fichas tienen título.")
    seccion(f"Fichas muy cortas (< {_MIN_CARACTERES_FICHA} caracteres)",
            [donde(t, f) + f" — {len(f['texto'].strip())} caracteres" for t in temas for f in t["fichas"]
             if 0 < len(f["texto"].strip()) < _MIN_CARACTERES_FICHA])

    # Mismo texto en fichas de la MISMA oposición (en distintas oposiciones es
    # normal: comparten leyes y bloques de ofimática).
    por_hash = {}
    entre_oposiciones = 0
    for t in temas:
        for f in t["fichas"]:
            if len(f["texto"].strip()) >= _MIN_CARACTERES_FICHA:
                por_hash.setdefault(_hash(f["texto"]), []).append((t["op"], donde(t, f)))
    duplicados = []
    for v in por_hash.values():
        if len(v) < 2:
            continue
        if len({op for op, _ in v}) > 1:
            entre_oposiciones += 1
        por_op = {}
        for op, lugar in v:
            por_op.setdefault(op, []).append(lugar)
        duplicados += [" = ".join(lugares) for lugares in por_op.values() if len(lugares) > 1]
    seccion("Texto duplicado en varias fichas de la misma oposición", duplicados)
    informativos.append(f"{entre_oposiciones} textos se repiten entre distintas oposiciones (normal: comparten leyes y ofimática).")

    n_derogados = sum(1 for t in temas for f in t["fichas"] if _PATRON_DEROGADO.search(f["texto"]))
    informativos.append(
        f"{n_derogados} fichas mencionan artículos «derogados»: el texto consolidado del BOE conserva el marcador "
        "(Derogado) de los artículos derogados, así que es normal y no se cuenta como hallazgo."
    )

    # ¿Cada tema contiene de verdad la ley que la vigilancia le asigna? Es la
    # comprobación que habría evitado el cruce Ley 1/2005 <-> Ley 42/2007.
    mapa = {(t["op"], t["bloque_id"], t["tema_id"]): t for t in temas}
    mapeo = []
    for boe_id, cfg in LEYES_VIGILADAS.items():
        for op, bloque_id, tema_id in cfg["bloque_tema"]:
            t = mapa.get((op, bloque_id, tema_id))
            etiqueta = f"{cfg['nombre'][:70]} ({boe_id}) → `{op}/{bloque_id}/{tema_id}`"
            if t is None:
                mapeo.append(f"{etiqueta}: **el tema no existe**")
                continue
            titulos = [f["titulo"] for f in t["fichas"]]
            resultados = [ficha_coincide_con_ley(x, cfg["nombre"]) for x in titulos]
            distintos = list(dict.fromkeys(x for x in titulos if x))[:6]
            if not titulos:
                mapeo.append(f"{etiqueta}: el tema no tiene fichas")
            elif any(r is True for r in resultados):
                continue
            elif all(r is None for r in resultados):
                # Títulos que son epígrafes, no nombres de norma: no se puede
                # decidir por el título; se deja como aviso suave para revisar el texto.
                mapeo.append(f"{etiqueta}: los títulos son epígrafes, no nombres de norma; comprobar el texto. Títulos: {distintos}")
            else:
                mapeo.append(f"{etiqueta}: **ninguna ficha parece ser de esta ley**. Normas del tema: {distintos}")
    seccion("Ley vigilada ↔ contenido real del tema", mapeo, "Todas las leyes vigiladas tienen su ficha en el tema asignado.")

    total_fichas = sum(len(t["fichas"]) for t in temas)
    cabecera = (
        f"# Informe de coherencia del temario\n\n_Generado: {datetime.utcnow().isoformat(timespec='minutes')} UTC_ · "
        f"{len(temas)} temas · {total_fichas} fichas · **{alertas} hallazgos**\n\n"
    )
    info = "## Solo informativo\n\n" + "\n".join(f"- {i}" for i in informativos) + "\n"
    return cabecera + "\n".join(secciones) + "\n" + info, alertas


def _md_pendientes(db):
    lineas = ["# Pendiente de revisar", "", f"_Generado: {datetime.utcnow().isoformat(timespec='minutes')} UTC_", ""]
    corte = (datetime.utcnow() - timedelta(days=14)).isoformat()
    propuestas = []
    for doc in db.collection("cambios_temario_propuestos").stream():
        d = doc.to_dict() or {}
        estado = d.get("estado", "pendiente")
        if estado == "pendiente" or (estado == "aprobado" and d.get("automatico") and (d.get("fecha_revision") or "") >= corte):
            propuestas.append((doc.id, d))
    propuestas.sort(key=lambda x: x[1].get("fecha_deteccion", ""), reverse=True)
    lineas.append(f"## Cambios de temario propuestos o aplicados solos (últimos 14 días): {len(propuestas)}\n")
    if not propuestas:
        lineas.append("_Ninguno._\n")
    for pid, d in propuestas:
        etiqueta = "APLICADO SOLO" if d.get("estado") == "aprobado" else "PENDIENTE"
        aviso = " · ⚠️ REVISAR CON CUIDADO" if d.get("requiere_revision") else ""
        lineas += [
            f"### [{etiqueta}{aviso}] {d.get('ley_nombre', '')} — {d.get('articulo') or ''}",
            f"- id: `{pid}` · {d.get('oposicion')}/{d.get('bloque_id')}/{d.get('tema_id')} · ficha `{d.get('subbloque_id')}` "
            f"({d.get('subbloque_titulo') or 'sin título'}) · detectado {d.get('fecha_deteccion', '')[:16]}",
            f"- Resumen de la IA: {d.get('resumen', '')}",
        ]
        if d.get("motivo_revision"):
            lineas.append(f"- Motivo de la alerta: {d['motivo_revision']}")
        lineas += [
            "", "**Texto actual del temario (se elimina):**", "", "```", _limpio(d.get("texto_eliminar"), _MAX_TEXTO_PENDIENTE), "```",
            "", "**Texto nuevo (se añade):**", "", "```", _limpio(d.get("texto_anadir"), _MAX_TEXTO_PENDIENTE), "```",
        ]
        if d.get("texto_vigente_boe"):
            lineas += ["", "**Texto vigente oficial del artículo (BOE):**", "", "```", _limpio(d["texto_vigente_boe"], _MAX_TEXTO_PENDIENTE), "```"]
        lineas.append("")

    try:
        from banco_preguntas_ia import preguntas_a_revisar

        marcadas = preguntas_a_revisar(db, limite=0)
    except Exception:
        marcadas = []
    lineas.append(f"## Preguntas de IA a revisar (su artículo cambió): {len(marcadas)}\n")
    if not marcadas:
        lineas.append("_Ninguna._\n")
    for p in marcadas[:40]:
        lineas.append(f"- [{p['oposicion']}] {_limpio(p.get('pregunta'), 200)} — {p.get('motivo', '')} (id `{p['id']}`, marcada {str(p.get('fecha', ''))[:10]})")
    if len(marcadas) > 40:
        lineas.append(f"- … y {len(marcadas) - 40} más")
    lineas.append("")

    avisos = [(doc.id, doc.to_dict() or {}) for doc in db.collection("avisos_oficiales").where("estado", "==", "pendiente").stream()]
    lineas.append(f"## Avisos oficiales pendientes de publicar: {len(avisos)}\n")
    if not avisos:
        lineas.append("_Ninguno._\n")
    for aid, d in avisos:
        lineas += [
            f"- **{d.get('titulo', '')}** ({', '.join(d.get('oposiciones') or [])} · {d.get('tipo', '')}) · detectado {d.get('fecha_deteccion', '')[:10]}",
            f"  - BOE: {d.get('url_boe') or '-'} · INAP: {d.get('url_inap') or '-'}",
        ]
        if d.get("motivo_ia"):
            lineas.append(f"  - Motivo (IA): {d['motivo_ia']}")
    return "\n".join(lineas).rstrip() + "\n", len(propuestas), len(avisos)


def generar_export(db):
    temas = _leer_temario(db)
    archivos = {f"{t['op']}/{t['bloque_id']}/{t['tema_id']}.md": _md_tema(t) for t in temas}
    archivos["INDICE.md"] = _md_indice(temas)
    informe, hallazgos = informe_coherencia(temas)
    archivos["INFORME.md"] = informe
    pendientes, n_propuestas, n_avisos = _md_pendientes(db)
    archivos["PENDIENTES.md"] = pendientes
    resumen = {
        "temas": len(temas), "fichas": sum(len(t["fichas"]) for t in temas),
        "hallazgos": hallazgos, "propuestas": n_propuestas, "avisos_pendientes": n_avisos,
    }
    logger.info("Exportación del temario: %s", resumen)
    return {"archivos": archivos, "resumen": resumen}
