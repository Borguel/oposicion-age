"""Rutas públicas de «Avísame de la convocatoria» (visitantes sin cuenta).
Lógica y garantías legales en suscriptores_avisos.py.

Las páginas del frontend (/avisos-convocatoria/confirmar/ y /baja/) muestran
un botón que hace el POST: abrir el enlace del correo NO confirma ni da de
baja por sí solo (los escáneres de seguridad del correo abren los enlaces)."""
import logging

from flask import Blueprint, jsonify, request

from email_utils import enviar_email_confirmar_avisos
from firebase_setup import db
from marketing_utils import anadir_a_listas_avisos, quitar_de_listas_avisos
from rate_limiter import limiter
import suscriptores_avisos as sa

logger = logging.getLogger(__name__)

bp = Blueprint("avisos_suscripcion", __name__)

_MENSAJE_GENERICO = "Si el correo es válido, te hemos enviado un mensaje para que confirmes. Revisa también la carpeta de spam."


def _sin_secreto():
    logger.error("AVISOS_HMAC_SECRET no configurada: las suscripciones de avisos están desactivadas")
    return jsonify({"error": "Servicio no disponible temporalmente."}), 503


@bp.route("/avisos-convocatoria/suscribir", methods=["POST"])
@limiter.limit("5 per hour")
def suscribir():
    data = request.get_json(silent=True) or {}
    # Campo trampa: un humano no lo ve ni lo rellena. Se responde igual que
    # a una solicitud normal para no darle pistas al bot.
    if data.get("web"):
        return jsonify({"mensaje": _MENSAJE_GENERICO})
    if data.get("consentimiento") is not True:
        return jsonify({"error": "Para recibir los avisos tienes que aceptar el tratamiento de tu correo."}), 400
    email = sa.normalizar_email(data.get("email"))
    if not sa.email_valido(email):
        return jsonify({"error": "Escribe un correo válido."}), 400
    if not sa._oposiciones_validas(data.get("oposiciones")):
        return jsonify({"error": "Elige al menos una oposición."}), 400
    try:
        sa.solicitar_suscripcion(
            db, email, data.get("oposiciones"), data.get("origen"), request.remote_addr,
            enviar_confirmacion=enviar_email_confirmar_avisos,
        )
    except sa.SecretoNoConfigurado:
        return _sin_secreto()
    return jsonify({"mensaje": _MENSAJE_GENERICO})


@bp.route("/avisos-convocatoria/confirmar", methods=["POST"])
@limiter.limit("30 per hour")
def confirmar():
    data = request.get_json(silent=True) or {}
    try:
        resultado = sa.confirmar(db, str(data.get("e") or ""), data.get("t"), sincronizar=anadir_a_listas_avisos)
    except sa.SecretoNoConfigurado:
        return _sin_secreto()
    if resultado == "invalido":
        return jsonify({"error": "Este enlace no es válido o ha caducado. Vuelve a pedir los avisos desde la web."}), 400
    return jsonify({"mensaje": "¡Listo! Te avisaremos por correo cuando salgan novedades.", "estado": resultado})


def _baja(sid, token):
    try:
        return sa.dar_de_baja(db, str(sid or ""), token, quitar_de_listas=quitar_de_listas_avisos)
    except sa.SecretoNoConfigurado:
        return None


@bp.route("/avisos-convocatoria/baja", methods=["POST"])
@limiter.limit("30 per hour")
def baja():
    data = request.get_json(silent=True) or {}
    resultado = _baja(data.get("e"), data.get("t"))
    if resultado is None:
        return _sin_secreto()
    if resultado == "invalido":
        return jsonify({"error": "Este enlace no es válido."}), 400
    return jsonify({"mensaje": "Te hemos dado de baja. No recibirás más avisos."})


@bp.route("/avisos-convocatoria/baja-un-clic", methods=["POST"])
@limiter.limit("60 per hour")
def baja_un_clic():
    """Destino de la cabecera List-Unsubscribe (RFC 8058): el cliente de
    correo hace POST a la URL con e y t en la query."""
    resultado = _baja(request.args.get("e"), request.args.get("t"))
    if resultado is None:
        return _sin_secreto()
    if resultado == "invalido":
        return jsonify({"error": "Este enlace no es válido."}), 400
    return jsonify({"mensaje": "Baja realizada."})
