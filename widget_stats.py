"""Cifras públicas y anónimas para el widget (GET /widget-stats): registrados, activos en 7 días y de pago.

Solo se devuelven tres enteros: ningún uid, correo ni dato personal sale de aquí. El cálculo recorre una vez la colección
`usuarios` (el endpoint lo cachea una hora, ver blueprints/widget_stats.py).

- registrados: documentos de `usuarios` (incluye cuentas de prueba y la del admin).
- activos_7d: registrados hace MÁS de un día cuya última entrada fue en los últimos 7 días. La última entrada es la mayor
  entre `ultima_visita` (se guarda desde registro_progreso_usuario.inicializar_estadisticas_usuario, como mucho cada hora)
  y `ultima_actividad` (tests/PDF; sirve mientras un usuario aún no ha vuelto a entrar tras estrenarse `ultima_visita`).
- de_pago: usuarios con al menos una suscripción de pago REAL y activa en Stripe (plan básico/premium,
  `stripe_subscription_id` y estado `active`), contados una sola vez aunque paguen varias oposiciones. No cuenta la prueba
  gratuita de la app (no pasa por Stripe), ni planes concedidos a mano desde el admin, ni las cuentas admin.
"""
import logging
from datetime import datetime, timedelta

from firebase_admin import auth as firebase_auth

logger = logging.getLogger(__name__)

PLANES_DE_PAGO = ("basico", "premium")


def _fecha(valor):
    if not valor:
        return None
    try:
        return datetime.fromisoformat(str(valor).replace("Z", "+00:00")).replace(tzinfo=None)
    except (ValueError, TypeError):
        return None


def _es_cuenta_admin(uid):
    try:
        return (firebase_auth.get_user(uid).custom_claims or {}).get("admin") is True
    except Exception:  # noqa: BLE001 -- si Firebase no responde, se cuenta como cuenta normal
        logger.warning("widget-stats: no se pudo comprobar si una cuenta es admin")
        return False


def _tiene_pago_real(datos):
    for sub in (datos.get("suscripciones") or {}).values():
        sub = sub or {}
        if (sub.get("plan") in PLANES_DE_PAGO and sub.get("stripe_subscription_id")
                and sub.get("subscription_status") == "active"):
            return True
    return False


def calcular(db, ahora=None):
    ahora = ahora or datetime.utcnow()
    limite_alta = ahora - timedelta(days=1)
    limite_visita = ahora - timedelta(days=7)
    registrados = activos = de_pago = 0
    for doc in db.collection("usuarios").stream():
        datos = doc.to_dict() or {}
        registrados += 1
        alta = _fecha(datos.get("fecha_creacion"))
        entradas = [f for f in (_fecha(datos.get("ultima_visita")), _fecha(datos.get("ultima_actividad"))) if f]
        if alta and alta < limite_alta and entradas and max(entradas) >= limite_visita:
            activos += 1
        if _tiene_pago_real(datos) and not _es_cuenta_admin(doc.id):
            de_pago += 1
    return {"registrados": registrados, "activos_7d": activos, "de_pago": de_pago}
