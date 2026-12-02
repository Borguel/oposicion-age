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
_MAX_CHARS_TEXTO = 6000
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


def texto_resolucion_boe(boe_id):
    """Texto de la resolución según el BOE (recortado), o "" si no se pudo."""
    try:
        resp = requests.get(_URL_XML_BOE.format(boe_id), headers={"Accept": "application/xml"}, timeout=10)
        resp.raise_for_status()
        raiz = ET.fromstring(resp.content)
        nodo = raiz.find(".//texto")
        partes = nodo.itertext() if nodo is not None else raiz.itertext()
        texto = re.sub(r"[ \t]+", " ", re.sub(r"\s*\n\s*", "\n", "\n".join(p.strip() for p in partes if p.strip())))
        return texto[:_MAX_CHARS_TEXTO]
    except Exception:
        logger.info("No se pudo obtener el texto oficial de %s", boe_id, exc_info=True)
        return ""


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
    texto = texto_resolucion_boe(boe_id) if boe_id else ""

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
        "usuarios_que_recibirian_correo": usuarios,
        "suscriptores_que_recibirian_correo": suscriptores,
        "publicados_recientes": parecidos,
    }
