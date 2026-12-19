"""Envío de correos transaccionales (bienvenida, recuperar contraseña,
cancelación de suscripción, avisos de racha...) usando la API transaccional
de Brevo. Si BREVO_API_KEY no está configurada, o el envío falla, no se
lanza ninguna excepción hacia quien llama: ninguna acción del usuario
(registro, cancelar suscripción, pedir un reset...) debe romperse porque un
email no se haya podido enviar.

Cada correo se manda por una plantilla de Brevo (Campañas -> Plantillas ->
Transaccional; el diseño se edita ahí sin tocar código) si su variable de
entorno BREVO_TEMPLATE_* está configurada (con el ID numérico de la
plantilla); si no, cae al HTML de reserva definido aquí mismo (_plantilla_html),
con la misma imagen de marca que el resto de la web (colores y logo de
theme.css/favicon), para que el envío nunca dependa de haber montado ya las
plantillas en Brevo."""
import logging
import time
import os
from html import escape
import requests

from planes import DURACION_PRUEBA_DIAS

logger = logging.getLogger(__name__)

BREVO_API_URL = "https://api.brevo.com/v3/smtp/email"
_ESPERA_REINTENTO_EMAIL_S = 2

# Paleta de marca (idéntica a las variables --age-* de frontend/assets/theme.css,
# modo claro -- el correo siempre se manda en claro: no todos los clientes de
# email respetan prefers-color-scheme, y un fondo oscuro mal soportado es
# ilegible en más sitios de los que ayuda).
_COLOR_NAVY = "#1b1f2e"
_COLOR_PRIMARY = "#ffa633"
_COLOR_INK = "#16181d"
_COLOR_INK_SOFT = "#6b7280"
_COLOR_BG = "#f6f7f9"


def _remitente():
    return {
        "email": os.getenv("BREVO_FROM_EMAIL", "dominatuopo@gmail.com"),
        "name": os.getenv("BREVO_FROM_NOMBRE", "Domina tu Opo"),
    }


def _enviar(destinatario, motivo, *, asunto=None, html=None, template_id=None, datos=None, cabeceras=None):
    if not destinatario:
        return
    api_key = os.getenv("BREVO_API_KEY")
    if not api_key:
        logger.warning("BREVO_API_KEY no configurada: no se envía email de %s", motivo)
        return

    payload = {"sender": _remitente(), "to": [{"email": destinatario}]}
    if template_id:
        payload["templateId"] = int(template_id)
        payload["params"] = datos or {}
    else:
        payload["subject"] = asunto
        payload["htmlContent"] = html

    if cabeceras:
        payload["headers"] = cabeceras  # p. ej. List-Unsubscribe (baja con un clic)

    headers = {"api-key": api_key, "Content-Type": "application/json", "Accept": "application/json"}
    # Un único reintento ante un fallo pasajero (timeout, red, 429 o 5xx de
    # Brevo): un correo de verificación, de pago o una alerta al dueño no
    # debe perderse por un parpadeo. Un 4xx (clave caducada, remitente no
    # verificado...) no se arregla reintentando.
    for intento in (1, 2):
        try:
            respuesta = requests.post(BREVO_API_URL, headers=headers, json=payload, timeout=10)
        except Exception:
            if intento == 1:
                time.sleep(_ESPERA_REINTENTO_EMAIL_S)
                continue
            # logger.error/exception llegan a Sentry (event_level=ERROR en
            # app.py); un simple warning no avisaba a nadie y, si Brevo se
            # caía o caducaba la clave, todos los emails se perdían en
            # silencio -- incluidas las alertas al propio dueño.
            logger.exception("Excepción enviando email de %s", motivo)
            return
        if respuesta.status_code < 300:
            return
        if intento == 1 and (respuesta.status_code == 429 or respuesta.status_code >= 500):
            time.sleep(_ESPERA_REINTENTO_EMAIL_S)
            continue
        logger.error("Error enviando email de %s (%s): %s", motivo, respuesta.status_code, respuesta.text[:300])
        return


def _url_logo():
    # El mismo icono que el favicon/la marca de la barra de navegación
    # (frontend/assets/favicon-192.png), servido por el propio frontend.
    # Se usa el PNG (no el SVG del favicon) porque Outlook de escritorio no
    # renderiza SVG en <img>, y el PNG sí funciona en todos los clientes.
    frontend_url = os.getenv("FRONTEND_URL", "http://localhost:8080")
    return f"{frontend_url}/assets/favicon-192.png"


def _boton(texto, url):
    # Mismo estilo que .age-btn-primary en theme.css (fondo naranja, texto
    # marino, esquinas de 10px, negrita) -- en tabla en vez de en el propio
    # <a>, porque Outlook de escritorio (motor Word) ignora border-radius en
    # elementos inline y así al menos el fondo sí queda como un botón.
    return f"""
    <table role="presentation" cellpadding="0" cellspacing="0" border="0" style="margin: 26px 0 6px;">
      <tr>
        <td style="background:{_COLOR_PRIMARY}; border-radius:10px;">
          <a href="{url}"
             style="display:inline-block; padding:13px 26px; font-family:Arial,Helvetica,sans-serif;
                    font-size:15px; font-weight:700; color:{_COLOR_NAVY}; text-decoration:none;">
            {texto}
          </a>
        </td>
      </tr>
    </table>
    """


def _aviso(texto):
    """Línea secundaria en gris, más pequeña -- para las notas de "si no has
    sido tú, ignora este correo" y similares."""
    return f"""
      <p style="margin: 20px 0 0; font-size: 13px; line-height: 1.6; color: {_COLOR_INK_SOFT};">
        {texto}
      </p>
    """


def _plantilla_html(titulo, cuerpo_html, *, emoji=""):
    """Envoltorio común de marca para los seis correos: cabecera marino con
    el logo y el nombre, tarjeta blanca con el contenido, pie de página.
    Maquetado con tablas y estilos inline (en vez de CSS en <style> o
    flexbox/grid) porque es lo único que se renderiza de forma fiable en
    todos los clientes de correo, incluido Outlook de escritorio."""
    logo = _url_logo()
    titulo_completo = f"{emoji} {titulo}" if emoji else titulo
    return f"""<!DOCTYPE html>
<html lang="es">
  <head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"></head>
  <body style="margin:0; padding:0; background:{_COLOR_BG};">
    <table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="background:{_COLOR_BG};">
      <tr>
        <td align="center" style="padding: 32px 16px;">
          <table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="max-width:560px; font-family: Arial, Helvetica, sans-serif;">
            <tr>
              <td style="background:{_COLOR_NAVY}; border-radius:20px 20px 0 0; padding:22px 32px; text-align:center;">
                <img src="{logo}" width="36" height="36" alt="" style="display:inline-block; vertical-align:middle; border-radius:8px;">
                <span style="display:inline-block; vertical-align:middle; margin-left:10px; color:#ffffff; font-size:17px; font-weight:700;">Domina tu Opo</span>
              </td>
            </tr>
            <tr>
              <td style="background:#ffffff; padding:36px 32px; border-radius:0 0 20px 20px; box-shadow: 0 6px 20px rgba(20,24,34,0.06);">
                <h1 style="margin:0 0 16px; color:{_COLOR_NAVY}; font-size:21px; font-weight:800; line-height:1.3;">{titulo_completo}</h1>
                <div style="color:{_COLOR_INK}; font-size:15px; line-height:1.65;">
                  {cuerpo_html}
                </div>
              </td>
            </tr>
            <tr>
              <td style="text-align:center; padding:20px 12px; color:#9aa0ac; font-size:12px; font-family: Arial, Helvetica, sans-serif;">
                Domina tu Opo &middot; dominatuopo.com
              </td>
            </tr>
          </table>
        </td>
      </tr>
    </table>
  </body>
</html>"""


def enviar_email_bienvenida(destinatario, nombre=""):
    """Correo único al crear la cuenta (ver inicializar_estadisticas_usuario
    en registro_progreso_usuario.py). No hay ninguna prueba gratuita activa
    todavía en este momento -- cada oposición arranca la suya solo al
    activarse explícitamente (ver activar_oposicion_usuario), así que el
    texto invita a elegir oposición como primer paso en vez de dar por
    hecho que la prueba ya ha empezado a contar. Quien no complete ese
    paso recibe además el recordatorio de enviar_email_activar_oposicion
    desde el cron de blueprints/tareas_programadas.py."""
    frontend_url = os.getenv("FRONTEND_URL", "http://localhost:8080")
    saludo = f"Hola{f' {escape(nombre)}' if nombre else ''}"

    template_id = os.getenv("BREVO_TEMPLATE_BIENVENIDA")
    if template_id:
        _enviar(destinatario, "bienvenida", template_id=template_id, datos={
            "saludo": saludo,
            "frontend_url": frontend_url,
            "dias_prueba": DURACION_PRUEBA_DIAS,
        })
        return

    cuerpo = f"""
      <p style="margin:0;">{saludo}, <strong>¡bienvenido/a a Domina tu Opo!</strong> Nos alegra mucho tenerte aquí.</p>
      <p>Hoy solo te pedimos <strong>una cosa</strong>: tu primer test. Te lleva dos minutos y es la mejor
      forma de ver cómo funciona todo.</p>
      <ol style="margin:0 0 4px; padding-left:20px;">
        <li style="margin-bottom:8px;"><strong>Elige tu oposición.</strong> Al activarla empiezan tus
        <strong>{DURACION_PRUEBA_DIAS} días de acceso Premium gratis</strong>, sin tarjeta.</li>
        <li style="margin-bottom:8px;"><strong>Haz tu primer test:</strong> 10 preguntas de exámenes oficiales, sin cronómetro.
        Al terminar te decimos qué temas repasar.</li>
      </ol>
      <p>Después tendrás tiempo de sobra para probar Tu Tutor o subir tus propios PDF.</p>
      {_boton("Elegir mi oposición y hacer mi primer test", f"{frontend_url}/zona-opositor/")}
      {_aviso("Si no has creado tú esta cuenta, puedes ignorar este correo.")}
    """
    html = _plantilla_html("¡Bienvenido/a a Domina tu Opo!", cuerpo, emoji="🎉")
    _enviar(destinatario, "bienvenida", asunto="Bienvenido/a a Domina tu Opo", html=html)


def enviar_email_recuperar_contrasena(destinatario, enlace, nombre=""):
    """Correo con el enlace de restablecimiento de contraseña (el enlace lo
    genera Firebase Admin; ver blueprints/auth_publico.py). El enlace ya
    caduca solo (lo controla Firebase), así que aquí no hay que gestionar
    expiración."""
    saludo = f"Hola{f' {escape(nombre)}' if nombre else ''}"

    template_id = os.getenv("BREVO_TEMPLATE_RESET_PASSWORD")
    if template_id:
        _enviar(destinatario, "recuperar contraseña", template_id=template_id, datos={
            "saludo": saludo,
            "enlace": enlace,
        })
        return

    cuerpo = f"""
      <p style="margin:0;">{saludo}, hemos recibido una solicitud para restablecer la contraseña de tu cuenta.</p>
      {_boton("Restablecer mi contraseña", enlace)}
      {_aviso("Si no has pedido tú este cambio, puedes ignorar este correo: tu contraseña seguirá siendo la misma. "
              "Por seguridad, este enlace caduca pasado un tiempo.")}
    """
    html = _plantilla_html("Restablece tu contraseña", cuerpo, emoji="🔑")
    _enviar(destinatario, "recuperar contraseña", asunto="Restablece tu contraseña de Domina tu Opo", html=html)


def enviar_email_verificacion(destinatario, enlace, nombre=""):
    """Correo con el enlace para verificar la dirección de correo (el enlace
    lo genera Firebase Admin; ver blueprints/auth_publico.py). Antes lo
    mandaba Firebase directamente desde el cliente con sendEmailVerification:
    llegaba en inglés, sin marca y desde noreply@<proyecto>.firebaseapp.com,
    un remitente que varios proveedores de correo (Gmail incluido) acaban
    marcando como spam."""
    saludo = f"Hola{f' {escape(nombre)}' if nombre else ''}"

    template_id = os.getenv("BREVO_TEMPLATE_VERIFICACION")
    if template_id:
        _enviar(destinatario, "verificación de correo", template_id=template_id, datos={
            "saludo": saludo,
            "enlace": enlace,
        })
        return

    cuerpo = f"""
      <p style="margin:0;">{saludo}, confirma tu dirección de correo para terminar de activar tu cuenta.</p>
      {_boton("Verificar mi correo", enlace)}
      {_aviso("Si no has creado tú esta cuenta, puedes ignorar este correo.")}
    """
    html = _plantilla_html("Verifica tu correo electrónico", cuerpo, emoji="✅")
    _enviar(destinatario, "verificación de correo", asunto="Verifica tu correo en Domina tu Opo", html=html)


def enviar_email_password_cambiada(destinatario, nombre=""):
    """Confirmación de que la contraseña se ha cambiado con éxito desde Mi
    cuenta (ver frontend/mi-cuenta/datos-personales/script.js, que llama a
    /aviso-contrasena-cambiada justo después de que
    auth.cambiarContrasena() confirme el cambio en el propio cliente de
    Firebase). No cubre el cambio hecho desde el enlace de
    /recuperar-contrasena: ese lo completa Firebase en una página fuera de
    esta app (handle_code_in_app=False, ver blueprints/auth_publico.py), sin
    que el backend llegue a enterarse del evento."""
    template_id = os.getenv("BREVO_TEMPLATE_PASSWORD_CAMBIADA")
    saludo = f"Hola{f' {escape(nombre)}' if nombre else ''}"

    if template_id:
        _enviar(destinatario, "contraseña cambiada", template_id=template_id, datos={"saludo": saludo})
        return

    cuerpo = f"""
      <p style="margin:0;">{saludo}, te confirmamos que la contraseña de tu cuenta se ha cambiado correctamente.</p>
      {_aviso("Si no has sido tú, cambia tu contraseña de nuevo cuanto antes y contacta con nosotros respondiendo a este correo.")}
    """
    html = _plantilla_html("Tu contraseña ha sido actualizada", cuerpo, emoji="🔒")
    _enviar(destinatario, "contraseña cambiada", asunto="Tu contraseña ha sido actualizada", html=html)


_NOMBRE_PLAN = {"basico": "Básico", "premium": "Premium"}


_MESES = ("enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto", "septiembre", "octubre",
          "noviembre", "diciembre")


def formatear_importe(centimos, moneda="eur"):
    """4999 -> '49,99 €' (coma decimal y símbolo detrás, como se escribe en España). None si no hay importe."""
    if centimos is None:
        return None
    simbolo = "€" if (moneda or "eur").lower() == "eur" else (moneda or "").upper()
    return f"{centimos / 100:,.2f}".replace(",", "_").replace(".", ",").replace("_", ".") + f" {simbolo}"


def formatear_fecha_larga(marca_tiempo):
    """Marca de tiempo UNIX (UTC) -> '19 de enero de 2027'. None si no hay fecha."""
    if not marca_tiempo:
        return None
    from datetime import datetime, timezone
    d = datetime.fromtimestamp(marca_tiempo, tz=timezone.utc)
    return f"{d.day} de {_MESES[d.month - 1]} de {d.year}"


_INCLUYE_PLAN = {
    "basico": [
        "Test Oficial con preguntas de exámenes reales (hasta 50 al día)",
        "Test Personalizado con IA (hasta 50 al día y 400 al mes)",
        "Análisis de rendimiento con IA (hasta 20 usos al mes)",
        "Estadísticas de tu progreso",
    ],
    "premium": [
        "Todo lo del plan Básico, ilimitado",
        "Herramientas sobre tus propios PDF: resumen, esquema, tarjetas y test (hasta 20 documentos al mes) y chat con tus PDF",
        "Tu Tutor: resuelve tus dudas del temario por chat, en cualquier momento",
    ],
}


def enviar_email_pago_confirmado(destinatario, oposicion_nombre, plan, nombre="", *, importe=None, primer_pago=None,
                                 proximo_cobro=None, recibo_url=None):
    """Confirmación de que un pago/alta de suscripción se ha completado (ver
    checkout.session.completed en blueprints/pagos.py) -- cubre tanto un
    alta nueva como un cambio de plan para una oposición ya activa (ambos
    pasan por un Checkout nuevo, ver el comentario sobre sub_anterior_id en
    ese mismo webhook).

    Además de dar las gracias, recoge la información de la suscripción recurrente:
    importe mensual (IVA incluido), primer pago si fue distinto (descuento), fecha del próximo
    cobro y cómo cancelar. `importe` y `primer_pago` ya vienen formateados («4,99 €»);
    `proximo_cobro` como fecha legible («19 de enero de 2027»). `recibo_url` es el enlace al recibo/factura
    alojado por Stripe (hosted_invoice_url): así el cliente tiene su justificante aunque Stripe no envíe
    sus propios recibos por correo. Si alguno falta, esa fila o botón se omite."""
    frontend_url = os.getenv("FRONTEND_URL", "http://localhost:8080")
    primer_nombre = escape(nombre.split()[0]) if nombre else ""
    saludo = f"Hola{f' {primer_nombre}' if primer_nombre else ''}"
    plan_nombre = _NOMBRE_PLAN.get(plan, plan)
    solo_primer_pago = bool(primer_pago and primer_pago != importe)

    template_id = os.getenv("BREVO_TEMPLATE_PAGO_CONFIRMADO")
    if template_id:
        _enviar(destinatario, "suscripción confirmada", template_id=template_id, datos={
            "saludo": saludo,
            "oposicion_nombre": oposicion_nombre,
            "plan_nombre": plan_nombre,
            "frontend_url": frontend_url,
            "importe": importe or "",
            "primer_pago": primer_pago or "",
            "proximo_cobro": proximo_cobro or "",
            "recibo_url": recibo_url or "",
        })
        return

    def fila(etiqueta, valor):
        return (f'<tr><td style="padding:8px 0; color:{_COLOR_INK_SOFT}; width:42%; vertical-align:top;">{etiqueta}</td>'
                f'<td style="padding:8px 0; font-weight:700; color:{_COLOR_NAVY};">{valor}</td></tr>')

    filas = [fila("Oposición", escape(oposicion_nombre)), fila("Plan", plan_nombre)]
    if importe:
        filas.append(fila("Importe", f"{importe} al mes (IVA incluido)"))
    if solo_primer_pago:
        filas.append(fila("Primer pago", f"{primer_pago} (con tu descuento)"))
    filas.append(fila("Renovación", "Automática, cada mes"))
    if proximo_cobro:
        filas.append(fila("Próximo cobro", proximo_cobro))
    filas.append(fila("Forma de pago", "La tarjeta con la que has pagado"))
    resumen = (f'<table role="presentation" width="100%" cellpadding="0" cellspacing="0" '
               f'style="margin:18px 0; border-top:1px solid #e6e8ee; border-bottom:1px solid #e6e8ee; font-size:14px;">'
               f'{"".join(filas)}</table>')

    incluye = "".join(f'<li style="margin:4px 0;">{item}</li>' for item in _INCLUYE_PLAN.get(plan, []))
    bloque_incluye = (f'<p style="margin:18px 0 6px;"><strong>Lo que incluye tu plan {plan_nombre}:</strong></p>'
                      f'<ul style="margin:0; padding-left:20px;">{incluye}</ul>') if incluye else ""

    bloque_recibo = (f'<p style="margin:14px 0 0;">🧾 <strong>Tu recibo de pago</strong> está disponible en '
                     f'<a href="{escape(recibo_url, quote=True)}" style="color:{_COLOR_NAVY};">este enlace</a> '
                     f'(puedes guardarlo o descargarlo en PDF).</p>') if recibo_url else ""

    texto_cobro = (f"El día <strong>{proximo_cobro}</strong> se te cobrará la cuota del mes siguiente"
                   f"{f' ({importe}, IVA incluido)' if importe else ''}, y lo mismo cada mes en esa misma fecha, "
                   "hasta que canceles. ") if proximo_cobro else (
                   "La cuota se cobrará cada mes en la misma fecha, hasta que canceles. ")

    cuerpo = f"""
      <p style="margin:0;">{saludo}: <strong>muchas gracias por confiar en nosotros.</strong> Que prepares
      <strong>{escape(oposicion_nombre)}</strong> con Domina tu Opo nos hace mucha ilusión, y nos
      tomamos en serio ayudarte a llegar lejos.</p>
      <p>Opositar es una carrera de fondo, y lo que marca la diferencia no es estudiar mucho un día, sino
      <strong>estudiar un poco todos los días</strong>. Desde hoy tienes todo preparado para que cada rato
      cuente: practica con exámenes reales, repasa tus fallos y mide tu progreso semana a semana. Tú pones las ganas;
      nosotros, las herramientas. ¡Mucho ánimo, vas por buen camino! 💪</p>
      <p style="margin:20px 0 0;"><strong>Resumen de tu suscripción</strong></p>
      {resumen}
      {bloque_incluye}
      {_boton("Empezar a estudiar", f"{frontend_url}/mi-cuenta/")}
      {bloque_recibo}
      <p style="margin:22px 0 6px;"><strong>Cómo se cobra y cómo cancelar</strong></p>
      <p style="margin:0;">{texto_cobro}Puedes <strong>cancelar cuando quieras</strong> desde
      <a href="{frontend_url}/mi-cuenta/" style="color:{_COLOR_NAVY};">Mi cuenta</a>, sin llamar ni escribir a nadie:
      seguirás con acceso hasta el final del periodo que ya has pagado y no se te cobrará de nuevo. Todos los
      importes incluyen IVA. Tienes los detalles en nuestros
      <a href="{frontend_url}/terminos/" style="color:{_COLOR_NAVY};">Términos de uso</a>.</p>
      {_aviso("¿Alguna duda con tu suscripción o con el pago? Escríbenos desde «Mi cuenta» (apartado de contacto) y te ayudamos.")}
    """
    html = _plantilla_html("¡Gracias por suscribirte!", cuerpo, emoji="🎉")
    _enviar(destinatario, "suscripción confirmada", asunto=f"¡Gracias! Tu suscripción a {oposicion_nombre} está activa", html=html)


_PARRAFO_POR_MOTIVO_BAJA = {
    # Coincide con MOTIVOS_BAJA_VALIDOS de blueprints/pagos.py. Sin ningún
    # motivo reconocido (o sin motivo, para llamadas antiguas) se usa el
    # mensaje de "otro": invitar a que nos cuenten qué ha fallado, sin dar
    # por hecho ningún motivo concreto.
    "aprobado": (
        "¡Enhorabuena por haber llegado hasta aquí! Te deseamos toda la suerte "
        "en tu proceso selectivo -- te lo has ganado."
    ),
    "precio": (
        "Si el precio ha sido el motivo, recuerda que también tenemos el plan "
        "Básico, con tests ilimitados a un precio más ajustado. Puedes cambiarte "
        "a él en cualquier momento antes de que termine tu acceso actual, desde tu cuenta."
    ),
    "no_lo_uso": (
        "Si te ha faltado tiempo más que ganas, tu cuenta y tu progreso seguirán "
        "aquí intactos por si te apetece retomarlo más adelante."
    ),
    "faltan_funciones": (
        "Si te ha faltado alguna función, nos ayuda muchísimo que nos cuentes cuál "
        "respondiendo a este correo -- lo tenemos en cuenta para mejorar."
    ),
    "otro": (
        "Si hay algo que podríamos haber hecho mejor, nos ayuda muchísimo que nos "
        "lo cuentes respondiendo a este correo."
    ),
}


def enviar_email_cancelacion_suscripcion(destinatario, oposicion_nombre, fecha_fin=None, nombre="", motivo=None):
    """Confirmación de que la baja se ha registrado -- se manda al aceptar
    /cancelar-suscripcion, no al webhook de Stripe (que llega días después,
    al final del periodo): el usuario debe saber YA que su baja ha quedado
    programada, con acceso hasta la fecha indicada. `motivo` es el que el
    propio usuario eligió al cancelar (ver MOTIVOS_BAJA_VALIDOS en
    blueprints/pagos.py); adapta el segundo párrafo a ese motivo en vez de
    dar el mismo mensaje genérico a quien aprobó que a quien se va por el precio."""
    frontend_url = os.getenv("FRONTEND_URL", "http://localhost:8080")
    saludo = f"Hola{f' {escape(nombre)}' if nombre else ''}"
    linea_fecha = f" hasta el <strong>{fecha_fin}</strong>" if fecha_fin else ""
    parrafo_motivo = _PARRAFO_POR_MOTIVO_BAJA.get(motivo, _PARRAFO_POR_MOTIVO_BAJA["otro"])

    template_id = os.getenv("BREVO_TEMPLATE_CANCELACION")
    if template_id:
        _enviar(destinatario, "cancelación de suscripción", template_id=template_id, datos={
            "saludo": saludo,
            "oposicion_nombre": oposicion_nombre,
            "fecha_fin": fecha_fin or "",
            "frontend_url": frontend_url,
            "parrafo_motivo": parrafo_motivo,
        })
        return

    cuerpo = f"""
      <p style="margin:0;">{saludo}, confirmamos que hemos programado la baja de tu suscripción a
      <strong>{oposicion_nombre}</strong>.</p>
      <p>Seguirás teniendo acceso completo{linea_fecha}, sin ningún cobro adicional. Después,
      tu cuenta pasará al plan gratuito, pero tu progreso y tus datos se mantienen intactos.</p>
      <p>{parrafo_motivo}</p>
      <p>Si ha sido un error o cambias de opinión, puedes reactivarla en cualquier momento
      antes de esa fecha desde tu cuenta.</p>
      {_boton("Gestionar mi suscripción", f"{frontend_url}/mi-cuenta/")}
    """
    html = _plantilla_html("Tu suscripción se ha cancelado", cuerpo)
    _enviar(destinatario, "cancelación de suscripción", asunto="Confirmación de baja de tu suscripción", html=html)


def enviar_email_suscripcion_finalizada(destinatario, oposicion_nombre, nombre="", motivo=None, oposicion_id=None):
    """La suscripción de pago se ha dado de baja de verdad (customer.subscription.deleted de Stripe): por una
    cancelación inmediata (p. ej. hecha a mano desde el panel de Stripe), por el portal de facturación, por impago
    o porque terminó el periodo de una baja programada. Complementa a enviar_email_cancelacion_suscripcion
    (la baja *programada* desde la web), que no llega en estos casos. `motivo == "impago"` cambia la explicación."""
    frontend_url = os.getenv("FRONTEND_URL", "http://localhost:8080")
    saludo = f"Hola{f' {escape(nombre)}' if nombre else ''}"
    enlace_planes = f"{frontend_url}/planes/" + (f"?oposicion={oposicion_id}" if oposicion_id else "")

    template_id = os.getenv("BREVO_TEMPLATE_SUSCRIPCION_FINALIZADA")
    if template_id:
        _enviar(destinatario, "suscripción finalizada", template_id=template_id, datos={
            "saludo": saludo,
            "oposicion_nombre": oposicion_nombre,
            "motivo": motivo or "",
            "frontend_url": frontend_url,
            "enlace_planes": enlace_planes,
        })
        return

    if motivo == "impago":
        explicacion = ("No hemos podido cobrar la cuota de tu suscripción, así que la hemos dado de baja. "
                       "Si ha sido un problema con la tarjeta, puedes volver a suscribirte cuando quieras.")
    else:
        explicacion = "Tu suscripción de pago a esta oposición ha finalizado y ya no se te cobrará nada más."
    cuerpo = f"""
      <p style="margin:0;">{saludo}, te escribimos para confirmarte que tu suscripción a
      <strong>{escape(oposicion_nombre)}</strong> ha finalizado.</p>
      <p>{explicacion} Tu cuenta pasa al plan gratuito de esa oposición, y tu <strong>progreso, tus
      estadísticas y tus datos se mantienen intactos</strong>.</p>
      <p>Si ha sido un error o quieres volver, puedes suscribirte de nuevo en cualquier momento y recuperarás el
      acceso completo al instante. Y si necesitas algo, escríbenos desde «Mi cuenta» y te ayudamos.</p>
      {_boton("Ver planes", enlace_planes)}
      {_aviso("Gracias por haber confiado en Domina tu Opo. ¡Mucho ánimo con tu preparación!")}
    """
    html = _plantilla_html("Tu suscripción ha finalizado", cuerpo, emoji="👋")
    _enviar(destinatario, "suscripción finalizada", asunto=f"Tu suscripción a {oposicion_nombre} ha finalizado", html=html)


def enviar_email_reactivacion_suscripcion(destinatario, oposicion_nombre, nombre=""):
    """Confirmación de que se ha deshecho una baja programada
    (/reactivar-suscripcion) -- la contrapartida de
    enviar_email_cancelacion_suscripcion: quien cambia de opinión antes de
    que la baja llegue a hacerse efectiva merece la misma confirmación
    explícita que quien se da de baja, no silencio."""
    frontend_url = os.getenv("FRONTEND_URL", "http://localhost:8080")
    saludo = f"Hola{f' {escape(nombre)}' if nombre else ''}"

    template_id = os.getenv("BREVO_TEMPLATE_REACTIVACION")
    if template_id:
        _enviar(destinatario, "reactivación de suscripción", template_id=template_id, datos={
            "saludo": saludo,
            "oposicion_nombre": oposicion_nombre,
            "frontend_url": frontend_url,
        })
        return

    cuerpo = f"""
      <p style="margin:0;">{saludo}, confirmamos que hemos reactivado tu suscripción a
      <strong>{oposicion_nombre}</strong>.</p>
      <p>Se renovará con normalidad al final de tu periodo actual, sin ninguna interrupción
      de tu acceso. Gracias por seguir confiando en nosotros para tu preparación.</p>
      {_boton("Ir a mi cuenta", f"{frontend_url}/mi-cuenta/")}
    """
    html = _plantilla_html("Tu suscripción se ha reactivado", cuerpo, emoji="✅")
    _enviar(destinatario, "reactivación de suscripción", asunto="Tu suscripción sigue activa", html=html)


def enviar_email_pago_fallido(destinatario, oposicion_nombre, nombre=""):
    """Aviso de que Stripe no ha podido cobrar la renovación (webhook
    invoice.payment_failed) -- hasta ahora este evento solo marcaba
    subscription_status="past_due" en Firestore en silencio, sin que el
    usuario se enterase de nada hasta perder el acceso. Stripe reintenta el
    cobro automáticamente varias veces antes de darse por vencido y cancelar
    la suscripción del todo (customer.subscription.deleted), así que aquí
    solo se pide actualizar el método de pago a tiempo, no se anuncia
    ninguna pérdida de acceso inminente."""
    frontend_url = os.getenv("FRONTEND_URL", "http://localhost:8080")
    saludo = f"Hola{f' {escape(nombre)}' if nombre else ''}"

    template_id = os.getenv("BREVO_TEMPLATE_PAGO_FALLIDO")
    if template_id:
        _enviar(destinatario, "pago fallido", template_id=template_id, datos={
            "saludo": saludo,
            "oposicion_nombre": oposicion_nombre,
            "frontend_url": frontend_url,
        })
        return

    cuerpo = f"""
      <p style="margin:0;">{saludo}, no hemos podido cobrar la renovación de tu suscripción a
      <strong>{oposicion_nombre}</strong>.</p>
      <p>Suele deberse a una tarjeta caducada, fondos insuficientes o un banco que ha bloqueado
      el cobro. Vamos a reintentarlo automáticamente en los próximos días, pero para no perder
      el acceso te recomendamos actualizar tu método de pago cuanto antes.</p>
      {_boton("Actualizar método de pago", f"{frontend_url}/mi-cuenta/")}
      {_aviso("Si ya has actualizado tu tarjeta, puedes ignorar este aviso: el próximo cobro se hará con normalidad.")}
    """
    html = _plantilla_html("No hemos podido cobrar tu suscripción", cuerpo, emoji="⚠️")
    _enviar(destinatario, "pago fallido", asunto=f"Problema con el pago de tu suscripción a {oposicion_nombre}", html=html)


def enviar_email_racha_en_riesgo(destinatario, racha_actual, nombre=""):
    """Aviso de que la racha de estudio se rompe hoy si no se hace nada:
    se envía a quien estudió ayer pero todavía no hoy."""
    frontend_url = os.getenv("FRONTEND_URL", "http://localhost:8080")
    saludo = f"Hola{f' {escape(nombre)}' if nombre else ''}"
    racha_dias_texto = f"{racha_actual} día{'s' if racha_actual != 1 else ''}"

    template_id = os.getenv("BREVO_TEMPLATE_RACHA_RIESGO")
    if template_id:
        _enviar(destinatario, "racha en riesgo", template_id=template_id, datos={
            "saludo": saludo,
            "racha_actual": racha_actual,
            "racha_dias_texto": racha_dias_texto,
            "frontend_url": frontend_url,
        })
        return

    cuerpo = f"""
      <p style="margin:0;">{saludo}, todavía no has estudiado hoy. Un test corto basta para mantener viva tu racha.</p>
      {_boton("Hacer un test rápido", f"{frontend_url}/zona-opositor/")}
    """
    html = _plantilla_html(f"Tu racha de {racha_dias_texto} está en juego", cuerpo, emoji="🔥")
    _enviar(destinatario, "racha en riesgo", asunto=f"No pierdas tu racha de {racha_dias_texto}", html=html)


_PRIMEROS_PASOS = {
    # (día desde el registro, ha hecho algún test) -> (título, asunto, emoji, párrafos, texto del botón, ruta del botón)
    (1, False): (
        "Tu primer test te lleva 2 minutos", "Tu primer test te lleva solo 2 minutos", "⏱️",
        ["Ayer te registraste y todavía no has hecho tu primer test. Sabemos que empezar es lo más difícil, "
         "así que lo hemos dejado muy corto: <strong>10 preguntas de exámenes oficiales, sin cronómetro</strong>.",
         "Al terminar verás tu nota, qué has fallado y qué temas conviene repasar primero.",
         "¿Prefieres otra cosa? Desde tu zona puedes crear un test de un tema concreto, preguntarle una duda a "
         "Tu Tutor o subir un PDF tuyo. Tú decides."],
        "Hacer mi primer test", "/test-oficial/?primer=1"),
    (1, True): (
        "Buen comienzo: hoy, 5 minutos más", "Ayer diste el primer paso: hoy, 5 minutos más", "🌱",
        ["Ayer hiciste tu primer test, y eso es lo más difícil de todo. Ahora toca lo que de verdad "
         "marca la diferencia: <strong>estudiar un poco todos los días</strong>.",
         "Hoy te proponemos algo cortito: repasa las preguntas que fallaste y, si te queda tiempo, haz un test pequeño."],
        "Repasar mis fallos", "/preguntas-falladas/"),
    (3, False): (
        "¿Te echamos una mano para empezar?", "¿Te echamos una mano para empezar?", "🤝",
        ["Han pasado unos días y aún no has probado Domina tu Opo. Si no sabías por dónde empezar, "
         "aquí tienes tres formas, de menos a más compromiso:",
         "<strong>1.</strong> Un test de 10 preguntas oficiales (2 minutos).<br>"
         "<strong>2.</strong> Preguntarle a Tu Tutor una duda de un tema.<br>"
         "<strong>3.</strong> Elegir un tema concreto y hacer un test solo de ese tema.",
         "Tu prueba gratuita sigue corriendo: aprovecharla no te cuesta nada."],
        "Empezar ahora", "/zona-opositor/"),
    (3, True): (
        "Tus fallos son tu mejor profesor", "Tus fallos son tu mejor profesor", "🎯",
        ["Llevas unos días con nosotros: ¡bien! Lo que más rinde ahora es <strong>repasar lo que fallas</strong>: "
         "cada pregunta mal respondida es un punto que ya no se te escapará en el examen.",
         "Dedícale 5 minutos hoy a tus preguntas falladas, con su explicación, y mañana notarás la diferencia."],
        "Repasar mis fallos", "/preguntas-falladas/"),
}


def enviar_email_primeros_pasos(destinatario, dia, ha_hecho_test, nombre="", oposicion_nombre=None):
    """Secuencia de los primeros días (día 1 y día 3 desde el registro; el del día 5 es enviar_email_prueba_terminando):
    cada uno con dos variantes según el usuario haya hecho ya algún test o no. Ver
    blueprints/tareas_programadas.py:enviar_recordatorios_primeros_dias."""
    variante = _PRIMEROS_PASOS.get((dia, bool(ha_hecho_test)))
    if not variante:
        raise ValueError(f"Día de primeros pasos no válido: {dia}")
    titulo, asunto, emoji, parrafos, texto_boton, ruta = variante
    frontend_url = os.getenv("FRONTEND_URL", "http://localhost:8080")
    saludo = f"Hola{f' {escape(nombre)}' if nombre else ''}"
    de_oposicion = f" ({escape(oposicion_nombre)})" if oposicion_nombre else ""

    template_id = os.getenv("BREVO_TEMPLATE_PRIMEROS_PASOS")
    if template_id:
        _enviar(destinatario, f"primeros pasos día {dia}", template_id=template_id, datos={
            "saludo": saludo, "dia": dia, "ha_hecho_test": bool(ha_hecho_test), "titulo": titulo,
            "oposicion_nombre": oposicion_nombre or "", "enlace": f"{frontend_url}{ruta}",
            "frontend_url": frontend_url,
        })
        return

    cuerpo = f'<p style="margin:0;">{saludo}{de_oposicion}:</p>' + "".join(f"<p>{p}</p>" for p in parrafos) + \
        _boton(texto_boton, f"{frontend_url}{ruta}") + \
        _aviso("Te escribimos porque te registraste en Domina tu Opo. Si no quieres recibir estos consejos, "
               "puedes responder a este correo y dejaremos de enviártelos.")
    html = _plantilla_html(titulo, cuerpo, emoji=emoji)
    _enviar(destinatario, f"primeros pasos día {dia}", asunto=asunto, html=html)


def enviar_email_prueba_terminando(destinatario, dias_restantes, nombre="", oposicion_nombre=None):
    """Aviso de que quedan pocos días de la prueba gratuita Premium (ver
    planes.py): se envía una única vez, al cruzar los 2 días restantes.

    oposicion_nombre (25/08/2026, bug real de la auditoría): cada oposición
    tiene su propia prueba independiente (ver blueprints/tareas_programadas.py),
    así que sin decir a cuál se refiere el aviso es ambiguo para quien tiene
    varias activadas. Solo se llama a esta función para cuentas que
    realmente se quedarían sin ningún plan de pago (ver
    tareas_programadas.py, que ya filtra con tiene_plan_de_pago_activo), así
    que el texto sigue asumiendo que de verdad se pierde el acceso."""
    frontend_url = os.getenv("FRONTEND_URL", "http://localhost:8080")
    saludo = f"Hola{f' {escape(nombre)}' if nombre else ''}"
    dias_texto = f"{dias_restantes} día{'s' if dias_restantes != 1 else ''}"
    de_oposicion = f" de {escape(oposicion_nombre)}" if oposicion_nombre else ""

    template_id = os.getenv("BREVO_TEMPLATE_PRUEBA_TERMINANDO")
    if template_id:
        _enviar(destinatario, "prueba terminando", template_id=template_id, datos={
            "saludo": saludo,
            "dias_restantes": dias_restantes,
            "dias_texto": dias_texto,
            "frontend_url": frontend_url,
            "oposicion_nombre": oposicion_nombre or "",
        })
        return

    cuerpo = f"""
      <p style="margin:0;">{saludo}, tu prueba gratuita de Premium{de_oposicion} termina en <strong>{dias_texto}</strong>.</p>
      <p>Cuando termine, si no eliges un plan, perderás el acceso a las herramientas de PDF, a Tu Tutor
      y a los tests ya generados que sean de Premium. Elige ahora Básico o Premium para no perder nada.</p>
      {_boton("Ver planes", f"{frontend_url}/planes/")}
    """
    html = _plantilla_html(f"Tu prueba termina en {dias_texto}", cuerpo, emoji="⏳")
    _enviar(destinatario, "prueba terminando", asunto=f"Tu prueba gratuita termina en {dias_texto}", html=html)


def enviar_email_prueba_terminada(destinatario, nombre="", oposicion_nombre=None):
    """Aviso de que la prueba gratuita Premium ya ha terminado sin que el
    usuario haya contratado ningún plan: se envía el primer día tras
    expirar (ver blueprints/tareas_programadas.py).

    oposicion_nombre: mismo motivo que en enviar_email_prueba_terminando de
    arriba. Solo se llama a esta función para cuentas sin ningún plan de
    pago activo en NINGUNA oposición (tareas_programadas.py ya filtra con
    tiene_plan_de_pago_activo), así que "tu cuenta ha quedado bloqueada"
    sigue siendo cierto -- antes se llamaba también para cuentas que sí
    seguían teniendo acceso completo por otra oposición ya contratada."""
    frontend_url = os.getenv("FRONTEND_URL", "http://localhost:8080")
    saludo = f"Hola{f' {escape(nombre)}' if nombre else ''}"
    de_oposicion = f" de {escape(oposicion_nombre)}" if oposicion_nombre else ""

    template_id = os.getenv("BREVO_TEMPLATE_PRUEBA_TERMINADA")
    if template_id:
        _enviar(destinatario, "prueba terminada", template_id=template_id, datos={
            "saludo": saludo,
            "frontend_url": frontend_url,
            "oposicion_nombre": oposicion_nombre or "",
        })
        return

    cuerpo = f"""
      <p style="margin:0;">{saludo}, tu prueba gratuita de Premium{de_oposicion} ha terminado.</p>
      <p>Tu cuenta ha quedado bloqueada hasta que elijas un plan: tus datos y los tests que ya hiciste
      siguen a salvo y los recuperas en cuanto te suscribas a Básico o Premium.</p>
      {_boton("Elegir un plan", f"{frontend_url}/planes/")}
    """
    html = _plantilla_html("Tu prueba gratuita ha terminado", cuerpo, emoji="🔒")
    _enviar(destinatario, "prueba terminada", asunto="Tu prueba gratuita en Domina tu Opo ha terminado", html=html)


def enviar_email_reengagement(destinatario, dias_inactivo, nombre=""):
    """Aviso para quien lleva varios días sin actividad y ya perdió la
    racha, para intentar que retome la preparación."""
    frontend_url = os.getenv("FRONTEND_URL", "http://localhost:8080")
    saludo = f"Hola{f' {escape(nombre)}' if nombre else ''}"

    template_id = os.getenv("BREVO_TEMPLATE_REENGAGEMENT")
    if template_id:
        _enviar(destinatario, "reengagement", template_id=template_id, datos={
            "saludo": saludo,
            "dias_inactivo": dias_inactivo,
            "frontend_url": frontend_url,
        })
        return

    cuerpo = f"""
      <p style="margin:0;">{saludo}, tu preparación te está esperando. Retómalo con un test corto o repasa tus temas flojos en las estadísticas.</p>
      {_boton("Volver a estudiar", f"{frontend_url}/zona-opositor/")}
    """
    html = _plantilla_html(f"Llevas {dias_inactivo} días sin estudiar", cuerpo, emoji="📚")
    _enviar(destinatario, "reengagement", asunto="Retoma tu preparación de la oposición", html=html)


def enviar_email_activar_oposicion(destinatario, nombre=""):
    """Aviso para quien se registró pero nunca llegó a activar ninguna
    oposición: sin ese paso la cuenta no tiene ninguna herramienta
    disponible y la prueba gratuita ni siquiera ha arrancado a contar (ver
    activar_oposicion_usuario en registro_progreso_usuario.py) -- a
    diferencia del correo de bienvenida, que se manda una sola vez al
    crear la cuenta, este se manda desde un cron (ver
    blueprints/tareas_programadas.py) al cruzar cada umbral de días desde
    el registro sin ninguna oposición activada."""
    frontend_url = os.getenv("FRONTEND_URL", "http://localhost:8080")
    saludo = f"Hola{f' {escape(nombre)}' if nombre else ''}"

    template_id = os.getenv("BREVO_TEMPLATE_ACTIVAR_OPOSICION")
    if template_id:
        _enviar(destinatario, "activar oposición", template_id=template_id, datos={
            "saludo": saludo,
            "frontend_url": frontend_url,
            "dias_prueba": DURACION_PRUEBA_DIAS,
        })
        return

    cuerpo = f"""
      <p style="margin:0;">{saludo}, vimos que creaste tu cuenta en Domina tu Opo pero todavía no
      elegiste tu oposición -- y sin ese paso tu prueba gratuita ni siquiera ha empezado a contar.</p>
      <p>Elegirla lleva 30 segundos y te da <strong>{DURACION_PRUEBA_DIAS} días de acceso Premium
      gratis, sin tarjeta</strong>:</p>
      <ul style="margin:0 0 4px; padding-left:20px;">
        <li style="margin-bottom:8px;">Tests ilimitados del temario oficial, con corrección al instante.</li>
        <li style="margin-bottom:8px;">Tu Tutor IA, para resolver cualquier duda como un profesor particular.</li>
        <li>Resúmenes, esquemas, tarjetas y tests generados a partir de tus propios PDF.</li>
      </ul>
      {_boton("Elegir mi oposición y empezar gratis", f"{frontend_url}/zona-opositor/")}
      {_aviso("Si ya has elegido tu oposición o prefieres no recibir este aviso, puedes ignorarlo.")}
    """
    html = _plantilla_html("Tu prueba gratuita todavía no ha empezado", cuerpo, emoji="🚀")
    _enviar(destinatario, "activar oposición", asunto="Tu preparación te espera: empieza gratis hoy", html=html)


def enviar_email_confirmar_avisos(destinatario, enlace):
    """Correo de doble confirmación de «Avísame de la convocatoria»: sin
    pulsar el botón no se envía ningún aviso. Transaccional (lo ha pedido la
    propia persona), sin promoción."""
    cuerpo = f"""
      <p style="margin:0;">Alguien (esperamos que tú) ha pedido en dominatuopo.com que te avisemos por
      correo cuando salgan convocatorias, listas de admitidos o fechas de examen de las oposiciones del
      Estado que eligió.</p>
      <p>Para empezar a recibir los avisos, confirma que este correo es tuyo:</p>
      {_boton("Confirmar mi correo", enlace)}
      {_aviso("El enlace caduca en 48 horas. Si no has sido tú, ignora este correo: no recibirás nada y borraremos la solicitud en pocos días. Responsable: Borja Pérez (Domina tu Opo). Más información en nuestra Política de Privacidad.")}
    """
    html = _plantilla_html("Confirma tu correo para recibir los avisos", cuerpo, emoji="📬")
    _enviar(destinatario, "confirmación de avisos", asunto="Confirma tu correo para recibir los avisos de convocatoria", html=html)


def enviar_email_aviso_oficial(destinatario, titulo, tipo_legible, url_boe, url_inap, oposicion_nombre, nombre="",
                               enlace_baja="", cabeceras=None):
    """Aviso de que se ha publicado algo oficial relevante (convocatoria,
    lista de admitidos, fecha de examen...) para una oposición concreta --
    ver vigilancia_boe.py + publicacion_estatica_boe.py. Se manda solo a
    quien ya tiene esa oposición entre sus suscripciones o su actividad."""
    saludo = f"Hola{f' {escape(nombre)}' if nombre else ''}"

    template_id = os.getenv("BREVO_TEMPLATE_AVISO_OFICIAL")
    if template_id:
        _enviar(destinatario, "aviso oficial", template_id=template_id, datos={
            "saludo": saludo,
            "titulo": titulo,
            "tipo_legible": tipo_legible,
            "url_boe": url_boe,
            "url_inap": url_inap,
            "oposicion_nombre": oposicion_nombre,
            "enlace_baja": enlace_baja,
        }, cabeceras=cabeceras)
        return

    # Sin URL no hay botón que valga -- un href="" solo parece un botón
    # roto ("no deja pinchar en nada"), así que mejor no mostrarlo.
    boton_resolucion = _boton("Ver la resolución oficial", url_boe) if url_boe else ""
    # Solo para quien pidió los avisos sin tener cuenta (suscriptores_avisos.py):
    # explica por qué le escribimos y cómo darse de baja (LSSI art. 22).
    pie_baja = _aviso(
        f'Recibes este correo porque pediste avisos de convocatoria en dominatuopo.com. '
        f'<a href="{enlace_baja}" style="color:{_COLOR_INK_SOFT};">Darme de baja</a>.'
    ) if enlace_baja else ""
    enlace_inap = (
        f'<p style="margin:14px 0 0; font-size:13.5px;"><a href="{url_inap}" style="color:{_COLOR_INK_SOFT};">{"Ver también en INAP →" if "inap.es" in url_inap else "Ver la publicación oficial →"}</a></p>'
        if url_inap else ""
    )
    cuerpo = f"""
      <p style="margin:0;">{saludo}, se ha publicado una novedad oficial para tu oposición
      (<strong>{oposicion_nombre}</strong>):</p>
      <p><strong>{tipo_legible}:</strong> {titulo}</p>
      {boton_resolucion}
      {enlace_inap}
      {pie_baja}
    """
    html = _plantilla_html(f"{tipo_legible}: {oposicion_nombre}", cuerpo, emoji="📢")
    _enviar(destinatario, "aviso oficial", asunto=f"{tipo_legible} publicada para {oposicion_nombre}", html=html, cabeceras=cabeceras)


# ---------------------------------------------------------------------------
# Reportes de preguntas (blueprints/test_ia.py::reportar_pregunta para el
# alta, blueprints/admin.py::reportes_actualizar para la revisión): tres
# correos al usuario que reportó -- recibido, revisado y corregido, revisado
# y sin cambios. Transaccionales: sin baja.
# ---------------------------------------------------------------------------
_RESUMEN_CAMPO_CAMBIADO = {
    "enunciado": "Enunciado reformulado.",
    "explicacion": "Explicación actualizada.",
}


def _resumen_cambio(cambio):
    """Frase legible para un cambio guardado por preguntas_editar en
    reporte["correccion"]["cambios"] ({campo, antes, despues}); campo es
    "enunciado", "opcion_A".."opcion_D", "respuesta_correcta" o
    "explicacion"."""
    campo = cambio.get("campo", "")
    if campo == "respuesta_correcta":
        return f"Respuesta correcta: de {cambio.get('antes') or '?'} a {cambio.get('despues') or '?'}."
    if campo.startswith("opcion_"):
        return f"Opción {campo[-1]} corregida."
    return _RESUMEN_CAMPO_CAMBIADO.get(campo, "Contenido de la pregunta actualizado.")


def _bloque_pregunta_html(pregunta):
    """Tarjeta gris con la pregunta tal y como está ahora: enunciado, las
    cuatro opciones con la correcta resaltada y la explicación. Tolera una
    pregunta mínima (solo enunciado, p. ej. una generada por IA que no está
    en el banco oficial): entonces solo se cita el enunciado."""
    opciones = pregunta.get("opciones") or {}
    correcta = (pregunta.get("respuesta_correcta") or "").upper()
    filas = ""
    for letra in ("A", "B", "C", "D"):
        texto = opciones.get(letra)
        if not texto:
            continue
        es_correcta = letra == correcta
        estilo = "color:#1e7e34; font-weight:700;" if es_correcta else f"color:{_COLOR_INK};"
        marca = " ✓" if es_correcta else ""
        filas += f'<p style="margin:6px 0; {estilo}">{letra}) {escape(str(texto))}{marca}</p>'
    explicacion = (pregunta.get("explicacion") or "").strip()
    bloque_explicacion = (
        f'<p style="margin:12px 0 0; font-size:13.5px; color:{_COLOR_INK_SOFT}; white-space:pre-wrap;">'
        f"<strong>Explicación:</strong> {escape(explicacion)}</p>"
        if explicacion else ""
    )
    return f"""
      <div style="margin:16px 0; padding:14px 16px; background:{_COLOR_BG}; border-radius:10px;">
        <p style="margin:0 0 10px; font-weight:700;">{escape(pregunta.get("pregunta") or "")}</p>
        {filas}
        {bloque_explicacion}
      </div>
    """


def _bloque_nota_html(nota):
    """Mensaje personal opcional del administrador al marcar el reporte
    como revisado; vacío si no se escribió ninguno."""
    nota = (nota or "").strip()
    if not nota:
        return ""
    return f"""
      <div style="margin:16px 0; padding:12px 16px; border-left:4px solid {_COLOR_PRIMARY};">
        <p style="margin:0 0 4px; font-size:13px; font-weight:700; color:{_COLOR_INK_SOFT};">Mensaje del equipo</p>
        <p style="margin:0; white-space:pre-wrap;">{escape(nota)}</p>
      </div>
    """


def enviar_email_pregunta_reportada(destinatario, pregunta_texto, motivo, nombre=""):
    """Confirmación inmediata de que el reporte de una pregunta se ha
    recibido (ver blueprints/test_ia.py::reportar_pregunta) -- sin ella, el
    usuario no sabía si su aviso había llegado a alguna parte."""
    saludo = f"Hola{f' {escape(nombre)}' if nombre else ''}"
    pregunta_texto = (pregunta_texto or "")[:400]

    template_id = os.getenv("BREVO_TEMPLATE_PREGUNTA_REPORTADA")
    if template_id:
        _enviar(destinatario, "pregunta reportada", template_id=template_id, datos={
            "saludo": saludo,
            "pregunta_texto": pregunta_texto,
            "motivo": motivo or "",
        })
        return

    cuerpo = f"""
      <p style="margin:0;">{saludo}, gracias por avisarnos. Hemos recibido tu reporte sobre la siguiente
      pregunta y la vamos a revisar con atención:</p>
      <div style="margin:16px 0; padding:14px 16px; background:{_COLOR_BG}; border-radius:10px;">
        <p style="margin:0; font-weight:700;">{escape(pregunta_texto)}</p>
      </div>
      <p style="margin:0 0 6px; font-size:13px; font-weight:700; color:{_COLOR_INK_SOFT};">Tu comentario</p>
      <p style="margin:0; white-space:pre-wrap;">{escape(motivo or "")}</p>
      <p>Cuando terminemos la revisión te escribiremos de nuevo con el resultado.</p>
      {_aviso("No hace falta que respondas a este correo.")}
    """
    html = _plantilla_html("Hemos recibido tu reporte", cuerpo, emoji="📝")
    _enviar(destinatario, "pregunta reportada", asunto="Hemos recibido tu reporte de una pregunta", html=html)


def enviar_email_pregunta_corregida(destinatario, pregunta, cambios, nombre="", nota=""):
    """Resultado de la revisión cuando la pregunta SÍ tenía un error y se ha
    corregido: resumen de lo que ha cambiado y la pregunta completa ya
    corregida (ver blueprints/admin.py::reportes_actualizar, que decide el
    resultado según el reporte tenga o no una `correccion`)."""
    saludo = f"Hola{f' {escape(nombre)}' if nombre else ''}"
    resumen = [_resumen_cambio(c) for c in (cambios or [])] or ["Contenido de la pregunta actualizado."]

    template_id = os.getenv("BREVO_TEMPLATE_PREGUNTA_CORREGIDA")
    if template_id:
        opciones = pregunta.get("opciones") or {}
        _enviar(destinatario, "pregunta corregida", template_id=template_id, datos={
            "saludo": saludo,
            "resumen_cambios": " ".join(resumen),
            "pregunta": pregunta.get("pregunta") or "",
            "opcion_a": opciones.get("A", ""), "opcion_b": opciones.get("B", ""),
            "opcion_c": opciones.get("C", ""), "opcion_d": opciones.get("D", ""),
            "respuesta_correcta": pregunta.get("respuesta_correcta") or "",
            "explicacion": pregunta.get("explicacion") or "",
            "nota": nota or "",
        })
        return

    lista = "".join(f'<li style="margin-bottom:6px;">{escape(r)}</li>' for r in resumen)
    cuerpo = f"""
      <p style="margin:0;">{saludo}, hemos revisado la pregunta que nos reportaste y tenías razón:
      <strong>contenía un error y ya está corregida</strong>. Gracias por ayudarnos a mejorar.</p>
      <p style="margin:16px 0 8px; font-weight:700;">Qué hemos cambiado</p>
      <ul style="margin:0; padding-left:20px;">{lista}</ul>
      <p style="margin:16px 0 0; font-weight:700;">La pregunta, ya corregida</p>
      {_bloque_pregunta_html(pregunta)}
      {_bloque_nota_html(nota)}
    """
    html = _plantilla_html("Hemos corregido la pregunta que reportaste", cuerpo, emoji="✅")
    _enviar(destinatario, "pregunta corregida", asunto="Hemos corregido la pregunta que reportaste", html=html)


def enviar_email_pregunta_sin_cambios(destinatario, pregunta, nombre="", nota=""):
    """Resultado de la revisión cuando la pregunta estaba bien formulada.
    `pregunta` puede ser mínima (solo "pregunta") si no está en el banco
    oficial, p. ej. una generada por IA: entonces solo se cita el enunciado."""
    saludo = f"Hola{f' {escape(nombre)}' if nombre else ''}"

    template_id = os.getenv("BREVO_TEMPLATE_PREGUNTA_SIN_CAMBIOS")
    if template_id:
        opciones = pregunta.get("opciones") or {}
        _enviar(destinatario, "pregunta sin cambios", template_id=template_id, datos={
            "saludo": saludo,
            "pregunta": pregunta.get("pregunta") or "",
            "opcion_a": opciones.get("A", ""), "opcion_b": opciones.get("B", ""),
            "opcion_c": opciones.get("C", ""), "opcion_d": opciones.get("D", ""),
            "respuesta_correcta": pregunta.get("respuesta_correcta") or "",
            "explicacion": pregunta.get("explicacion") or "",
            "nota": nota or "",
        })
        return

    cuerpo = f"""
      <p style="margin:0;">{saludo}, hemos revisado con detalle la pregunta que nos reportaste. Tras la
      revisión y el análisis, concluimos que <strong>está correctamente formulada</strong> y no
      requiere ninguna modificación.</p>
      {_bloque_pregunta_html(pregunta)}
      {_bloque_nota_html(nota)}
      <p>Gracias por tomarte el tiempo de avisarnos: cada reporte nos ayuda a mantener el contenido
      fiable. Si después de leerla sigues pensando que hay un error, responde a este correo
      explicándonos tu razonamiento y la volveremos a revisar.</p>
    """
    html = _plantilla_html("Hemos revisado la pregunta que reportaste", cuerpo, emoji="🔎")
    _enviar(destinatario, "pregunta sin cambios", asunto="Hemos revisado la pregunta que reportaste", html=html)


def enviar_email_cuenta_eliminada(destinatario, nombre=""):
    """Confirmación de que el borrado de cuenta (derecho de supresión RGPD)
    se ha completado -- ver gestion_cuenta.eliminar_cuenta_usuario, que la
    llama la última, cuando ya no queda nada más por borrar. Sin este
    correo, quien ejerce su derecho al olvido no tenía ninguna confirmación
    de que de verdad se había completado."""
    saludo = f"Hola{f' {escape(nombre)}' if nombre else ''}"

    template_id = os.getenv("BREVO_TEMPLATE_CUENTA_ELIMINADA")
    if template_id:
        _enviar(destinatario, "cuenta eliminada", template_id=template_id, datos={"saludo": saludo})
        return

    cuerpo = f"""
      <p style="margin:0;">{saludo}, confirmamos que tu cuenta en Domina tu Opo y todos los datos
      asociados se han eliminado por completo, tal y como solicitaste.</p>
      {_aviso("Si no has sido tú quien ha pedido este borrado, contacta con nosotros respondiendo a este correo cuanto antes.")}
    """
    html = _plantilla_html("Confirmación de eliminación de tu cuenta", cuerpo, emoji="🗑️")
    _enviar(destinatario, "cuenta eliminada", asunto="Confirmación de eliminación de tu cuenta", html=html)


def enviar_email_alerta_cancelacion_stripe_fallida(destinatario, uid, subscription_id):
    """Aviso interno (no es un email de marca para un usuario) de que no se
    pudo cancelar una suscripción de Stripe al borrar una cuenta (ver
    gestion_cuenta.eliminar_cuenta_usuario) -- el borrado de la cuenta
    sigue adelante de todas formas (es un derecho RGPD, no puede quedar
    bloqueado por un fallo transitorio de un tercero), pero sin este aviso
    la suscripción podía quedar cobrando indefinidamente a una cuenta que
    ya no existe, sin que nadie se enterase hasta que el propio usuario (que
    ya no tiene cuenta con la que contactar) reclamase el cargo."""
    cuerpo = f"""
      <p style="margin:0;">Al borrar la cuenta <strong>{escape(uid)}</strong> no se pudo cancelar su
      suscripción de Stripe (<strong>{escape(subscription_id)}</strong>) -- revisa el detalle del error en
      los logs/Sentry.</p>
      <p>La cuenta se ha borrado igualmente (derecho de supresión RGPD), pero la suscripción puede
      seguir activa en Stripe y seguir cobrando. Cancélala a mano desde el panel de Stripe.</p>
    """
    html = _plantilla_html("No se pudo cancelar una suscripción al borrar una cuenta", cuerpo, emoji="⚠️")
    _enviar(destinatario, "alerta de cancelación de Stripe fallida",
            asunto=f"⚠️ Revisar suscripción de Stripe tras borrado de cuenta ({subscription_id})", html=html)


def enviar_email_alerta_nuevo_usuario(destinatario, email_nuevo_usuario):
    """Aviso interno (no es un email de marca para un usuario) de que se ha
    registrado una cuenta nueva -- ver registro_progreso_usuario.
    inicializar_estadisticas_usuario, que solo llama a esto la vez que de
    verdad crea el documento usuarios/{uid} (protegido con la misma
    transacción atómica que evita mandar el email de bienvenida duplicado,
    así que este aviso tampoco se duplica ante varias peticiones casi
    simultáneas del alta). Pensado para mientras la web tiene pocos
    usuarios y cada alta es una señal a la que merece la pena prestar
    atención en el momento; con más volumen puede desactivarse quitando
    esta llamada sin tocar el resto del flujo de alta."""
    cuerpo = f"""
      <p style="margin:0;">Se acaba de registrar un usuario nuevo:
      <strong>{escape(email_nuevo_usuario or "(sin email)")}</strong>.</p>
    """
    html = _plantilla_html("Nuevo usuario registrado", cuerpo, emoji="🎉")
    _enviar(destinatario, "alerta de nuevo usuario",
            asunto=f"🎉 Nuevo usuario: {email_nuevo_usuario or '(sin email)'}", html=html)


def enviar_email_alerta_mensaje_soporte(destinatario, email_usuario, mensaje):
    """Aviso interno (no es un email de marca para un usuario) de que se ha
    recibido un mensaje nuevo desde el formulario de "¿Necesitas ayuda?" de
    Mi Cuenta (ver /mi-cuenta/contactar en blueprints/pagos.py) -- antes ese
    mensaje solo quedaba guardado en Firestore (mensajes_soporte) a la
    espera de que alguien abriera el panel de administración por su cuenta,
    sin ningún aviso de que había algo pendiente."""
    cuerpo = f"""
      <p style="margin:0;">Nuevo mensaje de soporte de
      <strong>{escape(email_usuario or "(sin email)")}</strong>:</p>
      <p style="margin:16px 0; padding:14px 16px; background:{_COLOR_BG}; border-radius:10px; white-space:pre-wrap;">{escape(mensaje)}</p>
      <p style="margin:0;">Puedes revisarlo y marcarlo como resuelto desde el panel de administración
      (Reportes → Mensajes de soporte).</p>
    """
    html = _plantilla_html("Nuevo mensaje de soporte", cuerpo, emoji="✉️")
    _enviar(destinatario, "alerta de mensaje de soporte",
            asunto=f"✉️ Nuevo mensaje de soporte de {email_usuario or '(sin email)'}", html=html)


def enviar_email_alerta_avisos_oficiales_pendientes(destinatario, total, total_boe, total_inap, total_justicia=0):
    """Aviso interno (no es un email de marca para un usuario) de que la
    vigilancia diaria del BOE/INAP ha dejado avisos oficiales nuevos en
    estado "pendiente" -- ver vigilancia_boe.py (detectar_avisos_oficiales +
    detectar_avisos_inap) y blueprints/tareas_programadas.py::vigilar_boe,
    que llama a esto una vez por ciclo si se ha creado al menos un aviso.
    Sin este correo, un aviso nuevo (convocatoria, lista de admitidos, nota
    de corte...) se quedaba esperando en Firestore hasta que alguien abriera
    el panel de administración por su cuenta -- con poco tráfico que empuje
    a entrar a diario, eso podía tardar días y llegar tarde para publicarlo."""
    plural = total != 1
    aviso_texto = f"{total} aviso{'s' if plural else ''} oficial{'es' if plural else ''} nuevo{'s' if plural else ''}"
    partes = [(total_boe, "del BOE"), (total_inap, "vía búsqueda INAP"), (total_justicia, "de la web del Ministerio de Justicia")]
    partes = [f"{n} {texto}" for n, texto in partes if n]
    desglose = f" ({', '.join(partes)})" if len(partes) > 1 else ""

    template_id = os.getenv("BREVO_TEMPLATE_AVISOS_PENDIENTES")
    if template_id:
        _enviar(destinatario, "avisos oficiales pendientes", template_id=template_id, datos={
            "total": total, "total_boe": total_boe, "total_inap": total_inap, "total_justicia": total_justicia,
        })
        return

    cuerpo = f"""
      <p style="margin:0;">La vigilancia diaria (BOE, INAP y web del Ministerio de Justicia) ha detectado <strong>{aviso_texto}</strong>{desglose},
      en estado pendiente de revisión.</p>
      <p>Revísalo{'s' if plural else ''} desde el panel de administración (Reportes → Avisos oficiales)
      para publicarlo{'s' if plural else ''} o descartarlo{'s' if plural else ''}.</p>
    """
    html = _plantilla_html(f"{aviso_texto} pendiente{'s' if plural else ''} de revisar", cuerpo, emoji="📋")
    _enviar(destinatario, "avisos oficiales pendientes",
            asunto=f"📋 {aviso_texto} pendiente{'s' if plural else ''} de revisar", html=html)


def enviar_email_alerta_cambios_temario_aplicados(destinatario, cambios, resto=None):
    """Aviso interno (no es un email de marca para un usuario) con el
    resultado de una revisión de la vigilancia del BOE sobre el temario.

    `cambios`: los que la vigilancia ha APLICADO SOLA (leyes con
    "auto_aplicar" en vigilancia_boe.LEYES_VIGILADAS, ver
    cambios_temario.revisar_propuesta): se enseña cada uno con el texto
    antes y después y cómo deshacerlo, porque nadie los ha visto antes.
    Lista de dicts con ley_nombre, oposicion, bloque_id, tema_id, resumen,
    texto_eliminar, texto_anadir.

    `resto`: el resto de artículos modificados que se han revisado y NO se
    han aplicado, para que el dueño no tenga que ir a comprobarlos a mano:
    lista de dicts con ley_nombre, tema, articulo, resultado ("pendiente",
    "revisar", "no_procesado" -> se listan; "sin_coincidencia", "tema_vacio"
    -> solo se cuentan)."""
    frontend_url = os.getenv("FRONTEND_URL", "http://localhost:8080")
    cambios = cambios or []
    resto = resto or []
    plural = len(cambios) != 1
    n_texto = f"{len(cambios)} cambio{'s' if plural else ''} de temario"

    def _caja(titulo, texto, color):
        return (
            f'<p style="margin:10px 0 4px; font-size:12.5px; font-weight:700; color:{_COLOR_INK_SOFT};">{titulo}</p>'
            f'<p style="margin:0; padding:10px 12px; background:{color}; border-radius:8px; font-size:13.5px; '
            f'white-space:pre-wrap;">{escape((texto or "")[:700])}</p>'
        )

    bloques = ""
    for c in cambios:
        bloques += f"""
      <div style="margin:18px 0; padding:14px 16px; border:1px solid #e5e7eb; border-radius:10px;">
        <p style="margin:0; font-weight:700;">{escape(c.get("ley_nombre") or "")}</p>
        <p style="margin:2px 0 6px; font-size:12.5px; color:{_COLOR_INK_SOFT};">{escape(c.get("oposicion") or "")}
          · {escape(c.get("bloque_id") or "")}/{escape(c.get("tema_id") or "")}</p>
        <p style="margin:0;">{escape(c.get("resumen") or "")}</p>
        {_caja("Antes", c.get("texto_eliminar"), "#fdecea")}
        {_caja("Ahora", c.get("texto_anadir"), "#e8f5e9")}
      </div>"""

    secciones_resto = [
        ("pendiente", "Pendientes de tu aprobación (panel → Vigilancia BOE → Cambios de temario)"),
        ("revisar", "Pendientes, revísalos con cuidado: el encabezado del artículo o el título de la ficha no cuadra (puede ser otra ley)"),
        ("no_procesado", "No se pudieron procesar (la IA falló o no superó la verificación): se reintenta en los próximos días y mientras tanto los verás en el panel → Vigilancia BOE → Cambios de temario, marcados «Revisar a mano»"),
    ]
    bloque_resto = ""
    for clave, titulo in secciones_resto:
        items = [r for r in resto if r.get("resultado") == clave]
        if not items:
            continue
        lineas = "".join(
            f'<li>{escape(r.get("articulo") or "")} <span style="color:{_COLOR_INK_SOFT};">— '
            f'{escape(r.get("ley_nombre") or "")} · {escape(r.get("tema") or "")}</span></li>'
            for r in items[:30]
        )
        mas = f'<li>… y {len(items) - 30} más</li>' if len(items) > 30 else ""
        bloque_resto += (
            f'<p style="margin:16px 0 4px; font-weight:700;">{escape(titulo)} ({len(items)})</p>'
            f'<ul style="margin:0; padding-left:20px; font-size:13.5px;">{lineas}{mas}</ul>'
        )
    # Lo informativo (cambió en la ley pero no está en el temario, o el tema
    # está vacío) solo se cuenta: no hay nada que hacer y listarlo era ruido.
    n_info = sum(1 for r in resto if r.get("resultado") in ("sin_coincidencia", "tema_vacio"))
    if n_info:
        bloque_resto += (
            f'<p style="margin:16px 0 4px; color:{_COLOR_INK_SOFT};">Además, {n_info} '
            f'artículo{"s" if n_info != 1 else ""} cambiaron en la ley pero no están en el temario: no hay nada que hacer.</p>'
        )

    if cambios:
        intro = (
            f'<p style="margin:0;">La vigilancia del BOE ha aplicado automáticamente <strong>{n_texto}</strong> '
            "(leyes marcadas para aplicarse sin esperar tu aprobación). Ya se ven en la web:</p>"
        )
        cierre = (
            "<p>Si algo no es correcto, entra en el panel de administración → Vigilancia BOE → Cambios de "
            "temario → Aprobados, y pulsa <strong>Revertir</strong> en ese cambio: restaura el texto anterior.</p>"
        )
        asunto = f"📚 {n_texto.capitalize()} aplicado{'s' if plural else ''} automáticamente"
        titulo_html = f"Temario actualizado automáticamente ({len(cambios)})"
    else:
        intro = '<p style="margin:0;">Resumen de la última revisión de la vigilancia del BOE sobre el temario. No se ha aplicado ningún cambio solo.</p>'
        cierre = ""
        asunto = "📚 Resumen de la vigilancia del BOE sobre el temario"
        titulo_html = "Resumen de la vigilancia del BOE"

    cuerpo = f"""
      {intro}
      {bloques}
      {bloque_resto}
      {cierre}
      {_boton("Abrir el panel de administración", f"{frontend_url}/admin/")}
    """
    html = _plantilla_html(titulo_html, cuerpo, emoji="📚")
    _enviar(destinatario, "alerta de cambios de temario aplicados", asunto=asunto, html=html)


def enviar_email_informe_semanal(destinatario, accionables, datos):
    """Informe semanal al dueño (ver informe_semanal.py). Con `accionables`
    vacío es un "todo en orden" corto; si no, primero lo que hay que mirar."""
    frontend_url = os.getenv("FRONTEND_URL", "http://localhost:8080")
    lista_datos = "".join(f"<li>{escape(d)}</li>" for d in datos)
    if accionables:
        items = "".join(f"<li>{escape(a)}</li>" for a in accionables)
        cuerpo = f"""
      <p style="margin:0;"><strong>Hay {len(accionables)} cosa{'s' if len(accionables) != 1 else ''} que mirar esta semana:</strong></p>
      <ul style="margin:10px 0 18px; padding-left:20px;">{items}</ul>
      <p style="margin:0;"><strong>Datos de la semana</strong></p>
      <ul style="margin:10px 0; padding-left:20px; color:{_COLOR_INK_SOFT};">{lista_datos}</ul>
      {_boton("Abrir el panel de administración", f"{frontend_url}/admin/")}
    """
        asunto = f"📋 Informe semanal: {len(accionables)} cosa{'s' if len(accionables) != 1 else ''} que mirar"
        emoji = "📋"
    else:
        cuerpo = f"""
      <p style="margin:0;"><strong>Todo en orden.</strong> No hay nada que revisar esta semana.</p>
      <ul style="margin:10px 0; padding-left:20px; color:{_COLOR_INK_SOFT};">{lista_datos}</ul>
    """
        asunto = "✅ Informe semanal: todo en orden"
        emoji = "✅"
    html = _plantilla_html("Informe semanal de Domina tu Opo", cuerpo, emoji=emoji)
    _enviar(destinatario, "informe semanal", asunto=asunto, html=html)


def enviar_email_alerta_admin(destinatario, titulo, lineas, emoji="⚠️"):
    """Aviso interno genérico al dueño (fallos de tareas automáticas que no
    deben pasar desapercibidas). `lineas`: frases ya redactadas."""
    items = "".join(f"<li>{escape(str(linea))}</li>" for linea in lineas)
    cuerpo = f"""
      <p style="margin:0;">{escape(titulo)}</p>
      <ul style="margin:12px 0; padding-left:20px;">{items}</ul>
      <p>Si no sabes qué hacer, abre una sesión con Claude y dile "revisa la web": tiene el detalle.</p>
    """
    html = _plantilla_html(titulo, cuerpo, emoji=emoji)
    _enviar(destinatario, "alerta al administrador", asunto=f"{emoji} {titulo}", html=html)


def enviar_email_alerta_tope_ia(destinatario, gasto_hoy, tope, superado):
    """Aviso interno de que el gasto GLOBAL de IA de hoy ha cruzado el 80 %
    (aviso) o el 100 % (las herramientas de IA se pausan hasta mañana) del
    tope diario -- ver tope_gasto_ia.py."""
    if superado:
        cuerpo = f"""
      <p style="margin:0;">El gasto estimado en IA de hoy ha llegado a <strong>{gasto_hoy:.2f} €</strong>,
      el tope diario de {tope:.2f} €. <strong>Las herramientas de IA quedan en pausa hasta mañana (UTC)</strong>;
      los usuarios ven un mensaje de "servicio muy solicitado".</p>
      <p>Puede ser uso real muy alto o un abuso/bug. Si es uso legítimo, sube
      <code>IA_TOPE_GASTO_DIARIO_EUR</code> en Render y se reactiva al momento.</p>
    """
        asunto = f"🛑 Tope diario de IA alcanzado: {gasto_hoy:.2f} €"
        titulo = "Tope diario de gasto en IA alcanzado"
    else:
        cuerpo = f"""
      <p style="margin:0;">El gasto estimado en IA de hoy es de <strong>{gasto_hoy:.2f} €</strong>, el 80 % del tope
      diario de {tope:.2f} €. Si llega al tope, las herramientas de IA se pausarán hasta mañana.</p>
      <p>Conviene echar un vistazo al panel de administración por si es un abuso o un bug.</p>
    """
        asunto = f"⚠️ Gasto de IA al 80 % del tope diario: {gasto_hoy:.2f} €"
        titulo = "Gasto en IA cerca del tope diario"
    html = _plantilla_html(titulo, cuerpo, emoji="🛑" if superado else "⚠️")
    _enviar(destinatario, "alerta de tope de gasto en IA", asunto=asunto, html=html)


def enviar_email_alerta_coste_ia(destinatario, gasto_hoy, media_historica):
    """Aviso interno (no es un email de marca para un usuario) de que el
    gasto en IA de hoy se ha disparado respecto a la media reciente --
    posible abuso o bug, para enterarse antes de que llegue como sorpresa
    en la factura de DeepSeek (ver blueprints/tareas_programadas.py)."""
    cuerpo = f"""
      <p style="margin:0;">El gasto estimado en IA de hoy es de <strong>{gasto_hoy:.2f} €</strong>,
      muy por encima de la media reciente ({media_historica:.2f} €/día).</p>
      <p>Puede ser uso normal (más gente generando tests) o una señal de abuso/bug -- conviene
      echarle un vistazo al panel de administración.</p>
    """
    html = _plantilla_html("Pico de gasto en IA detectado", cuerpo, emoji="⚠️")
    _enviar(destinatario, "alerta de gasto en IA", asunto=f"⚠️ Pico de gasto en IA: {gasto_hoy:.2f} € hoy", html=html)
