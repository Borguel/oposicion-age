"""Tareas activadas por un cron externo (GitHub Actions), no por un
usuario -- protegidas con un secreto propio (CRON_SECRET_KEY) en vez de
depender de un login, ya que quien llama no es una persona autenticada.
"""
import hmac
import logging
import os
from datetime import date, datetime

from flask import Blueprint, jsonify, request

from firebase_setup import db
from email_utils import (
    enviar_email_racha_en_riesgo,
    enviar_email_reengagement,
    enviar_email_prueba_terminando,
    enviar_email_primeros_pasos,
    enviar_email_prueba_terminada,
    enviar_email_activar_oposicion,
    enviar_email_alerta_coste_ia,
    enviar_email_alerta_avisos_oficiales_pendientes,
    enviar_email_alerta_admin,
    enviar_email_informe_semanal,
)
from marketing_utils import sincronizar_contacto as sincronizar_contacto_marketing
from oposiciones import OPOSICIONES
from planes import ORDEN_PLANES, tiene_plan_de_pago_activo
from push_utils import enviar_push, borrar_suscripcion
from coste_ia import resumen_coste_usuario
import vigilancia_boe
from vigilancia_boe import (
    detectar_avisos_oficiales,
    detectar_avisos_inap,
    detectar_cambios_leyes_vigiladas,
    verificar_bloque_temas_referenciados,
)
from vigilancia_justicia_web import detectar_avisos_justicia_web
from blueprints.pagos import reconciliar_suscripciones_con_stripe
from exportar_temario import generar_export
from suscriptores_avisos import limpiar_pendientes as limpiar_pendientes_avisos
from informe_semanal import construir_informe, registrar_evento

logger = logging.getLogger(__name__)
bp = Blueprint("tareas_programadas", __name__)

# Umbrales de días sin actividad para el email de reengagement: se manda
# solo justo al cruzar cada umbral (no cada día a partir de ahí), para no
# saturar a quien lleva mucho tiempo sin volver.
UMBRALES_REENGAGEMENT = {3, 7, 14, 30}

# Umbrales de días desde el registro para el email de "aún no has activado
# ninguna oposición": dos avisos espaciados en la primera semana (a los 2 y
# a los 6 días) -- suficiente margen para no molestar a quien ya iba a
# activarla por su cuenta, pero sin dejar pasar toda la ventana de la
# prueba gratuita sin insistir ni una vez.
UMBRALES_ACTIVACION = {2, 6}

# Días desde el registro de la secuencia de «primeros pasos» (día 1 y día 3; el del día 5 ya existe: es el aviso de
# «tu prueba termina en 2 días», ver enviar_recordatorios_prueba). Dos variantes según haya hecho ya algún test.
DIAS_PRIMEROS_PASOS = {1, 3}

# Umbral mínimo (€) para que un pico de gasto en IA merezca una alerta --
# evita ruido cuando el gasto total todavía es trivial (p. ej. pasar de
# 0,01€ a 0,05€ es "x5" pero irrelevante) -- y multiplicador sobre la media
# reciente que se considera "un pico". Configurables por si las tarifas o
# el volumen de uso cambian mucho.
UMBRAL_MINIMO_ALERTA_COSTE_IA_EUR = float(os.getenv("IA_ALERTA_GASTO_MINIMO_EUR", "1.0"))
UMBRAL_MULTIPLICADOR_ALERTA_COSTE_IA = float(os.getenv("IA_ALERTA_GASTO_MULTIPLICADOR", "3.0"))


def _guardia_diaria(nombre_tarea):
    """Guarda de "ya ejecutado hoy" para una tarea de cron (mismo patrón que
    ya usaba vigilar_gasto_ia más abajo). Bug real (25/08/2026, auditoría):
    recordatorios-racha/prueba/activacion no tenían esta guarda -- los tres
    workflows de GitHub Actions que los disparan tienen workflow_dispatch
    habilitado, así que un re-disparo manual el mismo día en que ya corrió
    el cron programado duplicaba el email a todo usuario que cruzara el
    umbral ese día. Devuelve (ya_hecho_hoy, marcar_hecho)."""
    hoy = date.today().isoformat()
    ref = db.collection("config").document(f"cron_{nombre_tarea}_ultimo_envio")
    datos = ref.get().to_dict() or {}
    de_hoy = datos.get("fecha") == hoy
    # "completo" no existe en los documentos antiguos (solo {"fecha": ...}):
    # ahí cuenta como hecho. Mientras una ejecución de hoy esté a medias
    # (completo=False) se guarda quién ya recibió su aviso, para que un
    # reintento -- automático (curl --retry) o manual -- nunca lo repita.
    ya_hecho = de_hoy and datos.get("completo", True) is not False
    enviados = set(datos.get("enviados") or []) if (de_hoy and not ya_hecho) else set()

    def marcar_hecho():
        ref.set({"fecha": hoy, "completo": True})

    def ya_enviado(uid):
        return uid in enviados

    def marcar_enviado(uid):
        enviados.add(uid)
        ref.set({"fecha": hoy, "completo": False, "enviados": sorted(enviados)})

    return ya_hecho, marcar_hecho, ya_enviado, marcar_enviado


def _respuesta_con_errores(errores, **resumen):
    """Si algún usuario falló, la respuesta es 500: GitHub Actions marca el
    cron como fallido (y curl reintenta). Es seguro reintentar porque el
    progreso por usuario evita duplicar avisos."""
    logger.error("Tarea programada con %s usuarios con error: %s", errores, resumen)
    return jsonify({"error": "Algunos usuarios fallaron", "usuarios_con_error": errores, **resumen}), 500


def _clave_cron_valida():
    clave_esperada = os.getenv("CRON_SECRET_KEY")
    # hmac.compare_digest en vez de "==": una comparación de string normal
    # sale en cuanto encuentra el primer carácter distinto, así que el
    # tiempo de respuesta varía según cuántos caracteres iniciales acierte
    # quien prueba -- suficiente para, con muchos intentos, ir adivinando
    # CRON_SECRET_KEY carácter a carácter (timing attack). compare_digest
    # siempre tarda lo mismo, acierte o no.
    return bool(clave_esperada) and hmac.compare_digest(request.headers.get("X-Cron-Key", ""), clave_esperada)


@bp.route("/tareas/recordatorios-racha", methods=["POST"])
def enviar_recordatorios_racha():
    if not _clave_cron_valida():
        return jsonify({"error": "No autorizado"}), 401

    ya_hecho, marcar_hecho, ya_enviado, marcar_enviado = _guardia_diaria("recordatorios_racha")
    if ya_hecho:
        return jsonify({"mensaje": "Ya enviado hoy"}), 200

    hoy = date.today()
    en_riesgo = 0
    reengagement = 0
    errores = 0

    for doc in db.collection("usuarios").stream():
        if ya_enviado(doc.id):
            continue
        try:
            resultado = _recordatorio_racha_usuario(doc, hoy)
        except Exception:
            errores += 1
            logger.exception("Recordatorio de racha: fallo con el usuario %s", doc.id)
            continue
        if resultado == "en_riesgo":
            en_riesgo += 1
            marcar_enviado(doc.id)
        elif resultado == "reengagement":
            reengagement += 1
            marcar_enviado(doc.id)

    if errores:
        return _respuesta_con_errores(errores, en_riesgo=en_riesgo, reengagement=reengagement)
    marcar_hecho()
    logger.info("Recordatorios de racha enviados: %s en riesgo, %s reengagement", en_riesgo, reengagement)
    return jsonify({"en_riesgo": en_riesgo, "reengagement": reengagement})


def _recordatorio_racha_usuario(doc, hoy):
    """Envía (si toca) el recordatorio de racha de un usuario. Devuelve
    "en_riesgo", "reengagement" o None si no tocaba enviar nada."""
    datos = doc.to_dict() or {}
    email = datos.get("email")
    if not email:
        return None

    racha = datos.get("racha") or {}
    ultima_fecha_str = racha.get("ultima_fecha")
    if not ultima_fecha_str:
        return None
    try:
        ultima_fecha = date.fromisoformat(ultima_fecha_str)
    except ValueError:
        return None

    dias_sin_actividad = (hoy - ultima_fecha).days
    nombre = datos.get("nombre") or ""

    if dias_sin_actividad == 1 and racha.get("racha_actual", 0) > 0:
        enviar_email_racha_en_riesgo(email, racha["racha_actual"], nombre=nombre)
        for suscripcion in datos.get("push_subscriptions", []):
            resultado_push = enviar_push(
                suscripcion,
                "🔥 No pierdas tu racha",
                f"Llevas {racha['racha_actual']} días seguidos estudiando. Haz un test hoy para no perderla.",
            )
            # Bug real (ronda de auditoría #4): borrar_suscripcion ya
            # existía para limpiar una suscripción caducada (navegador
            # desinstaló la PWA, permiso revocado), pero nunca se
            # llamaba desde ningún sitio -- se iban acumulando
            # suscripciones muertas que solo generaban llamadas al
            # servicio de push que nunca llegan a nadie.
            if resultado_push is None:
                borrar_suscripcion(db, doc.id, suscripcion.get("endpoint"))
        return "en_riesgo"
    if dias_sin_actividad in UMBRALES_REENGAGEMENT:
        enviar_email_reengagement(email, dias_sin_actividad, nombre=nombre)
        return "reengagement"
    return None


@bp.route("/tareas/recordatorios-prueba", methods=["POST"])
def enviar_recordatorios_prueba():
    """Avisa por email del final de la prueba gratuita Premium (planes.py):
    2 días antes de que termine, y el primer día después de haber terminado,
    para cada oposición del usuario cuya prueba cruce ese umbral -- cada
    oposición activada tiene su propia prueba independiente (ver
    activar_oposicion_usuario en registro_progreso_usuario.py), así que ya
    no es un único aviso por cuenta como antes. No avisa de una oposición ya
    contratada con Básico o Premium (el plan real de esa entrada ya no es
    "gratis", que es la única condición que necesita la prueba para haber
    llegado a arrancar en ella)."""
    if not _clave_cron_valida():
        return jsonify({"error": "No autorizado"}), 401

    ya_hecho, marcar_hecho, ya_enviado, marcar_enviado = _guardia_diaria("recordatorios_prueba")
    if ya_hecho:
        return jsonify({"mensaje": "Ya enviado hoy"}), 200

    hoy = date.today()
    terminando = 0
    terminada = 0
    errores = 0

    for doc in db.collection("usuarios").stream():
        if ya_enviado(doc.id):
            continue
        try:
            enviados_terminando, enviados_terminada = _recordatorio_prueba_usuario(doc, hoy)
        except Exception:
            errores += 1
            logger.exception("Recordatorio de prueba: fallo con el usuario %s", doc.id)
            continue
        terminando += enviados_terminando
        terminada += enviados_terminada
        if enviados_terminando or enviados_terminada:
            marcar_enviado(doc.id)

    if errores:
        return _respuesta_con_errores(errores, terminando=terminando, terminada=terminada)
    marcar_hecho()
    logger.info("Recordatorios de prueba enviados: %s terminando, %s terminada", terminando, terminada)
    return jsonify({"terminando": terminando, "terminada": terminada})


def _recordatorio_prueba_usuario(doc, hoy):
    """Envía los avisos de fin de prueba de un usuario. Devuelve
    (terminando, terminada): cuántos avisos de cada tipo se enviaron."""
    terminando = 0
    terminada = 0
    datos = doc.to_dict() or {}
    email = datos.get("email")
    if not email:
        return 0, 0
    nombre = datos.get("nombre") or ""

    # Bug real (25/08/2026, auditoría): quien ya paga Premium/Básico en
    # OTRA oposición seguía recibiendo este email al terminar la prueba
    # de una oposición nueva, con el texto fijo "tu cuenta ha quedado
    # bloqueada hasta que elijas un plan" -- información falsa, su
    # cuenta seguía con acceso completo por la oposición que sí paga.
    # Mismo criterio que ya usa el frontend (construirBannerPrueba en
    # auth.js) para no mostrar ningún aviso de prueba a estas cuentas.
    if tiene_plan_de_pago_activo(datos):
        return 0, 0

    for oposicion, sub in (datos.get("suscripciones", {}) or {}).items():
        prueba_fin = (sub or {}).get("prueba_fin")
        if not prueba_fin:
            continue
        plan_pago = (sub or {}).get("plan", "gratis")
        if ORDEN_PLANES.get(plan_pago, 0) >= ORDEN_PLANES["basico"]:
            continue

        try:
            fin_fecha = date.fromisoformat(prueba_fin[:10])
        except ValueError:
            continue

        oposicion_nombre = OPOSICIONES.get(oposicion, {}).get("nombre")
        dias_restantes = (fin_fecha - hoy).days
        if dias_restantes == 2:
            enviar_email_prueba_terminando(email, dias_restantes, nombre=nombre, oposicion_nombre=oposicion_nombre)
            terminando += 1
        elif dias_restantes == -1:
            enviar_email_prueba_terminada(email, nombre=nombre, oposicion_nombre=oposicion_nombre)
            sincronizar_contacto_marketing(email, nombre=nombre, estado="sin_suscripcion")
            terminada += 1
    return terminando, terminada


@bp.route("/tareas/recordatorios-activacion", methods=["POST"])
def enviar_recordatorios_activacion():
    """Avisa a quien se registró pero nunca llegó a activar ninguna
    oposición (suscripciones vacío): sin ese paso la cuenta no tiene
    ninguna herramienta disponible y la prueba gratuita ni siquiera ha
    arrancado (ver activar_oposicion_usuario en
    registro_progreso_usuario.py) -- este hueco no lo cubre ningún otro
    cron: los recordatorios de racha exigen tener ya una racha empezada, y
    los de fin de prueba exigen tener ya una oposición con prueba_fin, así
    que una cuenta completamente en blanco no recibía nada más después del
    correo de bienvenida único del registro."""
    if not _clave_cron_valida():
        return jsonify({"error": "No autorizado"}), 401

    ya_hecho, marcar_hecho, ya_enviado, marcar_enviado = _guardia_diaria("recordatorios_activacion")
    if ya_hecho:
        return jsonify({"mensaje": "Ya enviado hoy"}), 200

    hoy = date.today()
    avisados = 0
    errores = 0

    for doc in db.collection("usuarios").stream():
        if ya_enviado(doc.id):
            continue
        try:
            enviado = _recordatorio_activacion_usuario(doc, hoy)
        except Exception:
            errores += 1
            logger.exception("Recordatorio de activación: fallo con el usuario %s", doc.id)
            continue
        if enviado:
            avisados += 1
            marcar_enviado(doc.id)

    if errores:
        return _respuesta_con_errores(errores, avisados=avisados)
    marcar_hecho()
    logger.info("Recordatorios de activación enviados: %s", avisados)
    return jsonify({"avisados": avisados})


def _recordatorio_activacion_usuario(doc, hoy):
    """Envía el aviso de "activa tu oposición" si toca. True si se envió."""
    datos = doc.to_dict() or {}
    email = datos.get("email")
    if not email or datos.get("suscripciones"):
        return False

    fecha_creacion_str = datos.get("fecha_creacion")
    if not fecha_creacion_str:
        return False
    try:
        fecha_creacion = datetime.fromisoformat(fecha_creacion_str).date()
    except ValueError:
        return False

    dias_desde_registro = (hoy - fecha_creacion).days
    if dias_desde_registro not in UMBRALES_ACTIVACION:
        return False

    enviar_email_activar_oposicion(email, nombre=datos.get("nombre") or "")
    return True


@bp.route("/tareas/recordatorios-primeros-dias", methods=["POST"])
def enviar_recordatorios_primeros_dias():
    """Secuencia de los primeros días tras el registro (día 1 y día 3), pensada para quien se registra, hace un
    test (o ninguno) y no vuelve: invita a hacer el primer test corto si aún no lo ha hecho, o a repasar los fallos
    si ya lo hizo. Solo cuentas con alguna oposición activada y sin plan de pago (quien paga ya está enganchado y
    quien no ha elegido oposición recibe el aviso de activación)."""
    if not _clave_cron_valida():
        return jsonify({"error": "No autorizado"}), 401

    ya_hecho, marcar_hecho, ya_enviado, marcar_enviado = _guardia_diaria("recordatorios_primeros_dias")
    if ya_hecho:
        return jsonify({"mensaje": "Ya enviado hoy"}), 200

    hoy = date.today()
    avisados = 0
    errores = 0
    for doc in db.collection("usuarios").stream():
        if ya_enviado(doc.id):
            continue
        try:
            enviado = _recordatorio_primeros_dias_usuario(doc, hoy)
        except Exception:
            errores += 1
            logger.exception("Primeros días: fallo con el usuario %s", doc.id)
            continue
        if enviado:
            avisados += 1
            marcar_enviado(doc.id)

    if errores:
        return _respuesta_con_errores(errores, avisados=avisados)
    marcar_hecho()
    logger.info("Correos de primeros días enviados: %s", avisados)
    return jsonify({"avisados": avisados})


def _recordatorio_primeros_dias_usuario(doc, hoy):
    """Envía el correo del día 1 o 3 si toca. True si se envió."""
    datos = doc.to_dict() or {}
    email = datos.get("email")
    suscripciones = datos.get("suscripciones") or {}
    if not email or not suscripciones or tiene_plan_de_pago_activo(datos):
        return False
    # Cuentas que solo tienen oposiciones privadas (Metro, Las Rozas): no son usuarios del embudo público.
    if all((OPOSICIONES.get(op) or {}).get("oculta") for op in suscripciones):
        return False
    try:
        dias = (hoy - datetime.fromisoformat(datos.get("fecha_creacion") or "").date()).days
    except ValueError:
        return False
    if dias not in DIAS_PRIMEROS_PASOS:
        return False
    ha_hecho_test = any(True for _ in db.collection("usuarios").document(doc.id).collection("tests")
                        .where("estado", "==", "finalizado").limit(1).stream())
    oposicion = sorted(suscripciones)[0]
    enviar_email_primeros_pasos(email, dias, ha_hecho_test, nombre=datos.get("nombre") or "",
                                oposicion_nombre=OPOSICIONES.get(oposicion, {}).get("nombre"))
    return True


@bp.route("/tareas/vigilar-gasto-ia", methods=["POST"])
def vigilar_gasto_ia():
    """Compara el gasto en IA de HOY con la media de los últimos días y
    avisa por email al dueño de la web si hay un pico anómalo (posible
    abuso o un bug), antes de que llegue como sorpresa en la factura de
    DeepSeek. coste_ia.py solo guarda un total por MES (no por día) para no
    añadir una escritura extra en el camino caliente de cada petición que
    usa IA -- aquí se toma una foto diaria de ese total acumulado y el
    gasto de hoy se calcula por diferencia con la foto de ayer, guardada en
    config/coste_ia_alerta."""
    if not _clave_cron_valida():
        return jsonify({"error": "No autorizado"}), 401

    hoy = date.today().isoformat()
    ref = db.collection("config").document("coste_ia_alerta")
    estado = ref.get().to_dict() or {}

    if estado.get("fecha") == hoy:
        return jsonify({"mensaje": "Ya comprobado hoy"}), 200

    total_acumulado_mes = 0.0
    for doc in db.collection("usuarios").stream():
        coste_mes, _coste_total, _tokens = resumen_coste_usuario(doc.to_dict() or {})
        total_acumulado_mes += coste_mes

    fecha_anterior = estado.get("fecha")
    total_anterior = estado.get("total_acumulado_mes", 0.0) or 0.0
    mes_actual = datetime.utcnow().strftime("%Y-%m")
    gasto_hoy = total_acumulado_mes - total_anterior
    # Sin foto previa, o foto de un mes distinto (el total del mes se
    # reinicia a 0 cada mes -- la resta no significaría "gasto de hoy" en
    # ninguno de los dos casos): se guarda la foto de hoy como referencia y
    # se sale sin avisar, no hay nada útil que comparar todavía.
    if not fecha_anterior or gasto_hoy < 0 or not fecha_anterior.startswith(mes_actual):
        gasto_hoy = None

    historial = estado.get("historial") or []
    aviso_enviado = False
    if gasto_hoy is not None:
        media_reciente = sum(historial[-7:]) / len(historial[-7:]) if historial else 0.0
        si_pico = gasto_hoy >= UMBRAL_MINIMO_ALERTA_COSTE_IA_EUR and (
            media_reciente == 0 or gasto_hoy >= media_reciente * UMBRAL_MULTIPLICADOR_ALERTA_COSTE_IA
        )
        if si_pico:
            destinatario = os.getenv("ADMIN_ALERT_EMAIL") or os.getenv("BREVO_FROM_EMAIL", "dominatuopo@gmail.com")
            enviar_email_alerta_coste_ia(destinatario, gasto_hoy, media_reciente)
            aviso_enviado = True
        historial.append(round(gasto_hoy, 4))
        historial = historial[-14:]  # no crecer sin límite

    ref.set({"fecha": hoy, "total_acumulado_mes": total_acumulado_mes, "historial": historial})

    logger.info("Vigilancia de gasto en IA: hoy=%s€, aviso_enviado=%s", gasto_hoy, aviso_enviado)
    return jsonify({"gasto_hoy": gasto_hoy, "aviso_enviado": aviso_enviado})


# Días seguidos con problemas en el BOE a partir de los cuales se avisa al
# dueño (y luego cada 7): un día suelto de API caída es normal, varios no.
DIAS_PROBLEMAS_BOE_PARA_AVISAR = 2


def _actualizar_salud_vigilancia(problemas):
    """Lleva la cuenta de días seguidos con problemas en la vigilancia del
    BOE (config/vigilancia_boe_salud) y avisa al dueño al llegar a
    DIAS_PROBLEMAS_BOE_PARA_AVISAR. Nunca debe romper el cron."""
    try:
        hoy = date.today().isoformat()
        ref = db.collection("config").document("vigilancia_boe_salud")
        estado = ref.get().to_dict() or {}
        dias = int(estado.get("dias_seguidos_con_problemas", 0) or 0)
        if not problemas:
            if dias:
                ref.set({"dias_seguidos_con_problemas": 0, "ultimo_dia": hoy, "problemas": []})
            return
        if estado.get("ultimo_dia") != hoy:
            dias += 1
        ya_avisado_hoy = estado.get("avisado_dia") == hoy
        ref.set({"dias_seguidos_con_problemas": dias, "ultimo_dia": hoy, "problemas": problemas[:20],
                 "avisado_dia": estado.get("avisado_dia", "")})
        toca_avisar = dias >= DIAS_PROBLEMAS_BOE_PARA_AVISAR and (
            dias == DIAS_PROBLEMAS_BOE_PARA_AVISAR or (dias - DIAS_PROBLEMAS_BOE_PARA_AVISAR) % 7 == 0
        )
        if toca_avisar and not ya_avisado_hoy:
            destinatario = os.getenv("ADMIN_ALERT_EMAIL") or os.getenv("BREVO_FROM_EMAIL", "dominatuopo@gmail.com")
            lineas = [f"{dias} días seguidos con problemas en la vigilancia del BOE. Mientras tanto no se detectan avisos ni cambios de leyes."]
            lineas += sorted(set(problemas))[:8]
            enviar_email_alerta_admin(destinatario, "La vigilancia del BOE lleva varios días con problemas", lineas)
            ref.set({"avisado_dia": hoy}, merge=True)
    except Exception:
        logger.exception("No se pudo actualizar la salud de la vigilancia del BOE")


@bp.route("/tareas/vigilar-boe", methods=["POST"])
def vigilar_boe():
    """Revisa el BOE (leyes vigiladas + sumario diario) y deja en Firestore
    propuestas/avisos PENDIENTES de revisión -- nunca publica nada solo, el
    dueño tiene que aprobarlos desde el panel de admin (ver vigilancia_boe.py
    y blueprints/admin.py)."""
    if not _clave_cron_valida():
        return jsonify({"error": "No autorizado"}), 401

    vigilancia_boe.PROBLEMAS_EJECUCION.clear()
    avisos_creados = detectar_avisos_oficiales(db)
    # Complementa al BOE (que nunca cubre publicaciones que solo salen en
    # inap.es/run.gob.es, como listas de admitidos o notas de corte) con
    # una búsqueda web real -- ver vigilancia_boe.py::detectar_avisos_inap
    # para el control de coste (unas pocas consultas fijas al día).
    avisos_inap_creados = detectar_avisos_inap(db)
    # Lo que más buscan los opositores (notas, plantillas, listas de aptos...) sale solo en la web de cada proceso del
    # Ministerio de Justicia, no en el BOE: se lee directamente (sin IA) -- ver vigilancia_justicia_web.py.
    avisos_justicia_creados = detectar_avisos_justicia_web(db)
    total_avisos = avisos_creados + avisos_inap_creados + avisos_justicia_creados
    if total_avisos > 0:
        # Sin este aviso, un aviso nuevo se quedaba esperando en Firestore
        # hasta que alguien abriera el panel de admin por su cuenta -- ver
        # email_utils.enviar_email_alerta_avisos_oficiales_pendientes.
        destinatario = os.getenv("ADMIN_ALERT_EMAIL") or os.getenv("BREVO_FROM_EMAIL", "dominatuopo@gmail.com")
        enviar_email_alerta_avisos_oficiales_pendientes(
            destinatario, total_avisos, avisos_creados, avisos_inap_creados,
            **({"total_justicia": avisos_justicia_creados} if avisos_justicia_creados else {}))
    cambios_propuestos = detectar_cambios_leyes_vigiladas(db)
    # Chequeo de salud, no de vigilancia -- barato (solo lee Firestore, sin
    # llamadas al BOE ni a DeepSeek) así que se hace en cada ciclo diario.
    temas_faltantes = verificar_bloque_temas_referenciados(db)
    _actualizar_salud_vigilancia(list(vigilancia_boe.PROBLEMAS_EJECUCION))
    # Minimización de datos: solicitudes de avisos sin confirmar de >7 días.
    limpiar_pendientes_avisos(db)

    logger.info(
        "Vigilancia BOE: %s avisos oficiales nuevos (%s vía búsqueda INAP, %s de la web de Justicia), %s propuestas de cambio de temario, %s temas referenciados que ya no existen",
        total_avisos, avisos_inap_creados, avisos_justicia_creados, cambios_propuestos, len(temas_faltantes),
    )
    return jsonify({
        "avisos_creados": total_avisos,
        "cambios_propuestos": cambios_propuestos,
        "temas_faltantes": len(temas_faltantes),
    })


@bp.route("/tareas/reconciliar-stripe", methods=["POST"])
def reconciliar_stripe():
    """Red de seguridad frente a un webhook de Stripe perdido -- ver
    blueprints/pagos.py::reconciliar_suscripciones_con_stripe. Sin esto,
    el estado guardado en Firestore podía quedar desincronizado del real
    en Stripe indefinidamente, sin que nada volviera a comprobarlo."""
    if not _clave_cron_valida():
        return jsonify({"error": "No autorizado"}), 401

    revisadas, corregidas = reconciliar_suscripciones_con_stripe(db)

    logger.info("Reconciliación con Stripe: %s revisadas, %s corregidas", revisadas, corregidas)
    registrar_evento(db, "stripe_corregidas", corregidas)
    if corregidas:
        # Una corrección significa que se perdió un webhook de Stripe (o hubo
        # un fallo de sincronización): conviene que el dueño lo sepa, no que
        # quede solo en el log.
        destinatario = os.getenv("ADMIN_ALERT_EMAIL") or os.getenv("BREVO_FROM_EMAIL", "dominatuopo@gmail.com")
        enviar_email_alerta_admin(
            destinatario, "Stripe y la web estaban desincronizados",
            [f"La reconciliación diaria ha corregido {corregidas} suscripciones de {revisadas} revisadas.",
             "Significa que algún aviso (webhook) de Stripe no llegó o falló. Ya está corregido; si se repite, hay que revisar el webhook."],
        )
    return jsonify({"revisadas": revisadas, "corregidas": corregidas})


@bp.route("/tareas/exportar-temario", methods=["POST"])
def exportar_temario():
    """Copia legible del temario + informe de coherencia + pendientes de
    revisión (ver exportar_temario.py). El workflow exportar-temario.yml la
    guarda cada día en la rama `temario-export` del repositorio: historial,
    copia de seguridad del temario y vía para que Claude lo revise. Solo
    lectura sobre Firestore."""
    if not _clave_cron_valida():
        return jsonify({"error": "No autorizado"}), 401
    resultado = generar_export(db)
    respuesta = jsonify(resultado)
    respuesta.headers["Cache-Control"] = "no-store"
    return respuesta


@bp.route("/tareas/informe-semanal", methods=["POST"])
def informe_semanal():
    """Informe semanal por correo al dueño: lo que haya que mirar y cuatro
    datos de la semana, o un "todo en orden" corto (ver informe_semanal.py).
    Una sola vez por día aunque se relance el workflow."""
    if not _clave_cron_valida():
        return jsonify({"error": "No autorizado"}), 401
    ya_hecho, marcar_hecho, _, _ = _guardia_diaria("informe_semanal")
    if ya_hecho:
        return jsonify({"mensaje": "Ya enviado hoy"}), 200

    accionables, datos = construir_informe(db)
    destinatario = os.getenv("ADMIN_ALERT_EMAIL") or os.getenv("BREVO_FROM_EMAIL", "dominatuopo@gmail.com")
    enviar_email_informe_semanal(destinatario, accionables, datos)
    marcar_hecho()
    logger.info("Informe semanal enviado: %s cosas que mirar", len(accionables))
    return jsonify({"accionables": len(accionables), "datos": len(datos)})
