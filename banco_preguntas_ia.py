"""Repositorio interno de preguntas de Test Personalizado ya generadas y
verificadas (ver generador_preguntas_verificado.py), guardado aparte por
oposición en Firestore.

De momento esto es solo almacenamiento: ninguna ruta pública lo lee
todavía. La idea es ir acumulando un banco de preguntas ya verificadas
mientras la web tiene pocos usuarios, para más adelante poder reutilizar
preguntas (ahorrando llamadas a DeepSeek) y buscar por tema en vez de
generar siempre desde cero.
"""
import logging
import re
from datetime import datetime

from oposiciones import OPOSICION_POR_DEFECTO, oposicion_valida

logger = logging.getLogger(__name__)


def coleccion_banco_preguntas(oposicion):
    if not oposicion_valida(oposicion):
        oposicion = OPOSICION_POR_DEFECTO
    return f"banco_preguntas_ia_{oposicion}"


def guardar_pregunta_generada(db, oposicion, pregunta):
    """Guarda una pregunta de Test Personalizado ya verificada en el banco
    de esa oposición. Nunca propaga un error hacia arriba: esto es
    almacenamiento auxiliar, no debe romper la generación del test del
    usuario si Firestore falla."""
    try:
        clave_normalizada = re.sub(r"\s+", " ", str(pregunta.get("pregunta", "")).strip().lower())
        fuentes = [f for f in (pregunta.get("fuentes") or []) if isinstance(f, dict)]
        db.collection(coleccion_banco_preguntas(oposicion)).document().set({
            "pregunta": pregunta.get("pregunta"),
            "opciones": pregunta.get("opciones"),
            "respuesta_correcta": pregunta.get("respuesta_correcta"),
            "explicacion": pregunta.get("explicacion"),
            "tema_id": pregunta.get("tema_id"),
            "tipo_pregunta": pregunta.get("tipo_pregunta"),
            "clave_normalizada": clave_normalizada,
            "fecha_generacion": datetime.utcnow().isoformat(),
            # Origen de la pregunta (norma, artículo y ficha del temario) y
            # lista plana de fichas para poder consultar "¿qué preguntas
            # salen de esta ficha?" cuando un artículo cambia.
            "fuentes": fuentes,
            "fichas_origen": sorted({f["ficha"] for f in fuentes if f.get("ficha")}),
        })
    except Exception:
        logger.exception("No se pudo guardar en el banco de preguntas (oposición %s)", oposicion)


_PATRON_NUM_ARTICULO = re.compile(r"art[ií]culo\s+(\d+(?:\s*(?:bis|ter|qu[aá]ter|quinquies))?)", re.IGNORECASE)


def _numero_articulo(texto):
    m = _PATRON_NUM_ARTICULO.search(texto or "")
    return re.sub(r"\s+", " ", m.group(1).lower()).strip() if m else None


def marcar_preguntas_a_revisar(db, oposicion, ficha, articulo, motivo):
    """Marca como "a revisar" las preguntas del banco generadas a partir de
    `ficha` (etiqueta "bloque-tema-subbloque") cuyo artículo coincide con el
    que acaba de cambiar (o que no tienen artículo identificado). NO las
    desactiva ni las borra: solo las deja señaladas para el informe semanal y
    para que se revisen con confirmación del dueño. Devuelve cuántas marcó;
    nunca propaga errores (se llama tras aplicar un cambio de temario)."""
    try:
        numero = _numero_articulo(articulo)
        marcadas = 0
        consulta = db.collection(coleccion_banco_preguntas(oposicion)).where("fichas_origen", "array_contains", ficha)
        for doc in consulta.stream():
            d = doc.to_dict() or {}
            if d.get("revision_pendiente"):
                continue
            afectada = False
            for f in d.get("fuentes") or []:
                if f.get("ficha") != ficha:
                    continue
                n_pregunta = _numero_articulo(f.get("articulo"))
                if numero is None or n_pregunta is None or n_pregunta == numero:
                    afectada = True
            if not afectada:
                continue
            doc.reference.update({
                "revision_pendiente": True,
                "motivo_revision": str(motivo)[:300],
                "fecha_marcada_revision": datetime.utcnow().isoformat(),
            })
            marcadas += 1
        return marcadas
    except Exception:
        logger.warning("No se pudieron marcar preguntas a revisar (ficha %s)", ficha, exc_info=True)
        return 0


def preguntas_a_revisar(db, limite=50):
    """Preguntas del banco marcadas "a revisar" en todas las oposiciones:
    lista de dicts con lo imprescindible para decidir (no el documento entero)."""
    from oposiciones import OPOSICIONES

    resultado = []
    for oposicion in OPOSICIONES:
        try:
            for doc in db.collection(coleccion_banco_preguntas(oposicion)).where("revision_pendiente", "==", True).stream():
                d = doc.to_dict() or {}
                resultado.append({
                    "id": doc.id, "oposicion": oposicion, "pregunta": d.get("pregunta"),
                    "tema_id": d.get("tema_id"), "motivo": d.get("motivo_revision", ""),
                    "fecha": d.get("fecha_marcada_revision", ""),
                })
        except Exception:
            logger.warning("No se pudo leer el banco de %s", oposicion, exc_info=True)
    resultado.sort(key=lambda r: r["fecha"], reverse=True)
    return resultado[:limite] if limite else resultado
