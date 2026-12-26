"""GET /widget-stats: estado del panda y recuentos públicos y anónimos (ver widget_stats.py), con caché de cinco minutos."""
import logging

from flask import Blueprint, jsonify

from firebase_setup import db
from rate_limiter import limiter
import utils
import widget_stats

bp = Blueprint("widget_stats", __name__)
logger = logging.getLogger(__name__)

_TTL_SEGUNDOS = 300
_CLAVE_CACHE = ("widget_stats",)
_CIFRAS = ("registrados", "activos_7d", "de_pago", "nuevos_7d", "nuevos_7d_antes", "tests_7d", "sin_test", "pruebas_acaban")
_PENDIENTES = ("avisos", "soporte", "reportes")
_ultimo_bueno = None  # último resultado correcto, por si Firestore falla justo al renovar la caché


@bp.route("/widget-stats", methods=["GET"])
@limiter.limit("30 per minute")
def widget_stats_ruta():
    """Sin autenticación a propósito (la consulta el widget). Devuelve SOLO
    "estado" (reposo|visita|registro|suscripcion|alerta|dormido) y los recuentos de _CIFRAS, "altas_14d" (14 enteros) y
    "pendientes" ({"avisos", "soporte", "reportes"}): sin uid, correo, importes ni ningún dato personal."""
    global _ultimo_bueno
    try:
        cifras = utils._desde_cache_o_calcular(_CLAVE_CACHE, lambda: widget_stats.calcular(db), ttl_segundos=_TTL_SEGUNDOS)
        _ultimo_bueno = cifras
    except Exception:
        logger.exception("widget-stats: no se pudo calcular")
        if _ultimo_bueno is None:
            return jsonify({"error": "no disponible"}), 503
        cifras = _ultimo_bueno
    estado = cifras["estado"] if cifras.get("estado") in widget_stats.ESTADOS else "reposo"
    # lista cerrada de claves: aunque calcular() devolviera algo más, no saldría de aquí
    respuesta = jsonify({
        "estado": estado,
        **{clave: int(cifras[clave]) for clave in _CIFRAS},
        "altas_14d": [int(n) for n in cifras["altas_14d"]],
        "pendientes": {clave: int(cifras["pendientes"][clave]) for clave in _PENDIENTES},
    })
    respuesta.headers["Cache-Control"] = f"public, max-age={_TTL_SEGUNDOS}"
    return respuesta
