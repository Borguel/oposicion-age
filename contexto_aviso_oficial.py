"""Información extra de un aviso oficial de Vigilancia BOE para el botón
«Preguntar a Claude» del panel de administración: el texto oficial de la
resolución, qué ocurriría al publicarla (a cuántas personas llegaría el
correo) y los avisos ya publicados de las mismas oposiciones, para decidir
si publicar o descartar. Solo lectura; cada pieza falla en silencio (nunca
rompe el panel) y NUNCA devuelve correos, solo recuentos."""
import logging
import re
from urllib.parse import urlparse

import requests
from defusedxml import ElementTree as ET

logger = logging.getLogger(__name__)

_PATRON_ID_BOE = re.compile(r"BOE-[A-Z]-\d{4}-\d+")
_MAX_CHARS_TEXTO = 80000
_URL_XML_BOE = "https://www.boe.es/diario_boe/xml.php?id={}"


def id_boe_de_url(url):
    """Id de la disposición (BOE-A-AAAA-NNNN) si la URL es de boe.es; si no,
    None (nunca se descarga una URL arbitraria: evita SSRF)."""
    try:
        anfitrion = (urlparse(url or "").hostname or "").lower()
    except ValueError:
        return None
    if anfitrion != "boe.es" and not anfitrion.endswith(".boe.es"):
        return None
    m = _PATRON_ID_BOE.search(url)
    return m.group(0) if m else None


def documento_boe(boe_id):
    """Documento oficial del BOE: {"texto", "recortado", "referencias"}.
    `referencias` son las normas que esta disposición modifica, añade o
    deroga según el propio BOE (<analisis><referencias><anteriores>):
    [{"boe_id", "relacion", "detalle"}]. Todo vacío si no se pudo obtener."""
    vacio = {"texto": "", "recortado": False, "referencias": []}
    try:
        resp = requests.get(_URL_XML_BOE.format(boe_id), headers={"Accept": "application/xml"}, timeout=10)
        resp.raise_for_status()
        raiz = ET.fromstring(resp.content)
    except Exception:
        logger.info("No se pudo obtener el documento oficial %s", boe_id, exc_info=True)
        return vacio
    try:
        # El <texto> principal cuelga de la raíz; dentro de <analisis> también
        # hay <texto> (detalle de cada referencia) que NO es el documento.
        nodo = raiz.find("texto")
        if nodo is None:
            candidatos = list(raiz.iter("texto"))
            nodo = max(candidatos, key=lambda n: len("".join(n.itertext()))) if candidatos else None
        partes = nodo.itertext() if nodo is not None else raiz.itertext()
        texto = re.sub(r"[ \t]+", " ", re.sub(r"\s*\n\s*", "\n", "\n".join(p.strip() for p in partes if p.strip())))
        referencias = []
        for ant in raiz.iter("anterior"):
            ref = (ant.get("referencia") or "").strip()
            if not _PATRON_ID_BOE.fullmatch(ref):
                continue
            palabra = ant.find("palabra")
            detalle = ant.find("texto")
            referencias.append({
                "boe_id": ref,
                "relacion": ("".join(palabra.itertext()).strip() if palabra is not None else "").upper(),
                "detalle": " ".join("".join(detalle.itertext()).split())[:200] if detalle is not None else "",
            })
        return {"texto": texto[:_MAX_CHARS_TEXTO], "recortado": len(texto) > _MAX_CHARS_TEXTO, "referencias": referencias}
    except Exception:
        logger.info("No se pudo interpretar el documento oficial %s", boe_id, exc_info=True)
        return vacio


def texto_resolucion_boe(boe_id):
    """Texto de la resolución según el BOE (recortado), o "" si no se pudo."""
    return documento_boe(boe_id)["texto"]


def _numeros_de_norma(texto):
    return set(re.findall(r"\d{1,4}/\d{4}", texto or ""))


def normas_afectadas(db, aviso, referencias):
    """Normas que el aviso modifica y están en LEYES_VIGILADAS (o no), con su
    estado de vigilancia: temas del temario donde están, fecha del texto
    consolidado en el BOE, qué vio ya la vigilancia y qué propuestas de
    cambio existen. Responde «¿ya hemos hecho algo?». Best-effort."""
    from vigilancia_boe import LEYES_VIGILADAS, _doc_estado, _fecha_aaaammdd, obtener_metadatos_ley

    por_id = {}
    for ref in referencias:
        por_id.setdefault(ref["boe_id"], ref)
    detectadas_por = "referencias del BOE" if por_id else "ninguna (el BOE no trae referencias)"
    if not any(i in LEYES_VIGILADAS for i in por_id):
        # Respaldo: sin <analisis> utilizable, se casa por número de norma
        # ("2/2015") en el título/resumen del aviso.
        numeros = _numeros_de_norma(f"{aviso.get('titulo', '')} {aviso.get('resumen', '')}")
        for boe_id, cfg in LEYES_VIGILADAS.items():
            if numeros & _numeros_de_norma(cfg["nombre"]):
                por_id.setdefault(boe_id, {"boe_id": boe_id, "relacion": "MENCIONADA", "detalle": ""})
                detectadas_por = "número de norma en el título" if not referencias else "referencias del BOE y número de norma en el título"

    try:
        vistas = (_doc_estado(db).get().to_dict() or {}).get("leyes_fecha_vista") or {}
    except Exception:
        vistas = {}
    fecha_aviso = _fecha_aaaammdd(aviso.get("fecha_boe", ""))
    resultado = []
    consultas_boe = 0
    for boe_id, ref in por_id.items():
        cfg = LEYES_VIGILADAS.get(boe_id)
        if not cfg:
            continue
        propuestas = {}
        ultimas = []
        try:
            for doc in db.collection("cambios_temario_propuestos").where("boe_id", "==", boe_id).stream():
                d = doc.to_dict() or {}
                propuestas[d.get("estado", "pendiente")] = propuestas.get(d.get("estado", "pendiente"), 0) + 1
                ultimas.append({"articulo": d.get("articulo", ""), "estado": d.get("estado", ""), "fecha": (d.get("fecha_deteccion") or "")[:10],
                                "tema": f"{d.get('oposicion', '')}/{d.get('bloque_id', '')}/{d.get('tema_id', '')}"})
            ultimas.sort(key=lambda x: x["fecha"], reverse=True)
        except Exception:
            logger.warning("No se pudieron leer las propuestas de %s", boe_id, exc_info=True)
        consolidada = ""
        if consultas_boe < 8:
            consultas_boe += 1
            meta = obtener_metadatos_ley(boe_id) or {}
            consolidada = meta.get("fecha_actualizacion") or ""
        if not consolidada:
            diagnostico = "No se pudo consultar la fecha del texto consolidado en el BOE."
        elif fecha_aviso and _fecha_aaaammdd(consolidada) < fecha_aviso:
            diagnostico = (f"El texto consolidado de esta ley se actualizó el {consolidada}, ANTES de la publicación de este aviso ({aviso.get('fecha_boe', '')}): "
                           "el BOE todavía no ha incorporado la reforma y la vigilancia automática aún NO puede verla. Hay que analizar el texto de la reforma directamente.")
        else:
            diagnostico = (f"El texto consolidado ya se actualizó ({consolidada}), después de la publicación del aviso: la vigilancia automática debería haber creado "
                           "propuestas en «Cambios de temario» (mira las propuestas de abajo).")
        resultado.append({
            "boe_id": boe_id, "nombre": cfg["nombre"], "relacion": ref.get("relacion", ""), "detalle": ref.get("detalle", ""),
            "auto_aplicar": bool(cfg.get("auto_aplicar")),
            "temas": [{"oposicion": o, "bloque": b, "tema": t, "fichero": f"{o}/{b}/{t}.md"} for o, b, t in cfg["bloque_tema"]],
            "fecha_consolidada_boe": consolidada, "fecha_vista_por_la_vigilancia": vistas.get(boe_id, ""),
            "propuestas_por_estado": propuestas, "ultimas_propuestas": ultimas[:5], "diagnostico": diagnostico,
        })
    no_vigiladas = [r for r in por_id.values() if r["boe_id"] not in LEYES_VIGILADAS][:15]
    return {"detectadas_por": detectadas_por, "vigiladas": resultado, "no_vigiladas": no_vigiladas}


def _origen(aviso):
    if aviso.get("url_boe"):
        return "sumario del BOE"
    if aviso.get("url_inap"):
        return "búsqueda web en INAP y otras páginas oficiales (detectado por IA)"
    return "alta manual"


def construir_contexto(db, aviso_id):
    """Devuelve el dict de contexto o None si el aviso no existe."""
    from publicacion_estatica_boe import _consultar_avisos_publicados_todos, _oposiciones_de

    doc = db.collection("avisos_oficiales").document(aviso_id).get()
    if not doc.exists:
        return None
    aviso = doc.to_dict() or {}
    oposiciones = _oposiciones_de(aviso)

    boe_id = id_boe_de_url(aviso.get("url_boe", ""))
    documento = documento_boe(boe_id) if boe_id else {"texto": "", "recortado": False, "referencias": []}
    texto = documento["texto"]
    try:
        normas = normas_afectadas(db, aviso, documento["referencias"])
    except Exception:
        logger.warning("No se pudieron calcular las normas afectadas por el aviso", exc_info=True)
        normas = {"detectadas_por": "", "vigiladas": [], "no_vigiladas": []}

    usuarios = suscriptores = 0
    try:
        for u in db.collection("usuarios").stream():
            d = u.to_dict() or {}
            if d.get("email") and any(op in (d.get("suscripciones") or {}) or op in (d.get("estadisticas") or {}) for op in oposiciones):
                usuarios += 1
    except Exception:
        logger.warning("No se pudieron contar los usuarios afectados por el aviso", exc_info=True)
    try:
        from suscriptores_avisos import suscriptores_confirmados

        suscriptores = len(suscriptores_confirmados(db, oposiciones))
    except Exception:
        logger.warning("No se pudieron contar los suscriptores afectados por el aviso", exc_info=True)

    parecidos = []
    try:
        for a in _consultar_avisos_publicados_todos(db, tope=100):
            if set(_oposiciones_de(a)) & set(oposiciones):
                parecidos.append({"titulo": a.get("titulo", ""), "tipo": a.get("tipo_personalizado") or a.get("tipo", ""), "fecha_boe": a.get("fecha_boe", "")})
            if len(parecidos) >= 5:
                break
    except Exception:
        logger.warning("No se pudieron leer los avisos publicados recientes", exc_info=True)

    return {
        "origen": _origen(aviso),
        "boe_id": boe_id or "",
        "texto_oficial": texto,
        "texto_recortado": documento["recortado"],
        "normas_afectadas": normas,
        "usuarios_que_recibirian_correo": usuarios,
        "suscriptores_que_recibirian_correo": suscriptores,
        "publicados_recientes": parecidos,
    }
