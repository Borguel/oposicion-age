"""Suscriptores de avisos de convocatoria (visitantes que aún no tienen cuenta
y piden que les avisemos por correo de convocatorias, listas y fechas de
examen de las oposiciones que eligen).

Diseño legal (RGPD, LOPDGDD, LSSI):
- Base legal: consentimiento expreso (casilla sin marcar) con DOBLE
  confirmación: nadie recibe avisos hasta pulsar el botón del correo.
- Solo se guarda el correo y las oposiciones elegidas, más la prueba del
  consentimiento (fecha, versión del texto, página de origen e IP como hash
  con clave, nunca en claro).
- Los enlaces de confirmación y de baja son tokens firmados (HMAC) sin estado:
  no hay nada que robar en Firestore para confirmar o dar de baja a otra
  persona. Sin AVISOS_HMAC_SECRET no se envía ningún enlace.
- Una baja borra el correo en claro: solo queda el hash del id y la fecha.
- Las solicitudes sin confirmar se borran a los 7 días.
- Firestore es la fuente de verdad; Brevo (marketing_utils) es un espejo
  best-effort que nunca debe romper una petición.
"""
import hashlib
import hmac
import logging
import os
import re
import time
from datetime import datetime, timedelta

logger = logging.getLogger(__name__)

COLECCION = "suscriptores_avisos"
# Versión del texto de consentimiento que ve la persona: si cambia el texto
# del formulario (frontend/assets/avisame.js) hay que cambiar también esto,
# para saber siempre QUÉ aceptó cada suscriptor.
VERSION_TEXTO_CONSENTIMIENTO = "2026-12-02"
OPOSICIONES_AVISOS = ("AGE", "GACE", "AUXILIAR", "AUXILIO_JUDICIAL", "TRAMITACION_PROCESAL", "GESTION_PROCESAL")

_CADUCIDAD_CONFIRMACION_S = 48 * 3600
_ESPERA_REENVIO_CONFIRMACION_S = 10 * 60
_DIAS_PENDIENTE = 7
_MAX_LONG_EMAIL = 254
_MAX_LONG_ORIGEN = 120
_PATRON_EMAIL = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


class SecretoNoConfigurado(RuntimeError):
    pass


def _secreto():
    secreto = os.getenv("AVISOS_HMAC_SECRET")
    if not secreto:
        raise SecretoNoConfigurado("AVISOS_HMAC_SECRET no está configurada")
    return secreto.encode("utf-8")


def _firma(mensaje):
    return hmac.new(_secreto(), mensaje.encode("utf-8"), hashlib.sha256).hexdigest()[:40]


def normalizar_email(email):
    return (email or "").strip().lower()


def email_valido(email):
    return bool(email) and len(email) <= _MAX_LONG_EMAIL and bool(_PATRON_EMAIL.match(email))


def id_suscriptor(email):
    return hashlib.sha256(normalizar_email(email).encode("utf-8")).hexdigest()


def hash_ip(ip):
    return _firma("ip:" + (ip or ""))[:32]


def token_baja(sid):
    return _firma(f"baja:{sid}")


def verificar_token_baja(sid, token):
    return bool(sid) and bool(token) and hmac.compare_digest(token_baja(sid), str(token))


def token_confirmacion(sid, ahora=None):
    caduca = int((ahora if ahora is not None else time.time()) + _CADUCIDAD_CONFIRMACION_S)
    return f"{caduca}.{_firma(f'confirmar:{sid}:{caduca}')}"


def verificar_token_confirmacion(sid, token, ahora=None):
    try:
        caduca_txt, firma = str(token).split(".", 1)
        caduca = int(caduca_txt)
    except (ValueError, AttributeError):
        return False
    if not sid or caduca < (ahora if ahora is not None else time.time()):
        return False
    return hmac.compare_digest(_firma(f"confirmar:{sid}:{caduca}"), firma)


def _frontend_url():
    return os.getenv("FRONTEND_URL", "http://localhost:8080")


def backend_url():
    return os.getenv("BACKEND_PUBLIC_URL", "https://oposicion-age.onrender.com")


def enlace_confirmacion(sid):
    return f"{_frontend_url()}/avisos-convocatoria/confirmar/?e={sid}&t={token_confirmacion(sid)}"


def enlace_baja(sid):
    return f"{_frontend_url()}/avisos-convocatoria/baja/?e={sid}&t={token_baja(sid)}"


def cabeceras_baja_un_clic(sid):
    """Cabeceras RFC 8058 (baja con un clic) que exigen Gmail y Yahoo."""
    url = f"{backend_url()}/avisos-convocatoria/baja-un-clic?e={sid}&t={token_baja(sid)}"
    return {"List-Unsubscribe": f"<{url}>", "List-Unsubscribe-Post": "List-Unsubscribe=One-Click"}


def _oposiciones_validas(oposiciones):
    if not isinstance(oposiciones, (list, tuple)):
        return []
    vistas = []
    for op in oposiciones:
        op = str(op).strip().upper()
        if op in OPOSICIONES_AVISOS and op not in vistas:
            vistas.append(op)
    return vistas


def solicitar_suscripcion(db, email, oposiciones, origen, ip, *, enviar_confirmacion):
    """Registra la solicitud (estado "pendiente") y manda el correo de
    confirmación. Devuelve "enviada", "ya_confirmada", "espera" (se pidió
    hace menos de 10 min) o "sin_oposiciones". El llamador responde SIEMPRE
    lo mismo al visitante: así no se puede averiguar qué correos ya están."""
    email = normalizar_email(email)
    oposiciones = _oposiciones_validas(oposiciones)
    if not oposiciones:
        return "sin_oposiciones"
    sid = id_suscriptor(email)
    ref = db.collection(COLECCION).document(sid)
    previo = ref.get().to_dict() or {}
    ahora = datetime.utcnow()

    if previo.get("estado") == "confirmado":
        # Ya recibe avisos: se amplían las oposiciones sin pedir otra
        # confirmación solo si son de las que ya tiene; si pide una nueva,
        # se trata como solicitud nueva (nuevo consentimiento) más abajo.
        if set(oposiciones) <= set(previo.get("oposiciones") or []):
            return "ya_confirmada"

    if previo.get("estado") == "pendiente" and previo.get("ultimo_envio_confirmacion"):
        try:
            hace = (ahora - datetime.fromisoformat(previo["ultimo_envio_confirmacion"])).total_seconds()
        except ValueError:
            hace = _ESPERA_REENVIO_CONFIRMACION_S
        if hace < _ESPERA_REENVIO_CONFIRMACION_S:
            return "espera"

    confirmado_antes = previo.get("estado") == "confirmado"
    ref.set({
        "email": email,
        # Si ya estaba confirmado y pide otra oposición, sigue recibiendo las
        # que tenía; la nueva solo cuenta cuando confirme otra vez.
        "estado": "confirmado" if confirmado_antes else "pendiente",
        "oposiciones": previo.get("oposiciones") if confirmado_antes else oposiciones,
        "oposiciones_solicitadas": oposiciones,
        "fecha_alta": previo.get("fecha_alta") if confirmado_antes else ahora.isoformat(),
        "ultimo_envio_confirmacion": ahora.isoformat(),
        "consentimiento": {
            "fecha": ahora.isoformat(),
            "version_texto": VERSION_TEXTO_CONSENTIMIENTO,
            "origen": str(origen or "")[:_MAX_LONG_ORIGEN],
            "ip_hash": hash_ip(ip),
        },
    })
    enviar_confirmacion(email, enlace_confirmacion(sid))
    return "enviada"


def confirmar(db, sid, token, *, sincronizar):
    """Devuelve "ok", "ya_confirmada" o "invalido"."""
    if not verificar_token_confirmacion(sid, token):
        return "invalido"
    ref = db.collection(COLECCION).document(sid)
    d = ref.get().to_dict() or {}
    estado = d.get("estado")
    if estado not in ("pendiente", "confirmado") or not d.get("email"):
        return "invalido"
    solicitadas = d.get("oposiciones_solicitadas") or d.get("oposiciones") or []
    if estado == "confirmado" and set(solicitadas) <= set(d.get("oposiciones") or []):
        return "ya_confirmada"
    oposiciones = sorted(set(d.get("oposiciones") or []) | set(solicitadas))
    ref.set({
        "estado": "confirmado", "oposiciones": oposiciones, "oposiciones_solicitadas": oposiciones,
        "fecha_confirmacion": datetime.utcnow().isoformat(),
    }, merge=True)
    sincronizar(d["email"], oposiciones)
    return "ok"


def dar_de_baja(db, sid, token, *, quitar_de_listas):
    """Idempotente. Borra el correo en claro: solo queda el hash del id."""
    if not verificar_token_baja(sid, token):
        return "invalido"
    ref = db.collection(COLECCION).document(sid)
    d = ref.get().to_dict() or {}
    email = d.get("email")
    if d.get("estado") != "baja":
        ref.set({"estado": "baja", "fecha_baja": datetime.utcnow().isoformat()})
    if email:
        quitar_de_listas(email)
    return "ok"


def suscriptores_confirmados(db, oposiciones):
    """[(sid, email)] de quien tiene confirmado AL MENOS una de `oposiciones`."""
    buscadas = set(oposiciones)
    resultado = []
    for doc in db.collection(COLECCION).where("estado", "==", "confirmado").stream():
        d = doc.to_dict() or {}
        if d.get("email") and buscadas & set(d.get("oposiciones") or []):
            resultado.append((doc.id, d["email"]))
    return resultado


def limpiar_pendientes(db, ahora=None):
    """Borra las solicitudes sin confirmar de más de 7 días (minimización de
    datos). Devuelve cuántas borró. Nunca propaga errores."""
    try:
        corte = ((ahora or datetime.utcnow()) - timedelta(days=_DIAS_PENDIENTE)).isoformat()
        borradas = 0
        for doc in list(db.collection(COLECCION).where("estado", "==", "pendiente").stream()):
            if (doc.to_dict() or {}).get("fecha_alta", "") < corte:
                doc.reference.delete()
                borradas += 1
        return borradas
    except Exception:
        logger.warning("No se pudieron limpiar las solicitudes de avisos sin confirmar", exc_info=True)
        return 0


def resumen(db):
    """(confirmados, nuevos_ultimos_7_dias) para el informe semanal."""
    corte = (datetime.utcnow() - timedelta(days=7)).isoformat()
    total = nuevos = 0
    for doc in db.collection(COLECCION).where("estado", "==", "confirmado").stream():
        total += 1
        if (doc.to_dict() or {}).get("fecha_confirmacion", "") >= corte:
            nuevos += 1
    return total, nuevos


def listado_admin(db, limite=500):
    """Para el panel de administración. Devuelve contadores y la lista de
    confirmados y pendientes (con correo). Las bajas solo se cuentan: de
    ellas no queda el correo, por diseño."""
    contadores = {"confirmado": 0, "pendiente": 0, "baja": 0}
    por_oposicion = {op: 0 for op in OPOSICIONES_AVISOS}
    filas = []
    for doc in db.collection(COLECCION).stream():
        d = doc.to_dict() or {}
        estado = d.get("estado")
        if estado in contadores:
            contadores[estado] += 1
        if estado not in ("confirmado", "pendiente") or not d.get("email"):
            continue
        if estado == "confirmado":
            for op in d.get("oposiciones") or []:
                if op in por_oposicion:
                    por_oposicion[op] += 1
        filas.append({
            "id": doc.id, "email": d["email"], "estado": estado,
            "oposiciones": d.get("oposiciones") or d.get("oposiciones_solicitadas") or [],
            "fecha": d.get("fecha_confirmacion") or d.get("fecha_alta") or "",
            "origen": (d.get("consentimiento") or {}).get("origen", ""),
        })
    filas.sort(key=lambda f: f["fecha"], reverse=True)
    return {"contadores": contadores, "por_oposicion": por_oposicion, "suscriptores": filas[:limite],
            "hay_mas": len(filas) > limite}
