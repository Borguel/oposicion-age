"""Aplicar, descartar o revertir una propuesta de cambio de temario
(colección cambios_temario_propuestos, ver vigilancia_boe.py +
generador_diff_temario.py).

Lo comparten el panel de admin (PATCH /admin/api/cambios-temario/<id>,
blueprints/admin.py) y la propia vigilancia del BOE, que aplica sola las
propuestas de las leyes marcadas con "auto_aplicar" en LEYES_VIGILADAS --
en ambos casos con exactamente las mismas garantías: todo el ciclo
lectura-decide-escribe en una única transacción de Firestore, y el cambio
de texto solo se hace si el texto a sustituir sigue apareciendo literal en
el fragmento."""
import logging
from datetime import datetime

from oposiciones import coleccion_temario, oposicion_valida
from utils import ejecutar_en_transaccion

logger = logging.getLogger(__name__)


def revisar_propuesta(db, cid, estado, *, revisor_uid, revisor_email, automatico=False):
    """Pasa la propuesta `cid` a `estado` ("pendiente", "aprobado",
    "descartado" o "revertido").

    - "aprobado" sustituye texto_eliminar por texto_anadir en el fragmento
      (solo desde "pendiente").
    - "revertido" deshace una propuesta ya aprobada: sustituye
      texto_anadir por texto_eliminar (solo desde "aprobado").

    Devuelve {"ok": True, "resumen": ...} o {"error": ..., "status": ...}.
    Con automatico=True deja constancia de que lo aplicó la vigilancia, no
    una persona (campo `automatico`, que el panel enseña y que permite
    revertirlo con un clic)."""
    ref = db.collection("cambios_temario_propuestos").document(cid)

    # Releer el estado DENTRO de la transacción y exigir el estado de origen
    # correcto cierra la ventana en que dos admins aprobando la MISMA
    # propuesta casi a la vez (o un doble clic) aplicaban el cambio dos
    # veces, la segunda sobre un texto ya modificado (bug real, ronda de
    # auditoría #4).
    def _procesar(transaction):
        doc = ref.get(transaction=transaction)
        if not doc.exists:
            return {"error": "Propuesta no encontrada", "status": 404}
        d = doc.to_dict() or {}
        estado_origen = "aprobado" if estado == "revertido" else "pendiente"
        if d.get("estado") != estado_origen:
            if estado == "revertido":
                return {"error": "Solo se puede revertir un cambio que esté aprobado.", "status": 409}
            return {"error": "Esta propuesta ya ha sido revisada por otra petición.", "status": 409}

        if estado in ("aprobado", "revertido") and d.get("revisar_a_mano"):
            return {
                "error": "Esta entrada no lleva ningún cambio automático que aplicar (la IA no pudo prepararlo). "
                         "Revisa el artículo, edita la ficha en Temario si hace falta y pulsa «Ya lo he revisado».",
                "status": 409,
            }
        if estado in ("aprobado", "revertido"):
            if not oposicion_valida(d.get("oposicion")):
                return {"error": "Oposición no válida en la propuesta", "status": 400}
            chunk_ref = (
                db.collection(coleccion_temario(d["oposicion"])).document(d["bloque_id"])
                .collection("temas").document(d["tema_id"])
                .collection("subbloques").document(d["subbloque_id"])
            )
            chunk_doc = chunk_ref.get(transaction=transaction)
            if not chunk_doc.exists:
                return {"error": "El chunk de temario ya no existe", "status": 409}
            texto_actual = (chunk_doc.to_dict() or {}).get("texto", "")
            if estado == "aprobado":
                buscar, poner = d.get("texto_eliminar", ""), d.get("texto_anadir", "")
            else:
                buscar, poner = d.get("texto_anadir", ""), d.get("texto_eliminar", "")
            if not buscar or buscar not in texto_actual:
                # El chunk cambió desde que se detectó la propuesta (alguien
                # lo editó a mano, u otra propuesta ya se aplicó antes) --
                # aplicar a ciegas podría corromper el texto o no hacer
                # nada; mejor pedir revisión manual que arriesgarse.
                return {
                    "error": "El texto a sustituir ya no coincide con el chunk actual (puede haber cambiado "
                             "desde que se detectó). Revisa y edita el chunk manualmente desde Temario.",
                    "status": 409,
                }
            transaction.update(chunk_ref, {"texto": texto_actual.replace(buscar, poner, 1)})

        campos = {
            "estado": estado,
            "revisado_por": revisor_uid,
            "revisado_por_email": revisor_email,
            "fecha_revision": datetime.utcnow().isoformat(),
        }
        if automatico and estado == "aprobado":
            campos["automatico"] = True
        transaction.set(ref, campos, merge=True)
        return {"ok": True, "resumen": d.get("resumen", "")}

    resultado = ejecutar_en_transaccion(db, _procesar)
    if resultado.get("ok") and estado == "aprobado":
        _marcar_preguntas_de_la_ficha(db, cid)
    return resultado


def _marcar_preguntas_de_la_ficha(db, cid):
    """Tras aplicar un cambio de temario, deja "a revisar" las preguntas de
    IA ya generadas a partir de ese mismo artículo (best-effort)."""
    try:
        from banco_preguntas_ia import marcar_preguntas_a_revisar

        d = db.collection("cambios_temario_propuestos").document(cid).get().to_dict() or {}
        ficha = f"{d.get('bloque_id')}-{d.get('tema_id')}-{d.get('subbloque_id')}"
        motivo = f"Cambió {d.get('articulo') or 'un artículo'} de {d.get('ley_nombre') or 'la norma'}"
        marcar_preguntas_a_revisar(db, d.get("oposicion"), ficha, d.get("articulo"), motivo)
    except Exception:
        logger.warning("No se pudieron marcar las preguntas afectadas por la propuesta %s", cid, exc_info=True)
