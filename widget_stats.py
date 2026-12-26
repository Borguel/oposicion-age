"""Estado y cifras públicas y anónimas para el widget del panda (GET /widget-stats).

Solo se devuelven `estado` (una palabra de una lista cerrada) y recuentos (enteros). Ningún uid, correo, importe ni dato
personal sale de aquí. El cálculo recorre una vez la colección `usuarios` más tres recuentos de pendientes (el endpoint lo
cachea cinco minutos, ver blueprints/widget_stats.py).

Cifras:
- registrados: documentos de `usuarios` (incluye cuentas de prueba y la del admin).
- activos_7d: registrados hace MÁS de un día cuya última entrada fue en los últimos 7 días. La última entrada es la mayor
  entre `ultima_visita` (se guarda desde registro_progreso_usuario.inicializar_estadisticas_usuario, como mucho cada hora)
  y `ultima_actividad` (tests/PDF; sirve mientras un usuario aún no ha vuelto a entrar tras estrenarse `ultima_visita`).
- de_pago: usuarios con al menos una suscripción de pago REAL y activa en Stripe (plan básico/premium,
  `stripe_subscription_id` y estado `active`), contados una sola vez aunque paguen varias oposiciones. No cuenta la prueba
  gratuita de la app (no pasa por Stripe), ni planes concedidos a mano desde el admin, ni las cuentas admin.
- nuevos_7d / nuevos_7d_antes: cuentas creadas en los últimos 7 días y en los 7 anteriores.
- altas_14d: cuentas creadas cada día (día de España), de hace 13 días a hoy.
- tests_7d: tests hechos por todos los usuarios en los últimos 7 días. sin_test: registrados que nunca han hecho uno.
- pruebas_acaban: usuarios sin plan de pago cuya última prueba gratuita activa termina en los próximos 3 días.
- pendientes: avisos oficiales, mensajes de soporte y preguntas reportadas por revisar (las bandejas del panel admin).

Estado, por prioridad (gana el primero que se cumple):
- alerta: hay reportes de usuarios, mensajes de soporte o avisos oficiales pendientes de revisar.
- suscripcion: una suscripción de pago real (como en de_pago) se actualizó en las últimas 24 h (`plan_updated_at`): también
  se activa con renovaciones o cambios de plan, no solo con altas nuevas.
- registro: alguna cuenta creada en las últimas 24 h.
- visita: alguna entrada (`ultima_visita`) en la última hora.
- dormido: de 00:00 a 07:00 hora de España y nada de lo anterior.
- reposo: el resto.
"""
import logging
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

from firebase_admin import auth as firebase_auth

from planes import tiene_plan_de_pago_activo

logger = logging.getLogger(__name__)

PLANES_DE_PAGO = ("basico", "premium")

ESTADOS = ("reposo", "visita", "registro", "suscripcion", "alerta", "dormido")
VENTANA_SUSCRIPCION = timedelta(hours=24)
VENTANA_REGISTRO = timedelta(hours=24)
VENTANA_VISITA = timedelta(hours=1)
VENTANA_FIN_PRUEBA = timedelta(days=3)
DIAS_ALTAS = 14
HORAS_DORMIDO = (0, 7)  # [inicio, fin) en hora de España
ZONA_ESPANA = ZoneInfo("Europe/Madrid")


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


def _suscripciones_de_pago_reales(datos):
    for sub in (datos.get("suscripciones") or {}).values():
        sub = sub or {}
        if (sub.get("plan") in PLANES_DE_PAGO and sub.get("stripe_subscription_id")
                and sub.get("subscription_status") == "active"):
            yield sub


def _tiene_pago_real(datos):
    return any(True for _ in _suscripciones_de_pago_reales(datos))


def _pendientes(db):
    """Nº de asuntos por revisar en el panel admin. Mismas bandejas que cuenta blueprints/admin.py:resumen."""

    def contar(coleccion):
        return sum(1 for _ in db.collection(coleccion).where("estado", "==", "pendiente").stream())

    reportes = sum(
        1 for doc in db.collection("errores_generacion").where("fuente", "==", "usuario_admin").stream()
        if (doc.to_dict() or {}).get("estado", "pendiente") == "pendiente"
    )
    return {"avisos": contar("avisos_oficiales"), "soporte": contar("mensajes_soporte"), "reportes": reportes}


def _dia_espana(fecha):
    return fecha.replace(tzinfo=timezone.utc).astimezone(ZONA_ESPANA).date()


def _fechas_tests(datos):
    """(¿ha hecho algún test?, fechas de los que la tienen)."""
    tests = [t or {} for e in (datos.get("estadisticas") or {}).values() for t in ((e or {}).get("historial_tests") or [])]
    return bool(tests), [f for f in (_fecha(t.get("fecha")) for t in tests) if f]


def _acaba_la_prueba(datos, ahora):
    """¿Termina en los próximos días la última prueba gratuita activa de quien aún no paga?"""
    if tiene_plan_de_pago_activo(datos):
        return False
    fines = [_fecha((sub or {}).get("prueba_fin")) for sub in (datos.get("suscripciones") or {}).values()]
    vigentes = [f for f in fines if f and f > ahora]
    return bool(vigentes) and max(vigentes) - ahora <= VENTANA_FIN_PRUEBA


def _es_de_noche(ahora):
    hora = ahora.replace(tzinfo=timezone.utc).astimezone(ZONA_ESPANA).hour
    return HORAS_DORMIDO[0] <= hora < HORAS_DORMIDO[1]


def calcular(db, ahora=None):
    """Estado y cifras (ver el docstring del módulo); `ahora` es una hora UTC sin zona."""
    ahora = ahora or datetime.utcnow()
    limite_alta = ahora - timedelta(days=1)
    limite_visita = ahora - timedelta(days=7)
    hoy = _dia_espana(ahora)
    registrados = activos = de_pago = 0
    nuevos_7d = nuevos_7d_antes = tests_7d = sin_test = pruebas_acaban = 0
    altas_14d = [0] * DIAS_ALTAS
    hay_suscripcion = hay_registro = hay_visita = False
    for doc in db.collection("usuarios").stream():
        datos = doc.to_dict() or {}
        registrados += 1
        alta = _fecha(datos.get("fecha_creacion"))
        visita = _fecha(datos.get("ultima_visita"))
        entradas = [f for f in (visita, _fecha(datos.get("ultima_actividad"))) if f]
        if alta and alta < limite_alta and entradas and max(entradas) >= limite_visita:
            activos += 1
        if alta and ahora - alta < VENTANA_REGISTRO:
            hay_registro = True
        if alta:
            if alta >= limite_visita:
                nuevos_7d += 1
            elif alta >= limite_visita - timedelta(days=7):
                nuevos_7d_antes += 1
            hace_dias = (hoy - _dia_espana(alta)).days
            if 0 <= hace_dias < DIAS_ALTAS:
                altas_14d[DIAS_ALTAS - 1 - hace_dias] += 1
        ha_hecho_tests, fechas_tests = _fechas_tests(datos)
        tests_7d += sum(1 for f in fechas_tests if f >= limite_visita)
        if not ha_hecho_tests:
            sin_test += 1
        if _acaba_la_prueba(datos, ahora):
            pruebas_acaban += 1
        if visita and ahora - visita < VENTANA_VISITA:
            hay_visita = True
        pagos = list(_suscripciones_de_pago_reales(datos))
        if pagos and not _es_cuenta_admin(doc.id):
            de_pago += 1
            if any((f := _fecha(sub.get("plan_updated_at"))) and ahora - f < VENTANA_SUSCRIPCION for sub in pagos):
                hay_suscripcion = True
    pendientes = _pendientes(db)
    if any(pendientes.values()):
        estado = "alerta"
    elif hay_suscripcion:
        estado = "suscripcion"
    elif hay_registro:
        estado = "registro"
    elif hay_visita:
        estado = "visita"
    elif _es_de_noche(ahora):
        estado = "dormido"
    else:
        estado = "reposo"
    return {
        "estado": estado, "registrados": registrados, "activos_7d": activos, "de_pago": de_pago,
        "nuevos_7d": nuevos_7d, "nuevos_7d_antes": nuevos_7d_antes, "altas_14d": altas_14d,
        "tests_7d": tests_7d, "sin_test": sin_test, "pruebas_acaban": pruebas_acaban, "pendientes": pendientes,
    }
