"""Valida lo que manda el navegador antes de guardarlo en Firestore.

El contenido de un test, el nombre de un archivo o el id de un documento los
envía el cliente, así que no se puede dar por hecho que tengan la forma que
genera nuestra propia web. Aquí se deja pasar solo la forma esperada. El texto
de las preguntas NO se altera (se compara literalmente con el banco oficial al
corregir): de mostrarlo sin riesgo se encarga frontend/assets/escapar.js."""
import re

MAX_PREGUNTAS = 500
MAX_TEXTO = 20_000
MAX_NOMBRE_ARCHIVO = 200

_ID = re.compile(r"[A-Za-z0-9_-]{1,80}")
_LETRA = re.compile(r"[A-Ha-h]")
_IMAGEN = re.compile(r"/assets/[A-Za-z0-9_./-]{1,200}")
_PAGINA = re.compile(r"/[A-Za-z0-9_/-]{0,120}")
_PROHIBIDOS_ETIQUETA = re.compile(r"[<>\"`\x00-\x1f\x7f]")


def id_seguro(valor):
    """El id si tiene forma de id de documento; None en cualquier otro caso."""
    return valor if isinstance(valor, str) and _ID.fullmatch(valor) else None


def etiqueta_segura(valor, maximo=120):
    """Texto corto (id de tema, tipo de test...) sin caracteres de marcado."""
    if valor is None:
        return None
    return _PROHIBIDOS_ETIQUETA.sub("", str(valor))[:maximo]


def nombre_archivo_seguro(valor):
    return (etiqueta_segura(valor, MAX_NOMBRE_ARCHIVO) or "").strip() or "documento.pdf"


def pagina_segura(valor):
    """Ruta interna de la web ("/test-oficial/"); "" si no lo es."""
    if isinstance(valor, str) and _PAGINA.fullmatch(valor) and not valor.startswith("//"):
        return valor
    return ""


def imagen_segura(valor):
    """Ruta de una figura propia (/assets/...); "" si no lo es."""
    if isinstance(valor, str) and _IMAGEN.fullmatch(valor) and ".." not in valor:
        return valor
    return ""


def _texto(valor):
    return valor if valor is None else str(valor)[:MAX_TEXTO]


def _opciones(valor):
    if isinstance(valor, list):
        valor = dict(zip("ABCDEFGH", valor))
    if not isinstance(valor, dict):
        return {}
    return {k: _texto(v) for k, v in valor.items() if isinstance(k, str) and _LETRA.fullmatch(k)}


def preguntas_seguras(contenido):
    """Lista de preguntas con la forma esperada. Lo que no es una pregunta se
    sustituye por una vacía (no se quita: las respuestas van por posición)."""
    if not isinstance(contenido, list):
        return []
    salida = []
    for original in contenido[:MAX_PREGUNTAS]:
        p = dict(original) if isinstance(original, dict) else {}
        for campo in ("pregunta", "explicacion"):
            if campo in p:
                p[campo] = _texto(p[campo])
        for campo in ("respuesta_correcta", "respuesta_usuario", "tema_id"):
            if campo in p:
                p[campo] = etiqueta_segura(p[campo])
        if "opciones" in p:
            p["opciones"] = _opciones(p["opciones"])
        if "imagen" in p:
            p["imagen"] = imagen_segura(p["imagen"])
        salida.append(p)
    return salida


def respuestas_seguras(respuestas):
    """Respuestas por posición (lista, o diccionario índice -> letra): una
    letra o None (en blanco)."""
    if isinstance(respuestas, dict):
        indices = [k for k in respuestas if str(k).isdigit()][:MAX_PREGUNTAS]
        return dict(zip(indices, respuestas_seguras([respuestas[k] for k in indices])))
    if not isinstance(respuestas, list):
        return []
    return [r if isinstance(r, str) and _LETRA.fullmatch(r) else None for r in respuestas[:MAX_PREGUNTAS]]


def temas_seguros(temas):
    if not isinstance(temas, list):
        return []
    return [etiqueta_segura(t) for t in temas[:MAX_PREGUNTAS] if isinstance(t, str) and t]


def numero_seguro(valor, por_defecto=0):
    """El número tal cual; por_defecto si no lo es."""
    es_numero = isinstance(valor, (int, float)) and not isinstance(valor, bool)
    return valor if es_numero and abs(valor) < 10**9 else por_defecto


def url_http_segura(valor):
    """La dirección si es http(s) y no lleva espacios; "" si no."""
    texto = str(valor or "").strip()
    return texto if re.fullmatch(r"https?://[^\s<>\"'`]+", texto, re.IGNORECASE) else ""
