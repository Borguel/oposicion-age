"""Pruebas del webhook de Stripe: la ruta que decide si alguien pasa a
tener una suscripción de pago. Se cubre el rechazo de firmas inválidas
(cualquiera podría intentar simular un pago sin esto), que un mismo
evento no se procese dos veces si Stripe lo reintenta, y los 3 eventos
que de verdad conceden/cambian/degradan el acceso de pago:
checkout.session.completed, customer.subscription.updated (subida y
bajada de plan) e invoice.payment_failed."""
import hashlib
import hmac
import json
import time
import stripe
from unittest.mock import patch

import generacion_control

STRIPE_WEBHOOK_SECRET = "whsec_test_dummy"  # coincide con conftest.py
# Coinciden con STRIPE_PRICE_ID_BASICO / STRIPE_PRICE_ID_PREMIUM en conftest.py
PRICE_BASICO = "price_basico_test"
PRICE_PREMIUM = "price_premium_test"


def _firmar(payload_bytes, secreto=STRIPE_WEBHOOK_SECRET, timestamp=None):
    timestamp = timestamp or int(time.time())
    payload_firmado = f"{timestamp}.{payload_bytes.decode()}"
    firma = hmac.new(secreto.encode(), payload_firmado.encode(), hashlib.sha256).hexdigest()
    return f"t={timestamp},v1={firma}"


def _evento(tipo="customer.subscription.deleted", **objeto_extra):
    # "object": "event" es el campo que el SDK de Stripe espera en todo
    # evento real (lo pone Stripe, no hace falta pensarlo al llamar a la
    # API) -- sin él, stripe.Webhook.construct_event no reconoce el payload
    # como un evento válido.
    return {
        "id": "evt_test_1",
        "object": "event",
        "type": tipo,
        "data": {"object": {"id": "sub_test_1", "object": "subscription", **objeto_extra}},
    }


def test_webhook_rechaza_firma_invalida(client):
    payload = json.dumps(_evento()).encode()
    resp = client.post(
        "/webhook-stripe",
        data=payload,
        headers={"Stripe-Signature": "t=123,v1=firma_falsa", "Content-Type": "application/json"},
    )
    assert resp.status_code == 400
    assert "inválida" in resp.get_json()["error"]


def test_webhook_rechaza_sin_cabecera_de_firma(client):
    payload = json.dumps(_evento()).encode()
    resp = client.post("/webhook-stripe", data=payload, headers={"Content-Type": "application/json"})
    assert resp.status_code == 400


def test_webhook_acepta_firma_valida_y_no_reprocesa_el_mismo_evento(client, db):
    evento = _evento()
    payload = json.dumps(evento).encode()
    firma = _firmar(payload)

    # Se marca el evento como ya procesado (lo que hace la propia ruta tras
    # tramitarlo la primera vez), para probar el candado de idempotencia sin
    # tener que simular todo un ciclo de suscripción de Stripe.
    db.sembrar(("stripe_events", "evt_test_1"), {"tipo": "customer.subscription.deleted"})

    resp = client.post(
        "/webhook-stripe",
        data=payload,
        headers={"Stripe-Signature": firma, "Content-Type": "application/json"},
    )
    assert resp.status_code == 200
    assert resp.get_json()["mensaje"] == "Evento ya procesado"


def test_webhook_con_firma_de_otro_timestamp_muy_antiguo_se_rechaza(client):
    # stripe.Webhook.construct_event tiene una tolerancia de tiempo por
    # defecto (evita "replay" de una petición capturada hace mucho).
    payload = json.dumps(_evento()).encode()
    firma_antigua = _firmar(payload, timestamp=int(time.time()) - 10000)
    resp = client.post(
        "/webhook-stripe",
        data=payload,
        headers={"Stripe-Signature": firma_antigua, "Content-Type": "application/json"},
    )
    assert resp.status_code == 400


def _post_evento(client, evento):
    payload = json.dumps(evento).encode()
    return client.post(
        "/webhook-stripe",
        data=payload,
        headers={"Stripe-Signature": _firmar(payload), "Content-Type": "application/json"},
    )


def test_webhook_checkout_completado_activa_suscripcion(client, db):
    # checkout.session.completed no trae el plan/estado definitivos en el
    # propio evento -- el handler vuelve a consultar la Subscription real a
    # la API de Stripe para no fiarse de nada que venga solo del evento.
    evento = {
        "id": "evt_checkout_1",
        "object": "event",
        "type": "checkout.session.completed",
        "data": {"object": {
            "object": "checkout.session",
            "client_reference_id": "u1",
            "customer": "cus_test_1",
            "subscription": "sub_test_1",
            "metadata": {"uid": "u1", "plan": "basico", "oposicion": "AGE"},
        }},
    }
    mock_subscription = {
        "status": "active",
        "items": {"data": [{"price": {"id": PRICE_BASICO}}]},
        "current_period_end": 1893456000,
    }
    with patch("blueprints.pagos.stripe.Subscription.retrieve", return_value=mock_subscription):
        resp = _post_evento(client, evento)

    assert resp.status_code == 200
    suscripcion = db.leer(("usuarios", "u1"))["suscripciones"]["AGE"]
    assert suscripcion["plan"] == "basico"
    assert suscripcion["subscription_status"] == "active"


def test_webhook_checkout_completado_envia_email_de_pago_confirmado(client, db):
    evento = {
        "id": "evt_checkout_confirmado",
        "object": "event",
        "type": "checkout.session.completed",
        "data": {"object": {
            "object": "checkout.session",
            "client_reference_id": "u1",
            "customer": "cus_test_1",
            "subscription": "sub_test_1",
            "metadata": {"uid": "u1", "plan": "premium", "oposicion": "AGE"},
        }},
    }
    mock_subscription = {
        "status": "active",
        "items": {"data": [{"price": {"id": PRICE_PREMIUM, "unit_amount": 999, "currency": "eur"}}]},
        "current_period_end": 1893456000,
        "latest_invoice": {"id": "in_1", "hosted_invoice_url": "https://invoice.stripe.com/i/acct_x/live_abc"},
    }
    evento["data"]["object"]["amount_total"] = 999
    evento["data"]["object"]["currency"] = "eur"
    with patch("blueprints.pagos.stripe.Subscription.retrieve", return_value=mock_subscription), \
         patch("blueprints.pagos.enviar_email_pago_confirmado") as mock_email:
        resp = _post_evento(client, evento)

    assert resp.status_code == 200
    mock_email.assert_called_once()
    args = mock_email.call_args.args
    assert args[1] == "Cuerpo General Administrativo del Estado (AGE, C1)"
    assert args[2] == "premium"
    kw = mock_email.call_args.kwargs
    assert kw["importe"] == "9,99 €" and kw["primer_pago"] == "9,99 €"
    assert kw["proximo_cobro"] == "1 de enero de 2030"
    assert kw["recibo_url"] == "https://invoice.stripe.com/i/acct_x/live_abc"


def test_webhook_checkout_completado_cancela_la_suscripcion_anterior_al_cambiar_de_plan(client, db):
    # Bug real (23/08/2026): /crear-sesion-checkout siempre crea una
    # sesión de Checkout NUEVA -- así que cambiar de plan (Básico -> Premium)
    # para la MISMA oposición dejaba la suscripción anterior huérfana en
    # Stripe, cobrando en paralelo con la nueva. u1 ya tiene "sub_viejo"
    # activa en AGE (plan básico) cuando llega el checkout.session.completed
    # de una suscripción NUEVA ("sub_nuevo", premium) para esa misma
    # oposición -- la anterior debe cancelarse en Stripe.
    db.sembrar(("usuarios", "u1"), {
        "email": "u1@x.com",
        "suscripciones": {"AGE": {"plan": "basico", "stripe_subscription_id": "sub_viejo", "subscription_status": "active"}},
    })
    evento = {
        "id": "evt_checkout_cambio",
        "object": "event",
        "type": "checkout.session.completed",
        "data": {"object": {
            "object": "checkout.session",
            "client_reference_id": "u1",
            "customer": "cus_test_1",
            "subscription": "sub_nuevo",
            "metadata": {"uid": "u1", "plan": "premium", "oposicion": "AGE"},
        }},
    }
    mock_subscription = {
        "status": "active",
        "items": {"data": [{"price": {"id": PRICE_PREMIUM}}]},
        "current_period_end": 1893456000,
    }
    with patch("blueprints.pagos.stripe.Subscription.retrieve", return_value=mock_subscription), \
         patch("blueprints.pagos.stripe.Subscription.delete") as mock_delete:
        resp = _post_evento(client, evento)

    assert resp.status_code == 200
    # prorate + invoice_now (25/08/2026, bug real -- dinero): sin esto se
    # perdía por completo el tiempo ya pagado y no consumido de la
    # suscripción anterior en vez de convertirlo en saldo a favor del
    # cliente.
    mock_delete.assert_called_once_with("sub_viejo", prorate=True, invoice_now=True)
    suscripcion = db.leer(("usuarios", "u1"))["suscripciones"]["AGE"]
    assert suscripcion["plan"] == "premium"
    assert suscripcion["stripe_subscription_id"] == "sub_nuevo"


def test_webhook_cambio_de_plan_con_suscripcion_anterior_ya_inexistente_no_es_un_error(client, db, caplog):
    # La anterior ya no existe en Stripe (cancelada a mano): se activa la
    # nueva igualmente y se registra solo un warning, no un error (Sentry).
    import logging
    db.sembrar(("usuarios", "u1"), {
        "email": "u1@x.com",
        "suscripciones": {"AGE": {"plan": "basico", "stripe_subscription_id": "sub_viejo", "subscription_status": "active"}},
    })
    evento = {
        "id": "evt_checkout_cambio_inexistente",
        "object": "event",
        "type": "checkout.session.completed",
        "data": {"object": {
            "object": "checkout.session", "client_reference_id": "u1", "customer": "cus_test_1",
            "subscription": "sub_nuevo", "metadata": {"uid": "u1", "plan": "premium", "oposicion": "AGE"},
        }},
    }
    mock_subscription = {"status": "active", "items": {"data": [{"price": {"id": PRICE_PREMIUM}}]}, "current_period_end": 1893456000}
    error = stripe.InvalidRequestError("No such subscription: 'sub_viejo'", "id", code="resource_missing")
    with patch("blueprints.pagos.stripe.Subscription.retrieve", return_value=mock_subscription), \
         patch("blueprints.pagos.stripe.Subscription.delete", side_effect=error), \
         caplog.at_level(logging.WARNING):
        resp = _post_evento(client, evento)

    assert resp.status_code == 200
    assert not [r for r in caplog.records if r.levelno >= logging.ERROR and "suscripción anterior" in r.getMessage()]
    assert any("ya no existe en Stripe" in r.getMessage() for r in caplog.records)
    assert db.leer(("usuarios", "u1"))["suscripciones"]["AGE"]["stripe_subscription_id"] == "sub_nuevo"


def test_webhook_checkout_completado_primera_alta_no_cancela_nada(client, db):
    # Sin ninguna suscripción previa para esa oposición (alta nueva, no
    # cambio de plan), no debe intentarse cancelar nada en Stripe.
    evento = {
        "id": "evt_checkout_primera_vez",
        "object": "event",
        "type": "checkout.session.completed",
        "data": {"object": {
            "object": "checkout.session",
            "client_reference_id": "u1",
            "customer": "cus_test_1",
            "subscription": "sub_nuevo",
            "metadata": {"uid": "u1", "plan": "basico", "oposicion": "AGE"},
        }},
    }
    mock_subscription = {
        "status": "active",
        "items": {"data": [{"price": {"id": PRICE_BASICO}}]},
        "current_period_end": 1893456000,
    }
    with patch("blueprints.pagos.stripe.Subscription.retrieve", return_value=mock_subscription), \
         patch("blueprints.pagos.stripe.Subscription.delete") as mock_delete:
        resp = _post_evento(client, evento)

    assert resp.status_code == 200
    mock_delete.assert_not_called()


def test_webhook_subscription_updated_sube_y_luego_baja_de_plan(client, db):
    # customer.subscription.updated SÍ trae directamente el price_id en el
    # propio evento -- no hace falta volver a consultar Stripe. Se busca al
    # usuario por stripe_customer_id (no por uid, que aquí no viaja).
    db.sembrar(("usuarios", "u2"), {
        "stripe_customer_id": "cus_test_2",
        "suscripciones": {"AGE": {"plan": "basico", "subscription_status": "active"}},
    })

    def _evento_updated(evt_id, price_id):
        return {
            "id": evt_id,
            "object": "event",
            "type": "customer.subscription.updated",
            "data": {"object": {
                "object": "subscription",
                "id": "sub_test_2",
                "customer": "cus_test_2",
                "status": "active",
                "items": {"data": [{"price": {"id": price_id}}]},
                "metadata": {"oposicion": "AGE"},
            }},
        }

    resp_subida = _post_evento(client, _evento_updated("evt_sub_upd_1", PRICE_PREMIUM))
    assert resp_subida.status_code == 200
    assert db.leer(("usuarios", "u2"))["suscripciones"]["AGE"]["plan"] == "premium"

    resp_bajada = _post_evento(client, _evento_updated("evt_sub_upd_2", PRICE_BASICO))
    assert resp_bajada.status_code == 200
    assert db.leer(("usuarios", "u2"))["suscripciones"]["AGE"]["plan"] == "basico"


def test_webhook_payment_failed_marca_past_due_y_avisa_por_email(client, db):
    db.sembrar(("usuarios", "u3"), {
        "email": "u3@example.com",
        "stripe_customer_id": "cus_test_3",
        "suscripciones": {"AGE": {"plan": "premium", "subscription_status": "active"}},
    })
    evento = {
        "id": "evt_payment_failed_1",
        "object": "event",
        "type": "invoice.payment_failed",
        "data": {"object": {
            "object": "invoice",
            "customer": "cus_test_3",
            "subscription": "sub_test_3",
        }},
    }
    mock_subscription = {"metadata": {"oposicion": "AGE"}}
    with patch("blueprints.pagos.stripe.Subscription.retrieve", return_value=mock_subscription), \
         patch("blueprints.pagos.enviar_email_pago_fallido") as mock_email:
        resp = _post_evento(client, evento)

    assert resp.status_code == 200
    suscripcion = db.leer(("usuarios", "u3"))["suscripciones"]["AGE"]
    assert suscripcion["subscription_status"] == "past_due"
    assert suscripcion["plan"] == "premium"
    # Hasta ahora este webhook solo actualizaba Firestore en silencio: el
    # usuario no se enteraba de que Stripe no había podido cobrarle hasta
    # perder el acceso. Ahora se le avisa de inmediato para que actualice
    # su método de pago antes de que se agoten los reintentos de Stripe.
    mock_email.assert_called_once()
    assert mock_email.call_args.args[0] == "u3@example.com"


def test_webhook_payment_failed_reintento_no_reenvia_el_email(client, db):
    # Bug real (ronda de auditoría #4): Stripe reintenta el cobro varias
    # veces (Smart Retries) antes de darlo por perdido, y dispara este
    # evento en CADA intento -- sin este filtro se mandaban varios correos
    # idénticos de "pago fallido" por el mismo problema. subscription_status
    # sí debe seguir reflejando el estado real de Stripe en cada intento.
    db.sembrar(("usuarios", "u3b"), {
        "email": "u3b@example.com",
        "stripe_customer_id": "cus_test_3b",
        "suscripciones": {"AGE": {"plan": "premium", "subscription_status": "past_due"}},
    })
    evento = {
        "id": "evt_payment_failed_2",
        "object": "event",
        "type": "invoice.payment_failed",
        "data": {"object": {
            "object": "invoice",
            "customer": "cus_test_3b",
            "subscription": "sub_test_3b",
            "attempt_count": 2,
        }},
    }
    mock_subscription = {"metadata": {"oposicion": "AGE"}}
    with patch("blueprints.pagos.stripe.Subscription.retrieve", return_value=mock_subscription), \
         patch("blueprints.pagos.enviar_email_pago_fallido") as mock_email:
        resp = _post_evento(client, evento)

    assert resp.status_code == 200
    suscripcion = db.leer(("usuarios", "u3b"))["suscripciones"]["AGE"]
    assert suscripcion["subscription_status"] == "past_due"
    mock_email.assert_not_called()


def test_webhook_reclama_el_evento_por_transaccion(client, db):
    # Lo que cierra la ventana de carrera entre dos entregas casi
    # simultáneas del mismo evento (Stripe reintenta) es que la
    # comprobación de "ya existe" y el marcado como reclamado vayan en la
    # MISMA transacción -- no un get().exists() seguido de un set() suelto.
    evento = _evento()
    llamadas = []
    transaction_original = db.transaction

    def transaction_espia():
        llamadas.append(1)
        return transaction_original()

    db.transaction = transaction_espia
    try:
        resp = _post_evento(client, evento)
    finally:
        db.transaction = transaction_original

    assert resp.status_code == 200
    assert len(llamadas) == 1
    assert db.leer(("stripe_events", "evt_test_1")) is not None


def test_webhook_libera_el_evento_si_falla_el_procesamiento(client, db):
    # Si el procesamiento revienta a mitad, el reclamo debe liberarse -- si
    # no, un reintento posterior de Stripe (con el mismo evento, esta vez
    # sin el fallo) se encontraría el evento ya marcado y lo daría por
    # procesado sin haberlo completado nunca.
    db.sembrar(("usuarios", "u4"), {
        "email": "u4@example.com",
        "stripe_customer_id": "cus_test_4",
        "suscripciones": {"AGE": {"plan": "premium", "subscription_status": "active"}},
    })
    evento = _evento(tipo="customer.subscription.deleted", customer="cus_test_4")

    with patch("blueprints.pagos.actualizar_suscripcion", side_effect=RuntimeError("Firestore caído")):
        resp = _post_evento(client, evento)
    assert resp.status_code == 500
    assert db.leer(("stripe_events", "evt_test_1")) is None

    # Reintento de Stripe con el mismo evento, ahora sin el fallo: debe
    # procesarse de verdad, no salir como "ya procesado".
    resp2 = _post_evento(client, evento)
    assert resp2.status_code == 200
    assert resp2.get_json()["mensaje"] == "Evento procesado"
    assert db.leer(("usuarios", "u4"))["suscripciones"]["AGE"]["subscription_status"] == "canceled"


def test_webhook_subscription_deleted_detiene_generaciones_en_curso(client, db):
    # Bug real (24/08/2026): Stripe puede borrar la suscripción en
    # cualquier momento (no solo al terminar el periodo ya pagado --
    # también por una disputa/chargeback), y nada avisaba a una
    # generación premium en curso de que el usuario acababa de perder el
    # plan que se lo permitía -- el hilo de fondo seguía gastando tokens
    # de más. Ver generacion_control.solicitar_parada_todas.
    db.sembrar(("usuarios", "u5"), {
        "email": "u5@example.com",
        "stripe_customer_id": "cus_test_5",
        "suscripciones": {"AGE": {"plan": "premium", "subscription_status": "active"}},
    })
    evento_parada = generacion_control.registrar("u5", "d1", "resumen")
    evento = _evento(tipo="customer.subscription.deleted", customer="cus_test_5")
    try:
        resp = _post_evento(client, evento)
    finally:
        generacion_control.desregistrar("u5", "d1", "resumen")
    assert resp.status_code == 200
    assert evento_parada.is_set()


def test_webhook_subscription_deleted_no_para_generaciones_si_sigue_con_premium_en_otra_oposicion(client, db):
    # Bug real (ronda de auditoría #4): las herramientas de PDF dan acceso
    # con premium en CUALQUIER oposición (requiere_plan(..., global_check=
    # True)) -- cancelar la suscripción de UNA oposición no debe parar las
    # generaciones en curso si el usuario sigue pagando premium en otra.
    db.sembrar(("usuarios", "u7"), {
        "email": "u7@example.com",
        "stripe_customer_id": "cus_test_7",
        "suscripciones": {
            "AGE": {"plan": "premium", "subscription_status": "active"},
            "GACE": {"plan": "premium", "subscription_status": "active"},
        },
    })
    evento_parada = generacion_control.registrar("u7", "d1", "resumen")
    evento = _evento(tipo="customer.subscription.deleted", customer="cus_test_7")
    try:
        resp = _post_evento(client, evento)
    finally:
        generacion_control.desregistrar("u7", "d1", "resumen")
    assert resp.status_code == 200
    assert not evento_parada.is_set()
    # La oposición cancelada sí queda marcada como tal, aunque la otra
    # (GACE, que no forma parte de este evento) siga intacta.
    sub = db.leer(("usuarios", "u7"))["suscripciones"]
    assert sub["AGE"]["subscription_status"] == "canceled"
    assert sub["GACE"]["plan"] == "premium"


def test_webhook_subscription_deleted_sin_generaciones_en_curso_no_falla(client, db):
    db.sembrar(("usuarios", "u6"), {
        "email": "u6@example.com",
        "stripe_customer_id": "cus_test_6",
        "suscripciones": {"AGE": {"plan": "premium", "subscription_status": "active"}},
    })
    evento = _evento(tipo="customer.subscription.deleted", customer="cus_test_6")
    resp = _post_evento(client, evento)
    assert resp.status_code == 200


def _evento_sub(tipo, evt_id, **extra):
    return {
        "id": evt_id, "object": "event", "type": tipo,
        "data": {"object": {
            "object": "subscription", "id": "sub_x", "customer": "cus_mail", "status": "active",
            "items": {"data": [{"price": {"id": PRICE_PREMIUM}, "current_period_end": 1893456000}]},
            "metadata": {"oposicion": "AGE", "plan": "premium"}, **extra,
        }},
    }


def _sembrar_usuario_mail(db, baja_previa=False):
    db.sembrar(("usuarios", "umail"), {
        "email": "umail@example.com", "nombre": "Ana", "stripe_customer_id": "cus_mail",
        "suscripciones": {"AGE": {"plan": "premium", "subscription_status": "active", "cancelar_al_final_periodo": baja_previa}},
    })


def test_webhook_deleted_envia_correo_de_suscripcion_finalizada(client, db):
    _sembrar_usuario_mail(db)
    with patch("blueprints.pagos.enviar_email_suscripcion_finalizada") as mock_email:
        resp = _post_evento(client, _evento_sub("customer.subscription.deleted", "evt_del_mail",
                                                cancellation_details={"reason": "cancellation_requested"}))
    assert resp.status_code == 200
    mock_email.assert_called_once()
    args, kw = mock_email.call_args
    assert args[0] == "umail@example.com" and "AGE" in args[1]
    assert kw["nombre"] == "Ana" and kw["motivo"] is None and kw["oposicion_id"] == "AGE"


def test_webhook_deleted_por_impago_pasa_el_motivo(client, db):
    _sembrar_usuario_mail(db)
    with patch("blueprints.pagos.enviar_email_suscripcion_finalizada") as mock_email:
        _post_evento(client, _evento_sub("customer.subscription.deleted", "evt_del_impago",
                                         cancellation_details={"reason": "payment_failed"}))
    assert mock_email.call_args.kwargs["motivo"] == "impago"


def test_webhook_deleted_si_falla_el_correo_no_rompe_el_webhook(client, db):
    _sembrar_usuario_mail(db)
    with patch("blueprints.pagos.enviar_email_suscripcion_finalizada", side_effect=RuntimeError("brevo caído")):
        resp = _post_evento(client, _evento_sub("customer.subscription.deleted", "evt_del_fallo"))
    assert resp.status_code == 200
    assert db.leer(("usuarios", "umail"))["suscripciones"]["AGE"]["plan"] == "gratis"


def test_webhook_updated_baja_programada_desde_stripe_envia_correo_de_baja(client, db):
    _sembrar_usuario_mail(db)
    with patch("blueprints.pagos.enviar_email_cancelacion_suscripcion") as mock_email:
        resp = _post_evento(client, _evento_sub("customer.subscription.updated", "evt_upd_baja", cancel_at_period_end=True))
    assert resp.status_code == 200
    mock_email.assert_called_once()
    args, kw = mock_email.call_args
    assert args[0] == "umail@example.com" and kw["fecha_fin"] == "1 de enero de 2030" and kw["nombre"] == "Ana"
    assert db.leer(("usuarios", "umail"))["suscripciones"]["AGE"]["cancelar_al_final_periodo"] is True


def test_webhook_updated_no_duplica_el_correo_de_una_baja_hecha_desde_la_web(client, db):
    _sembrar_usuario_mail(db)
    evento = _evento_sub("customer.subscription.updated", "evt_upd_web", cancel_at_period_end=True)
    evento["data"]["object"]["metadata"]["baja_origen"] = "web"
    with patch("blueprints.pagos.enviar_email_cancelacion_suscripcion") as mock_email:
        _post_evento(client, evento)
    mock_email.assert_not_called()


def test_webhook_updated_no_repite_el_correo_si_la_baja_ya_estaba_marcada_ni_sin_baja(client, db):
    _sembrar_usuario_mail(db, baja_previa=True)
    with patch("blueprints.pagos.enviar_email_cancelacion_suscripcion") as mock_email:
        _post_evento(client, _evento_sub("customer.subscription.updated", "evt_upd_ya", cancel_at_period_end=True))
        _post_evento(client, _evento_sub("customer.subscription.updated", "evt_upd_sin", cancel_at_period_end=False))
    mock_email.assert_not_called()


# ---- Avisos de una suscripción que ya no es la actual (cambio de plan) ----

def _sembrar_con_suscripcion(db, sub_id="sub_nueva", plan="premium", estado="active"):
    db.sembrar(("usuarios", "umail"), {
        "email": "umail@example.com", "nombre": "Ana", "stripe_customer_id": "cus_mail",
        "suscripciones": {"AGE": {"plan": plan, "subscription_status": estado, "stripe_subscription_id": sub_id}},
    })


def _age(db):
    return db.leer(("usuarios", "umail"))["suscripciones"]["AGE"]


def test_la_baja_de_la_suscripcion_antigua_no_quita_el_plan_recien_pagado(client, db):
    _sembrar_con_suscripcion(db)
    parada = generacion_control.registrar("umail", "d1", "resumen")
    try:
        with patch("blueprints.pagos.enviar_email_suscripcion_finalizada") as mock_email, \
             patch("blueprints.pagos.sincronizar_contacto_marketing") as mock_marketing:
            resp = _post_evento(client, _evento_sub("customer.subscription.deleted", "evt_del_antigua", id="sub_vieja", status="canceled"))
    finally:
        generacion_control.desregistrar("umail", "d1", "resumen")
    assert resp.status_code == 200
    assert _age(db)["plan"] == "premium" and _age(db)["subscription_status"] == "active"
    mock_email.assert_not_called()
    mock_marketing.assert_not_called()
    assert not parada.is_set()


def test_la_baja_de_la_suscripcion_actual_si_se_aplica(client, db):
    _sembrar_con_suscripcion(db)
    _post_evento(client, _evento_sub("customer.subscription.deleted", "evt_del_actual", id="sub_nueva", status="canceled"))
    assert _age(db)["plan"] == "gratis" and _age(db)["subscription_status"] == "canceled"


def test_al_cambiar_de_plan_la_nueva_ya_esta_guardada_cuando_se_cancela_la_antigua(client, db):
    # Stripe avisa de la baja en cuanto se cancela, a veces antes de que acabe
    # este webhook: en ese momento la nueva ya tiene que constar.
    _sembrar_con_suscripcion(db, sub_id="sub_vieja", plan="basico")
    visto = {}

    def _al_cancelar(sub_id, **_kw):
        visto.update(_age(db), cancelada=sub_id)
        _post_evento(client, _evento_sub("customer.subscription.deleted", "evt_del_en_medio", id="sub_vieja", status="canceled"))

    evento = {"id": "evt_cambio", "object": "event", "type": "checkout.session.completed", "data": {"object": {
        "object": "checkout.session", "client_reference_id": "umail", "customer": "cus_mail", "subscription": "sub_nueva",
        "metadata": {"uid": "umail", "plan": "premium", "oposicion": "AGE"}}}}
    nueva = {"status": "active", "items": {"data": [{"price": {"id": "price_al_vuelo"}, "current_period_end": 1893456000}]}}
    with patch("blueprints.pagos.stripe.Subscription.retrieve", return_value=nueva), \
         patch("blueprints.pagos.stripe.Subscription.delete", side_effect=_al_cancelar):
        assert _post_evento(client, evento).status_code == 200
    assert visto["cancelada"] == "sub_vieja" and visto["stripe_subscription_id"] == "sub_nueva"
    assert _age(db)["plan"] == "premium" and _age(db)["subscription_status"] == "active"


def test_un_aviso_adelantado_de_la_nueva_no_impide_cancelar_la_antigua(client, db):
    _sembrar_con_suscripcion(db, sub_id="sub_vieja", plan="basico")
    _post_evento(client, _evento_sub("customer.subscription.updated", "evt_upd_adelantado", id="sub_nueva"))
    assert _age(db)["stripe_subscription_id"] == "sub_vieja" and _age(db)["plan"] == "basico"


def test_un_aviso_atrasado_de_la_antigua_no_pisa_la_nueva(client, db):
    _sembrar_con_suscripcion(db)
    evento = _evento_sub("customer.subscription.updated", "evt_upd_atrasado", id="sub_vieja", status="past_due")
    evento["data"]["object"]["metadata"]["plan"] = "basico"
    _post_evento(client, evento)
    assert _age(db)["stripe_subscription_id"] == "sub_nueva"
    assert _age(db)["plan"] == "premium" and _age(db)["subscription_status"] == "active"


def test_volver_a_contratar_despues_de_una_baja_si_sustituye_a_la_terminada(client, db):
    _sembrar_con_suscripcion(db, sub_id="sub_vieja", plan="gratis", estado="canceled")
    _post_evento(client, _evento_sub("customer.subscription.updated", "evt_upd_realta", id="sub_nueva"))
    assert _age(db)["stripe_subscription_id"] == "sub_nueva" and _age(db)["plan"] == "premium"


def test_un_plan_que_no_se_reconoce_no_baja_a_gratis(client, db):
    _sembrar_con_suscripcion(db)
    evento = _evento_sub("customer.subscription.updated", "evt_upd_raro", id="sub_nueva",
                         metadata={"oposicion": "AGE"}, items={"data": [{"price": {"id": "price_raro"}}]})
    assert _post_evento(client, evento).status_code == 200
    assert _age(db)["plan"] == "premium"


def _factura_fallida(evt_id, sub_id, oposicion):
    # Forma real de la API 2025-05-28.basil, la del webhook en producción: la
    # factura ya no trae "subscription" en la raíz.
    return {"id": evt_id, "object": "event", "type": "invoice.payment_failed", "data": {"object": {
        "object": "invoice", "customer": "cus_mail", "attempt_count": 1,
        "parent": {"type": "subscription_details", "subscription_details": {
            "subscription": sub_id, "metadata": {"oposicion": oposicion, "plan": "premium"}}}}}}


def test_un_pago_fallido_se_apunta_en_su_oposicion_y_no_en_age(client, db):
    db.sembrar(("usuarios", "umail"), {
        "email": "umail@example.com", "stripe_customer_id": "cus_mail",
        "suscripciones": {
            "AGE": {"plan": "premium", "subscription_status": "active", "stripe_subscription_id": "sub_age"},
            "GACE": {"plan": "premium", "subscription_status": "active", "stripe_subscription_id": "sub_gace"},
        },
    })
    with patch("blueprints.pagos.enviar_email_pago_fallido") as mock_email:
        assert _post_evento(client, _factura_fallida("evt_fallo_gace", "sub_gace", "GACE")).status_code == 200
    subs = db.leer(("usuarios", "umail"))["suscripciones"]
    assert subs["GACE"]["subscription_status"] == "past_due" and subs["AGE"]["subscription_status"] == "active"
    assert "GACE" in mock_email.call_args.args[1]


def test_un_pago_fallido_de_la_suscripcion_antigua_no_afecta_a_la_nueva(client, db):
    _sembrar_con_suscripcion(db)
    with patch("blueprints.pagos.enviar_email_pago_fallido") as mock_email:
        _post_evento(client, _factura_fallida("evt_fallo_vieja", "sub_vieja", "AGE"))
    assert _age(db)["subscription_status"] == "active"
    mock_email.assert_not_called()
