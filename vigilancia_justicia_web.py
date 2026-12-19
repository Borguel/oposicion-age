"""Vigilancia de la web del Ministerio de Justicia (procesos selectivos de los cuerpos generales).

El BOE no publica lo que más buscan los opositores: notas de los ejercicios, plantillas de respuestas, listas de aptos, fechas de
examen... Todo eso sale SOLO en la página de cada proceso del Ministerio. Este módulo lee esas páginas (HTML fijo, sin IA ni
coste), detecta las publicaciones nuevas y deja un aviso «pendiente» en `avisos_oficiales` para que se revise desde /admin
(como ya hacen detectar_avisos_oficiales y detectar_avisos_inap). NUNCA publica nada por sí solo.

También vigila los dos índices de procesos (acceso libre y promoción interna) para enterarse el mismo día de que aparece la página
de un proceso nuevo (p. ej. la convocatoria de 2026).

Estado en config/vigilancia_boe: `justicia_web_entradas_vistas` (claves fecha|título de cada publicación ya vista) y
`justicia_web_paginas_vistas` (enlaces de los índices). La primera ejecución solo avisa de lo publicado en los últimos
VENTANA_PRIMERA_VEZ_DIAS días y marca el resto como visto.
"""
import hashlib
import html
import logging
import re
from datetime import datetime, timedelta
from urllib.parse import unquote

import requests

import vigilancia_boe

logger = logging.getLogger(__name__)

BASE = "https://www.mjusticia.gob.es/ciudadania/empleo-publico"
TIMEOUT_SEGUNDOS = 25
VENTANA_PRIMERA_VEZ_DIAS = 21
USER_AGENT = "DominaTuOpo-vigilancia/1.0 (seguimiento de procesos selectivos publicos)"

# clave de estado -> (URL del proceso, oposiciones afectadas, nombre legible)
PROCESOS = {
    "auxilio_libre_1549": (f"{BASE}/acceso-libre/auxilio-judicial-pjc15492025", ["AUXILIO_JUDICIAL"], "Auxilio Judicial (acceso libre, Orden PJC/1549/2025)"),
    "tramitacion_libre_1549": (f"{BASE}/acceso-libre/tramitaci%C3%B3n-pa-pjc15492025", ["TRAMITACION_PROCESAL"], "Tramitación Procesal (acceso libre, Orden PJC/1549/2025)"),
    "gestion_libre_1549": (f"{BASE}/acceso-libre/gesti%C3%B3n-pa-pjc15492025", ["GESTION_PROCESAL"], "Gestión Procesal (acceso libre, Orden PJC/1549/2025)"),
    "tramitacion_pi_1550": (f"{BASE}/promocion-interna/tramitaci%C3%B3n-pi-pjc15502025", ["TRAMITACION_PROCESAL"], "Tramitación Procesal (promoción interna, Orden PJC/1550/2025)"),
    "gestion_pi_1572": (f"{BASE}/promocion-interna/gestion-pi-pjc15722025", ["GESTION_PROCESAL"], "Gestión Procesal (promoción interna, Orden PJC/1572/2025)"),
}

# Índices con la lista de todos los procesos: un enlace nuevo = proceso nuevo.
INDICES = {
    "acceso-libre": f"{BASE}/acceso-libre",
    "promocion-interna": f"{BASE}/promocion-interna",
}

# (palabras en la URL de un proceso nuevo) -> oposición. Solo los tres cuerpos generales: el resto (forenses, laboratorio...) se ignora.
_CUERPOS_EN_URL = (
    ("auxilio", "AUXILIO_JUDICIAL"), ("tramitaci", "TRAMITACION_PROCESAL"), ("gesti", "GESTION_PROCESAL"),
)

_MESES = {"enero": 1, "febrero": 2, "marzo": 3, "abril": 4, "mayo": 5, "junio": 6, "julio": 7, "agosto": 8,
          "septiembre": 9, "setiembre": 9, "octubre": 10, "noviembre": 11, "diciembre": 12}
_FECHA = re.compile(r"(\d{1,2})\s+de\s+([a-záéíóú]+)\s+de\s+(\d{4})", re.IGNORECASE)
_TARJETA = re.compile(r'(?s)<div class="empleo empleo__card">(.*?)(?=<div class="empleo empleo__card">|\Z)')
_ENLACE = re.compile(r'(?s)<a\s[^>]*href="([^"]+)"[^>]*>(.*?)</a>')


def _texto(fragmento):
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", fragmento))).strip()


def fecha_aaaammdd(texto):
    """«18 de diciembre de 2026» -> «20261218»; None si no se entiende."""
    m = _FECHA.search(texto or "")
    if not m or m.group(2).lower() not in _MESES:
        return None
    try:
        return datetime(int(m.group(3)), _MESES[m.group(2).lower()], int(m.group(1))).strftime("%Y%m%d")
    except ValueError:
        return None


def extraer_entradas(contenido_html):
    """Publicaciones de la página de un proceso: [{fecha, titulo, documentos:[(texto, url)]}] (la más reciente, primero)."""
    entradas = []
    for bloque in _TARJETA.findall(contenido_html or ""):
        m_fecha = re.search(r'(?s)class="empleo__date"[^>]*>(.*?)</p>', bloque)
        m_titulo = re.search(r'(?s)class="empleo__title"[^>]*>(.*?)</p>', bloque)
        titulo = _texto(m_titulo.group(1)) if m_titulo else ""
        if not titulo:
            continue
        if titulo.isupper():  # el Ministerio rotula algunos acuerdos en mayúsculas
            titulo = titulo[:1] + titulo[1:].lower()
        documentos = []
        for href, cuerpo in _ENLACE.findall(bloque):
            if "/documents/" in href:
                documentos.append((_texto(cuerpo), html.unescape(href).split("?")[0]))
        entradas.append({"fecha": fecha_aaaammdd(_texto(m_fecha.group(1))) if m_fecha else None, "titulo": titulo, "documentos": documentos})
    return entradas


def clave_entrada(proceso, entrada):
    base = f"{proceso}|{entrada['fecha'] or ''}|{re.sub(r'[^a-z0-9]+', ' ', entrada['titulo'].lower()).strip()}"
    return hashlib.sha1(base.encode("utf-8"), usedforsecurity=False).hexdigest()[:16]


def tipo_de_aviso(titulo):
    t = (titulo or "").lower()
    if any(p in t for p in ("aptos", "aprobad", "calificaciones", "notas")):
        return "aprobados"
    if any(p in t for p in ("admitidos", "excluidos")):
        return "lista_admitidos"
    if any(p in t for p in ("fecha", "celebración", "celebracion", "convoca a los", "sedes")):
        return "fecha_examen"
    if "convocatoria" in t or "convoca" in t:
        return "convocatoria"
    return "otro"


def _descargar(url, get):
    resp = get(url, headers={"User-Agent": USER_AGENT, "Accept": "text/html"}, timeout=TIMEOUT_SEGUNDOS)
    resp.raise_for_status()
    return resp.text


def _ids_nuevos_de_indice(contenido_html, indice):
    """Enlaces a páginas de proceso del índice (ruta relativa tras /<indice>/)."""
    patron = re.compile(rf'href="(?:https://www\.mjusticia\.gob\.es)?(/ciudadania/empleo-publico/{re.escape(indice)}/[^"?#]+)')
    return sorted({m.group(1) for m in patron.finditer(contenido_html or "")})


def _oposiciones_de_url(ruta):
    ruta_baja = unquote(ruta).lower().rsplit("/", 1)[-1]
    ops = [op for palabra, op in _CUERPOS_EN_URL if palabra in ruta_baja]
    return ops[:1]  # un proceso de un solo cuerpo: la primera coincidencia


def detectar_avisos_justicia_web(db, get=requests.get, ahora=None):
    """Crea avisos «pendiente» por cada publicación nueva en las páginas de los procesos de Justicia y por cada página de
    proceso nueva en los índices. Devuelve cuántos avisos ha creado. Un fallo de red en una página no corta las demás."""
    ahora = ahora or datetime.utcnow()
    hoy = ahora.strftime("%Y%m%d")
    limite_primera_vez = (ahora - timedelta(days=VENTANA_PRIMERA_VEZ_DIAS)).strftime("%Y%m%d")
    ref = vigilancia_boe._doc_estado(db)
    estado = ref.get().to_dict() or {}
    primera_vez = "justicia_web_entradas_vistas" not in estado
    vistas = set(estado.get("justicia_web_entradas_vistas") or [])
    paginas_vistas = set(estado.get("justicia_web_paginas_vistas") or [])
    creados, paginas_leidas = 0, 0

    for proceso, (url, oposiciones, nombre) in PROCESOS.items():
        try:
            entradas = extraer_entradas(_descargar(url, get))
        except Exception as exc:  # red, 404, HTML cambiado...: se registra y se sigue con el resto
            logger.warning("Vigilancia web de Justicia: no se pudo leer %s (%s)", proceso, exc)
            vigilancia_boe._registrar_problema(f"web del Ministerio de Justicia ({proceso}): {exc}")
            continue
        paginas_leidas += 1
        if not entradas:
            vigilancia_boe._registrar_problema(f"web del Ministerio de Justicia ({proceso}): la página no tiene publicaciones reconocibles (¿cambió el formato?)")
        for entrada in reversed(entradas):  # de la más antigua a la más reciente
            clave = clave_entrada(proceso, entrada)
            if clave in vistas:
                continue
            vistas.add(clave)
            if primera_vez and (entrada["fecha"] or hoy) < limite_primera_vez:
                continue  # histórico: se marca como visto sin avisar
            docs = entrada["documentos"]
            resumen = f"{len(docs)} documento{'s' if len(docs) != 1 else ''} en la web del Ministerio" if docs else ""
            vigilancia_boe._guardar_aviso_oficial(
                db, f"{nombre}: {entrada['titulo']}", oposiciones, tipo_de_aviso(entrada["titulo"]), entrada["fecha"] or hoy,
                url=url, campo_url="url_inap", motivo_ia=resumen or None, fecha_confirmada=bool(entrada["fecha"]))
            creados += 1

    for indice, url in INDICES.items():
        try:
            rutas = _ids_nuevos_de_indice(_descargar(url, get), indice)
        except Exception as exc:
            logger.warning("Vigilancia web de Justicia: no se pudo leer el índice %s (%s)", indice, exc)
            vigilancia_boe._registrar_problema(f"índice de procesos del Ministerio de Justicia ({indice}): {exc}")
            continue
        paginas_leidas += 1
        clave_estado = [f"{indice}:{r}" for r in rutas]
        if "justicia_web_paginas_vistas" in estado:
            for ruta, clave in zip(rutas, clave_estado):
                oposiciones = _oposiciones_de_url(ruta)
                if clave not in paginas_vistas and oposiciones:
                    titulo = f"Nueva página de proceso selectivo en la web del Ministerio de Justicia: {unquote(ruta.rsplit('/', 1)[-1]).replace('-', ' ')}"
                    vigilancia_boe._guardar_aviso_oficial(
                        db, titulo, oposiciones, "convocatoria", hoy, url=f"https://www.mjusticia.gob.es{ruta}",
                        campo_url="url_inap", fecha_confirmada=False)
                    creados += 1
        paginas_vistas |= set(clave_estado)

    if paginas_leidas:  # si todo falló (p. ej. sin red) no se toca el estado
        ref.set({"justicia_web_entradas_vistas": sorted(vistas)[-1500:], "justicia_web_paginas_vistas": sorted(paginas_vistas)[-3000:]}, merge=True)
    logger.info("Vigilancia web de Justicia: %s páginas leídas, %s avisos nuevos (primera vez: %s)", paginas_leidas, creados, primera_vez)
    return creados
