"""Tope GLOBAL de gasto diario en IA (todos los usuarios juntos).

Hasta ahora solo había cupos POR USUARIO (limites_uso.py) y una alerta diaria
a las 23:30 (vigilar-gasto-ia) que avisaba pero no cortaba nada: un bug o un
abuso coordinado podía gastar durante 24 horas antes de que nadie se
enterase. Aquí se suma el coste estimado de CADA llamada de IA a un contador
diario global (config/coste_ia_global) y:

- al llegar al 80 % del tope diario, se avisa por email al dueño (una vez al día);
- al llegar al 100 %, las herramientas de IA dejan de aceptar usos nuevos
  (corte suave: mensaje claro y 429) hasta el día siguiente (UTC), y se avisa.

IA_TOPE_GASTO_DIARIO_EUR (por defecto 30 €/día, muy por encima del gasto
normal: ver el comentario de limites_uso.py) lo ajusta el dueño sin tocar
código; con 0 se desactiva. Todo es best-effort: un fallo aquí nunca debe
romper una petición de un usuario.
"""
import logging
import os
import time
from datetime import datetime, timedelta

from coste_ia import coste_estimado
from utils import ejecutar_en_transaccion

logger = logging.getLogger(__name__)

_DOC = ("config", "coste_ia_global")
_DIAS_HISTORICO = 35
_TTL_CACHE_S = 60
_cache = {"dia": None, "coste": 0.0, "ts": 0.0}

MENSAJE_TOPE = "El servicio de IA está muy solicitado en este momento. Inténtalo de nuevo en unas horas."


def tope_diario_eur():
    try:
        return float(os.getenv("IA_TOPE_GASTO_DIARIO_EUR", "30"))
    except (TypeError, ValueError):
        return 30.0


def _hoy():
    return datetime.utcnow().strftime("%Y-%m-%d")


def invalidar_cache():
    _cache.update({"dia": None, "coste": 0.0, "ts": 0.0})


def coste_global_hoy(db):
    """Coste estimado (€) de hoy sumando a todos los usuarios, cacheado unos
    segundos para no leer Firestore en cada petición."""
    dia = _hoy()
    ahora = time.monotonic()
    if _cache["dia"] == dia and ahora - _cache["ts"] < _TTL_CACHE_S:
        return _cache["coste"]
    datos = db.collection(_DOC[0]).document(_DOC[1]).get().to_dict() or {}
    coste = float(((datos.get("dias") or {}).get(dia) or {}).get("coste", 0) or 0)
    _cache.update({"dia": dia, "coste": coste, "ts": ahora})
    return coste


def tope_superado(db):
    """True si hoy ya se ha alcanzado el tope global. Ante cualquier fallo
    de lectura devuelve False (mejor dejar pasar que bloquear a todos)."""
    tope = tope_diario_eur()
    if tope <= 0:
        return False
    try:
        return coste_global_hoy(db) >= tope
    except Exception:
        logger.warning("No se pudo comprobar el tope global de gasto en IA", exc_info=True)
        return False


def registrar_gasto_global(db, tin, tout, llamadas=0):
    """Suma el consumo de una petición al contador global del día y avisa al
    dueño al cruzar el 80 % y el 100 % del tope (una vez cada uno al día)."""
    try:
        if not tin and not tout:
            return
        tope = tope_diario_eur()
        dia = _hoy()
        ref = db.collection(_DOC[0]).document(_DOC[1])
        avisos = []

        def _sumar(transaction):
            avisos.clear()  # Firestore puede reintentar la transacción: no duplicar avisos
            datos = ref.get(transaction=transaction).to_dict() or {}
            dias = dict(datos.get("dias") or {})
            actual = dias.get(dia) or {}
            tin_dia = int(actual.get("tokens_in", 0) or 0) + int(tin or 0)
            tout_dia = int(actual.get("tokens_out", 0) or 0) + int(tout or 0)
            coste = coste_estimado(tin_dia, tout_dia)
            nuevo = {
                "tokens_in": tin_dia, "tokens_out": tout_dia,
                "llamadas": int(actual.get("llamadas", 0) or 0) + int(llamadas or 0),
                "coste": coste,
                "aviso_80": bool(actual.get("aviso_80")), "aviso_100": bool(actual.get("aviso_100")),
            }
            if tope > 0:
                if coste >= tope * 0.8 and not nuevo["aviso_80"]:
                    nuevo["aviso_80"] = True
                    avisos.append(("80", coste))
                if coste >= tope and not nuevo["aviso_100"]:
                    nuevo["aviso_100"] = True
                    avisos.append(("100", coste))
            dias[dia] = nuevo
            limite = (datetime.utcnow() - timedelta(days=_DIAS_HISTORICO)).strftime("%Y-%m-%d")
            dias = {d: v for d, v in dias.items() if d >= limite}
            transaction.set(ref, {"dias": dias})
            return coste

        coste = ejecutar_en_transaccion(db, _sumar)
        _cache.update({"dia": dia, "coste": float(coste or 0), "ts": time.monotonic()})
        for nivel, coste_aviso in avisos:
            _avisar(nivel, coste_aviso, tope)
    except Exception:
        logger.warning("No se pudo registrar el gasto global de IA", exc_info=True)


def _avisar(nivel, coste, tope):
    from email_utils import enviar_email_alerta_tope_ia

    destinatario = os.getenv("ADMIN_ALERT_EMAIL") or os.getenv("BREVO_FROM_EMAIL", "dominatuopo@gmail.com")
    enviar_email_alerta_tope_ia(destinatario, coste, tope, superado=(nivel == "100"))
    # Visible en Sentry (nivel ERROR): es una situación que merece atención.
    logger.error("Gasto de IA de hoy al %s %% del tope diario: %.2f € de %.2f €", nivel, coste, tope)
