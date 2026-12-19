"""Pruebas del cron de recordatorios de racha (blueprints/tareas_programadas.py):
que el endpoint exija la clave de cron, y que solo se avise a quien está en
riesgo de perder la racha hoy o cruza justo un umbral de inactividad."""
import os
from datetime import date, datetime, timedelta
from unittest.mock import patch


def _fecha_hace(dias):
    return (date.today() - timedelta(days=dias)).isoformat()


def test_sin_clave_configurada_devuelve_401(client):
    with patch.dict(os.environ, {}, clear=False):
        os.environ.pop("CRON_SECRET_KEY", None)
        resp = client.post("/tareas/recordatorios-racha", headers={"X-Cron-Key": "lo-que-sea"})
        assert resp.status_code == 401


def test_con_clave_incorrecta_devuelve_401(client):
    with patch.dict(os.environ, {"CRON_SECRET_KEY": "secreta"}):
        resp = client.post("/tareas/recordatorios-racha", headers={"X-Cron-Key": "incorrecta"})
        assert resp.status_code == 401


def test_recordatorios_racha_ya_enviado_hoy_no_repite(client, db):
    # Bug real (25/08/2026, auditoría): sin esta guarda, un re-disparo
    # manual del workflow (workflow_dispatch habilitado) el mismo día en
    # que ya corrió el cron programado duplicaba el email.
    db.sembrar(("usuarios", "u1"), {
        "email": "u1@example.com",
        "racha": {"racha_actual": 5, "ultima_fecha": _fecha_hace(1)}
    })
    db.sembrar(("config", "cron_recordatorios_racha_ultimo_envio"), {"fecha": date.today().isoformat()})
    with patch.dict(os.environ, {"CRON_SECRET_KEY": "secreta"}), \
         patch("blueprints.tareas_programadas.enviar_email_racha_en_riesgo") as mock_riesgo:
        resp = client.post("/tareas/recordatorios-racha", headers={"X-Cron-Key": "secreta"})
        assert resp.status_code == 200
        assert "ya enviado" in resp.get_json()["mensaje"].lower()
        mock_riesgo.assert_not_called()


def test_avisa_a_quien_esta_en_riesgo_de_perder_la_racha(client, db):
    db.sembrar(("usuarios", "u1"), {
        "email": "u1@example.com",
        "racha": {"racha_actual": 5, "ultima_fecha": _fecha_hace(1)}
    })
    with patch.dict(os.environ, {"CRON_SECRET_KEY": "secreta"}), \
         patch("blueprints.tareas_programadas.enviar_email_racha_en_riesgo") as mock_riesgo, \
         patch("blueprints.tareas_programadas.enviar_email_reengagement") as mock_reengagement:
        resp = client.post("/tareas/recordatorios-racha", headers={"X-Cron-Key": "secreta"})
        assert resp.status_code == 200
        assert resp.get_json() == {"en_riesgo": 1, "reengagement": 0}
        mock_riesgo.assert_called_once_with("u1@example.com", 5, nombre="")
        mock_reengagement.assert_not_called()


def test_avisa_a_quien_cruza_un_umbral_de_inactividad(client, db):
    db.sembrar(("usuarios", "u1"), {
        "email": "u1@example.com",
        "racha": {"racha_actual": 0, "ultima_fecha": _fecha_hace(7)}
    })
    with patch.dict(os.environ, {"CRON_SECRET_KEY": "secreta"}), \
         patch("blueprints.tareas_programadas.enviar_email_racha_en_riesgo") as mock_riesgo, \
         patch("blueprints.tareas_programadas.enviar_email_reengagement") as mock_reengagement:
        resp = client.post("/tareas/recordatorios-racha", headers={"X-Cron-Key": "secreta"})
        assert resp.get_json() == {"en_riesgo": 0, "reengagement": 1}
        mock_reengagement.assert_called_once_with("u1@example.com", 7, nombre="")
        mock_riesgo.assert_not_called()


def test_no_avisa_a_quien_no_esta_en_riesgo_ni_en_un_umbral(client, db):
    db.sembrar(("usuarios", "u1"), {
        "email": "u1@example.com",
        "racha": {"racha_actual": 2, "ultima_fecha": _fecha_hace(4)}
    })
    with patch.dict(os.environ, {"CRON_SECRET_KEY": "secreta"}), \
         patch("blueprints.tareas_programadas.enviar_email_racha_en_riesgo") as mock_riesgo, \
         patch("blueprints.tareas_programadas.enviar_email_reengagement") as mock_reengagement:
        resp = client.post("/tareas/recordatorios-racha", headers={"X-Cron-Key": "secreta"})
        assert resp.get_json() == {"en_riesgo": 0, "reengagement": 0}
        mock_riesgo.assert_not_called()
        mock_reengagement.assert_not_called()


def test_ignora_usuarios_sin_email_o_sin_racha(client, db):
    db.sembrar(("usuarios", "sin_email"), {"racha": {"racha_actual": 5, "ultima_fecha": _fecha_hace(1)}})
    db.sembrar(("usuarios", "sin_racha"), {"email": "x@example.com"})
    with patch.dict(os.environ, {"CRON_SECRET_KEY": "secreta"}), \
         patch("blueprints.tareas_programadas.enviar_email_racha_en_riesgo") as mock_riesgo, \
         patch("blueprints.tareas_programadas.enviar_email_reengagement") as mock_reengagement:
        resp = client.post("/tareas/recordatorios-racha", headers={"X-Cron-Key": "secreta"})
        assert resp.get_json() == {"en_riesgo": 0, "reengagement": 0}
        mock_riesgo.assert_not_called()
        mock_reengagement.assert_not_called()


# ============================================================
# /tareas/recordatorios-prueba
# ============================================================

def _prueba_fin_en(dias):
    return (date.today() + timedelta(days=dias)).isoformat() + "T00:00:00"


def test_recordatorios_prueba_sin_clave_devuelve_401(client):
    with patch.dict(os.environ, {}, clear=False):
        os.environ.pop("CRON_SECRET_KEY", None)
        resp = client.post("/tareas/recordatorios-prueba", headers={"X-Cron-Key": "lo-que-sea"})
        assert resp.status_code == 401


def test_recordatorios_prueba_ya_enviado_hoy_no_repite(client, db):
    db.sembrar(("usuarios", "u1"), {
        "email": "u1@example.com",
        "suscripciones": {"AGE": {"plan": "gratis", "prueba_fin": _prueba_fin_en(2)}},
    })
    db.sembrar(("config", "cron_recordatorios_prueba_ultimo_envio"), {"fecha": date.today().isoformat()})
    with patch.dict(os.environ, {"CRON_SECRET_KEY": "secreta"}), \
         patch("blueprints.tareas_programadas.enviar_email_prueba_terminando") as mock_terminando:
        resp = client.post("/tareas/recordatorios-prueba", headers={"X-Cron-Key": "secreta"})
        assert resp.status_code == 200
        assert "ya enviado" in resp.get_json()["mensaje"].lower()
        mock_terminando.assert_not_called()


def test_avisa_a_quien_le_quedan_2_dias_de_prueba(client, db):
    db.sembrar(("usuarios", "u1"), {
        "email": "u1@example.com",
        "suscripciones": {"AGE": {"plan": "gratis", "prueba_fin": _prueba_fin_en(2)}},
    })
    with patch.dict(os.environ, {"CRON_SECRET_KEY": "secreta"}), \
         patch("blueprints.tareas_programadas.enviar_email_prueba_terminando") as mock_terminando, \
         patch("blueprints.tareas_programadas.enviar_email_prueba_terminada") as mock_terminada:
        resp = client.post("/tareas/recordatorios-prueba", headers={"X-Cron-Key": "secreta"})
        assert resp.status_code == 200
        assert resp.get_json() == {"terminando": 1, "terminada": 0}
        mock_terminando.assert_called_once_with("u1@example.com", 2, nombre="", oposicion_nombre="Cuerpo General Administrativo del Estado (AGE, C1)")
        mock_terminada.assert_not_called()


def test_avisa_a_quien_la_prueba_termino_ayer(client, db):
    db.sembrar(("usuarios", "u1"), {
        "email": "u1@example.com",
        "suscripciones": {"AGE": {"plan": "gratis", "prueba_fin": _prueba_fin_en(-1)}},
    })
    with patch.dict(os.environ, {"CRON_SECRET_KEY": "secreta"}), \
         patch("blueprints.tareas_programadas.enviar_email_prueba_terminando") as mock_terminando, \
         patch("blueprints.tareas_programadas.enviar_email_prueba_terminada") as mock_terminada:
        resp = client.post("/tareas/recordatorios-prueba", headers={"X-Cron-Key": "secreta"})
        assert resp.get_json() == {"terminando": 0, "terminada": 1}
        mock_terminada.assert_called_once_with("u1@example.com", nombre="", oposicion_nombre="Cuerpo General Administrativo del Estado (AGE, C1)")
        mock_terminando.assert_not_called()


def test_no_avisa_si_ya_paga_por_otra_oposicion(client, db):
    # Bug real (25/08/2026, auditoría): quien ya paga Premium/Básico en OTRA
    # oposición seguía recibiendo el email de fin de prueba con el texto
    # fijo "tu cuenta ha quedado bloqueada", información falsa -- su cuenta
    # sigue con acceso completo por la oposición que sí paga. Mismo criterio
    # que ya usa el frontend (tiene_plan_de_pago_activo) para no mostrarle
    # ningún aviso de prueba.
    db.sembrar(("usuarios", "u1"), {
        "email": "u1@example.com",
        "suscripciones": {
            "AGE": {"plan": "premium", "subscription_status": "active"},
            "GACE": {"plan": "gratis", "prueba_fin": _prueba_fin_en(-1)},
        },
    })
    with patch.dict(os.environ, {"CRON_SECRET_KEY": "secreta"}), \
         patch("blueprints.tareas_programadas.enviar_email_prueba_terminando") as mock_terminando, \
         patch("blueprints.tareas_programadas.enviar_email_prueba_terminada") as mock_terminada:
        resp = client.post("/tareas/recordatorios-prueba", headers={"X-Cron-Key": "secreta"})
        assert resp.get_json() == {"terminando": 0, "terminada": 0}
        mock_terminando.assert_not_called()
        mock_terminada.assert_not_called()


def test_avisa_por_cada_oposicion_cuya_prueba_cruce_el_umbral(client, db):
    # Cada oposición tiene su propia prueba independiente -- si dos cruzan
    # el mismo umbral el mismo día, se avisa una vez por cada una.
    db.sembrar(("usuarios", "u1"), {
        "email": "u1@example.com",
        "suscripciones": {
            "AGE": {"plan": "gratis", "prueba_fin": _prueba_fin_en(2)},
            "GACE": {"plan": "gratis", "prueba_fin": _prueba_fin_en(2)},
        },
    })
    with patch.dict(os.environ, {"CRON_SECRET_KEY": "secreta"}), \
         patch("blueprints.tareas_programadas.enviar_email_prueba_terminando") as mock_terminando, \
         patch("blueprints.tareas_programadas.enviar_email_prueba_terminada") as mock_terminada:
        resp = client.post("/tareas/recordatorios-prueba", headers={"X-Cron-Key": "secreta"})
        assert resp.get_json() == {"terminando": 2, "terminada": 0}
        assert mock_terminando.call_count == 2
        mock_terminada.assert_not_called()


def test_no_avisa_a_quien_ya_tiene_plan_de_pago_en_esa_oposicion(client, db):
    db.sembrar(("usuarios", "u1"), {
        "email": "u1@example.com",
        "suscripciones": {"AGE": {"plan": "basico", "subscription_status": "active", "prueba_fin": _prueba_fin_en(2)}},
    })
    with patch.dict(os.environ, {"CRON_SECRET_KEY": "secreta"}), \
         patch("blueprints.tareas_programadas.enviar_email_prueba_terminando") as mock_terminando, \
         patch("blueprints.tareas_programadas.enviar_email_prueba_terminada") as mock_terminada:
        resp = client.post("/tareas/recordatorios-prueba", headers={"X-Cron-Key": "secreta"})
        assert resp.get_json() == {"terminando": 0, "terminada": 0}
        mock_terminando.assert_not_called()
        mock_terminada.assert_not_called()


def test_no_avisa_fuera_de_los_dias_exactos(client, db):
    db.sembrar(("usuarios", "u1"), {
        "email": "u1@example.com",
        "suscripciones": {"AGE": {"plan": "gratis", "prueba_fin": _prueba_fin_en(5)}},
    })
    with patch.dict(os.environ, {"CRON_SECRET_KEY": "secreta"}), \
         patch("blueprints.tareas_programadas.enviar_email_prueba_terminando") as mock_terminando, \
         patch("blueprints.tareas_programadas.enviar_email_prueba_terminada") as mock_terminada:
        resp = client.post("/tareas/recordatorios-prueba", headers={"X-Cron-Key": "secreta"})
        assert resp.get_json() == {"terminando": 0, "terminada": 0}
        mock_terminando.assert_not_called()
        mock_terminada.assert_not_called()


def test_ignora_usuarios_sin_email_o_sin_prueba_fin(client, db):
    db.sembrar(("usuarios", "sin_email"), {"suscripciones": {"AGE": {"plan": "gratis", "prueba_fin": _prueba_fin_en(2)}}})
    db.sembrar(("usuarios", "sin_prueba"), {"email": "x@example.com", "suscripciones": {"AGE": {"plan": "gratis"}}})
    with patch.dict(os.environ, {"CRON_SECRET_KEY": "secreta"}), \
         patch("blueprints.tareas_programadas.enviar_email_prueba_terminando") as mock_terminando, \
         patch("blueprints.tareas_programadas.enviar_email_prueba_terminada") as mock_terminada:
        resp = client.post("/tareas/recordatorios-prueba", headers={"X-Cron-Key": "secreta"})
        assert resp.get_json() == {"terminando": 0, "terminada": 0}
        mock_terminando.assert_not_called()
        mock_terminada.assert_not_called()


# ============================================================
# /tareas/recordatorios-activacion
# ============================================================

def _registrado_hace(dias):
    return (datetime.utcnow() - timedelta(days=dias)).isoformat()


def test_recordatorios_activacion_sin_clave_devuelve_401(client):
    with patch.dict(os.environ, {}, clear=False):
        os.environ.pop("CRON_SECRET_KEY", None)
        resp = client.post("/tareas/recordatorios-activacion", headers={"X-Cron-Key": "lo-que-sea"})
        assert resp.status_code == 401


def test_recordatorios_activacion_ya_enviado_hoy_no_repite(client, db):
    db.sembrar(("usuarios", "u1"), {
        "email": "u1@example.com",
        "suscripciones": {},
        "fecha_creacion": _registrado_hace(2),
    })
    db.sembrar(("config", "cron_recordatorios_activacion_ultimo_envio"), {"fecha": date.today().isoformat()})
    with patch.dict(os.environ, {"CRON_SECRET_KEY": "secreta"}), \
         patch("blueprints.tareas_programadas.enviar_email_activar_oposicion") as mock_activar:
        resp = client.post("/tareas/recordatorios-activacion", headers={"X-Cron-Key": "secreta"})
        assert resp.status_code == 200
        assert "ya enviado" in resp.get_json()["mensaje"].lower()
        mock_activar.assert_not_called()


def test_avisa_a_quien_cruza_un_umbral_sin_ninguna_oposicion_activada(client, db):
    db.sembrar(("usuarios", "u1"), {
        "email": "u1@example.com",
        "nombre": "Virginia",
        "suscripciones": {},
        "fecha_creacion": _registrado_hace(2),
    })
    with patch.dict(os.environ, {"CRON_SECRET_KEY": "secreta"}), \
         patch("blueprints.tareas_programadas.enviar_email_activar_oposicion") as mock_activar:
        resp = client.post("/tareas/recordatorios-activacion", headers={"X-Cron-Key": "secreta"})
        assert resp.status_code == 200
        assert resp.get_json() == {"avisados": 1}
        mock_activar.assert_called_once_with("u1@example.com", nombre="Virginia")


def test_no_avisa_a_quien_ya_activo_alguna_oposicion(client, db):
    db.sembrar(("usuarios", "u1"), {
        "email": "u1@example.com",
        "suscripciones": {"AGE": {"plan": "gratis", "prueba_fin": None}},
        "fecha_creacion": _registrado_hace(2),
    })
    with patch.dict(os.environ, {"CRON_SECRET_KEY": "secreta"}), \
         patch("blueprints.tareas_programadas.enviar_email_activar_oposicion") as mock_activar:
        resp = client.post("/tareas/recordatorios-activacion", headers={"X-Cron-Key": "secreta"})
        assert resp.get_json() == {"avisados": 0}
        mock_activar.assert_not_called()


def test_no_avisa_fuera_de_los_dias_exactos_de_activacion(client, db):
    db.sembrar(("usuarios", "u1"), {
        "email": "u1@example.com",
        "suscripciones": {},
        "fecha_creacion": _registrado_hace(4),
    })
    with patch.dict(os.environ, {"CRON_SECRET_KEY": "secreta"}), \
         patch("blueprints.tareas_programadas.enviar_email_activar_oposicion") as mock_activar:
        resp = client.post("/tareas/recordatorios-activacion", headers={"X-Cron-Key": "secreta"})
        assert resp.get_json() == {"avisados": 0}
        mock_activar.assert_not_called()


def test_avisa_dos_veces_en_la_primera_semana_si_sigue_sin_activar(client, db):
    # Las dos llamadas simulan dos ejecuciones del cron en DÍAS REALES
    # distintos (4 días de diferencia) -- hace falta mockear date.today()
    # para que la guarda de "ya enviado hoy" (25/08/2026, bug real
    # corregido) no bloquee la segunda como si fuera un redisparo del mismo
    # día.
    db.sembrar(("usuarios", "u1"), {"email": "u1@example.com", "suscripciones": {}, "fecha_creacion": datetime(2026, 1, 8).isoformat()})
    with patch.dict(os.environ, {"CRON_SECRET_KEY": "secreta"}), \
         patch("blueprints.tareas_programadas.enviar_email_activar_oposicion") as mock_activar, \
         patch("blueprints.tareas_programadas.date") as mock_date:
        mock_date.today.return_value = date(2026, 1, 10)  # 2 días desde el registro
        resp = client.post("/tareas/recordatorios-activacion", headers={"X-Cron-Key": "secreta"})
        assert resp.get_json() == {"avisados": 1}

        mock_date.today.return_value = date(2026, 1, 14)  # 6 días desde el registro
        resp = client.post("/tareas/recordatorios-activacion", headers={"X-Cron-Key": "secreta"})
        assert resp.get_json() == {"avisados": 1}

        assert mock_activar.call_count == 2


def test_ignora_usuarios_sin_email_o_sin_fecha_de_creacion(client, db):
    db.sembrar(("usuarios", "sin_email"), {"suscripciones": {}, "fecha_creacion": _registrado_hace(2)})
    db.sembrar(("usuarios", "sin_fecha"), {"email": "x@example.com", "suscripciones": {}})
    with patch.dict(os.environ, {"CRON_SECRET_KEY": "secreta"}), \
         patch("blueprints.tareas_programadas.enviar_email_activar_oposicion") as mock_activar:
        resp = client.post("/tareas/recordatorios-activacion", headers={"X-Cron-Key": "secreta"})
        assert resp.get_json() == {"avisados": 0}
        mock_activar.assert_not_called()


# ---------- Vigilancia de gasto en IA ----------
def _mes_actual():
    return date.today().strftime("%Y-%m")


def test_vigilar_gasto_ia_sin_clave_401(client, db):
    with patch.dict(os.environ, {"CRON_SECRET_KEY": "secreta"}):
        resp = client.post("/tareas/vigilar-gasto-ia", headers={"X-Cron-Key": "incorrecta"})
        assert resp.status_code == 401


def test_vigilar_gasto_ia_primer_run_no_avisa_solo_guarda_foto(client, db):
    # Sin ninguna foto previa no hay "gasto de hoy" que calcular todavía --
    # se guarda la referencia y se sale sin mandar ningún correo.
    db.sembrar(("usuarios", "u1"), {"email": "u1@x.com", "coste_ia": {_mes_actual(): {"coste": 5.0}}})
    with patch.dict(os.environ, {"CRON_SECRET_KEY": "secreta"}), \
         patch("blueprints.tareas_programadas.enviar_email_alerta_coste_ia") as mock_alerta:
        resp = client.post("/tareas/vigilar-gasto-ia", headers={"X-Cron-Key": "secreta"})
    assert resp.status_code == 200
    datos = resp.get_json()
    assert datos["gasto_hoy"] is None
    assert datos["aviso_enviado"] is False
    mock_alerta.assert_not_called()
    estado = db.leer(("config", "coste_ia_alerta"))
    assert estado["total_acumulado_mes"] == 5.0


# Fecha fija (día 15, lejos de cualquier borde de mes) para las dos pruebas
# de abajo: usaban date.today() - timedelta(days=1) como "foto de ayer", lo
# que las hacía fallar en falso cada día 1 de mes (ayer cae en el mes
# anterior, y el código -- correctamente -- descarta la comparación al ver
# que la foto previa es de otro mes). Fijar "hoy" evita depender del día real
# de ejecución.
_HOY_FIJO = date(2026, 1, 15)


def test_vigilar_gasto_ia_pico_respecto_a_la_media_avisa(client, db):
    mes_fijo = _HOY_FIJO.strftime("%Y-%m")
    db.sembrar(("usuarios", "u1"), {"email": "u1@x.com", "coste_ia": {mes_fijo: {"coste": 20.0}}})
    db.sembrar(("config", "coste_ia_alerta"), {
        "fecha": (_HOY_FIJO - timedelta(days=1)).isoformat(),
        "total_acumulado_mes": 10.0,
        "historial": [0.2, 0.3, 0.25],
    })
    with patch.dict(os.environ, {"CRON_SECRET_KEY": "secreta"}), \
         patch("blueprints.tareas_programadas.enviar_email_alerta_coste_ia") as mock_alerta, \
         patch("blueprints.tareas_programadas.date") as mock_date, \
         patch("blueprints.tareas_programadas.datetime") as mock_datetime, \
         patch("coste_ia.datetime") as mock_datetime_coste:
        mock_date.today.return_value = _HOY_FIJO
        mock_datetime.utcnow.return_value = datetime(_HOY_FIJO.year, _HOY_FIJO.month, _HOY_FIJO.day)
        mock_datetime_coste.utcnow.return_value = datetime(_HOY_FIJO.year, _HOY_FIJO.month, _HOY_FIJO.day)
        resp = client.post("/tareas/vigilar-gasto-ia", headers={"X-Cron-Key": "secreta"})
    assert resp.status_code == 200
    datos = resp.get_json()
    assert datos["gasto_hoy"] == 10.0  # 20.0 - 10.0
    assert datos["aviso_enviado"] is True
    mock_alerta.assert_called_once()
    args = mock_alerta.call_args.args
    assert args[1] == 10.0


def test_vigilar_gasto_ia_por_debajo_del_minimo_no_avisa(client, db):
    mes_fijo = _HOY_FIJO.strftime("%Y-%m")
    db.sembrar(("usuarios", "u1"), {"email": "u1@x.com", "coste_ia": {mes_fijo: {"coste": 10.3}}})
    db.sembrar(("config", "coste_ia_alerta"), {
        "fecha": (_HOY_FIJO - timedelta(days=1)).isoformat(),
        "total_acumulado_mes": 10.0,
        "historial": [0.01, 0.02],
    })
    with patch.dict(os.environ, {"CRON_SECRET_KEY": "secreta"}), \
         patch("blueprints.tareas_programadas.enviar_email_alerta_coste_ia") as mock_alerta, \
         patch("blueprints.tareas_programadas.date") as mock_date, \
         patch("blueprints.tareas_programadas.datetime") as mock_datetime, \
         patch("coste_ia.datetime") as mock_datetime_coste:
        mock_date.today.return_value = _HOY_FIJO
        mock_datetime.utcnow.return_value = datetime(_HOY_FIJO.year, _HOY_FIJO.month, _HOY_FIJO.day)
        mock_datetime_coste.utcnow.return_value = datetime(_HOY_FIJO.year, _HOY_FIJO.month, _HOY_FIJO.day)
        resp = client.post("/tareas/vigilar-gasto-ia", headers={"X-Cron-Key": "secreta"})
    assert resp.get_json()["aviso_enviado"] is False
    mock_alerta.assert_not_called()


def test_vigilar_gasto_ia_ya_comprobado_hoy_no_repite(client, db):
    db.sembrar(("usuarios", "u1"), {"email": "u1@x.com", "coste_ia": {_mes_actual(): {"coste": 50.0}}})
    db.sembrar(("config", "coste_ia_alerta"), {
        "fecha": date.today().isoformat(),
        "total_acumulado_mes": 1.0,
        "historial": [0.1],
    })
    with patch.dict(os.environ, {"CRON_SECRET_KEY": "secreta"}), \
         patch("blueprints.tareas_programadas.enviar_email_alerta_coste_ia") as mock_alerta:
        resp = client.post("/tareas/vigilar-gasto-ia", headers={"X-Cron-Key": "secreta"})
    assert resp.status_code == 200
    assert "ya comprobado" in resp.get_json()["mensaje"].lower()
    mock_alerta.assert_not_called()


def test_vigilar_gasto_ia_rollover_de_mes_no_avisa(client, db):
    # La foto de ayer era de un mes distinto (el total del mes se reinicia a
    # 0 cada mes) -- la diferencia no significa "gasto de hoy" en absoluto.
    db.sembrar(("usuarios", "u1"), {"email": "u1@x.com", "coste_ia": {_mes_actual(): {"coste": 0.5}}})
    db.sembrar(("config", "coste_ia_alerta"), {
        "fecha": "2020-01-31", "total_acumulado_mes": 40.0, "historial": [1.0],
    })
    with patch.dict(os.environ, {"CRON_SECRET_KEY": "secreta"}), \
         patch("blueprints.tareas_programadas.enviar_email_alerta_coste_ia") as mock_alerta:
        resp = client.post("/tareas/vigilar-gasto-ia", headers={"X-Cron-Key": "secreta"})
    assert resp.get_json()["gasto_hoy"] is None
    mock_alerta.assert_not_called()


# ============================================================
# /tareas/vigilar-boe -- nunca publica nada solo, solo deja propuestas/avisos
# pendientes de revisión (ver vigilancia_boe.py + blueprints/admin.py)
# ============================================================
def test_vigilar_boe_sin_clave_devuelve_401(client):
    with patch.dict(os.environ, {}, clear=False):
        os.environ.pop("CRON_SECRET_KEY", None)
        resp = client.post("/tareas/vigilar-boe", headers={"X-Cron-Key": "lo-que-sea"})
        assert resp.status_code == 401


def test_vigilar_boe_con_clave_incorrecta_devuelve_401(client):
    with patch.dict(os.environ, {"CRON_SECRET_KEY": "secreta"}):
        resp = client.post("/tareas/vigilar-boe", headers={"X-Cron-Key": "incorrecta"})
        assert resp.status_code == 401


def test_vigilar_boe_llama_a_las_tres_comprobaciones_y_devuelve_los_totales(client, db):
    with patch.dict(os.environ, {"CRON_SECRET_KEY": "secreta"}), \
         patch("blueprints.tareas_programadas.detectar_avisos_oficiales", return_value=2) as mock_avisos, \
         patch("blueprints.tareas_programadas.detectar_avisos_inap", return_value=0) as mock_avisos_inap, \
         patch("blueprints.tareas_programadas.detectar_avisos_justicia_web", return_value=0), \
         patch("blueprints.tareas_programadas.detectar_cambios_leyes_vigiladas", return_value=1) as mock_cambios, \
         patch("blueprints.tareas_programadas.verificar_bloque_temas_referenciados", return_value=[{"oposicion": "AGE", "bloque_id": "bloque_01", "tema_id": "tema_01"}]) as mock_salud, \
         patch("blueprints.tareas_programadas.enviar_email_alerta_avisos_oficiales_pendientes") as mock_alerta:
        resp = client.post("/tareas/vigilar-boe", headers={"X-Cron-Key": "secreta"})
    assert resp.status_code == 200
    assert resp.get_json() == {"avisos_creados": 2, "cambios_propuestos": 1, "temas_faltantes": 1}
    mock_avisos.assert_called_once_with(db)
    mock_avisos_inap.assert_called_once_with(db)
    mock_cambios.assert_called_once_with(db)
    mock_salud.assert_called_once_with(db)
    mock_alerta.assert_called_once_with("test@example.com", 2, 2, 0)


def test_vigilar_boe_sin_avisos_nuevos_no_manda_alerta(client, db):
    with patch.dict(os.environ, {"CRON_SECRET_KEY": "secreta"}), \
         patch("blueprints.tareas_programadas.detectar_avisos_oficiales", return_value=0), \
         patch("blueprints.tareas_programadas.detectar_avisos_inap", return_value=0), \
         patch("blueprints.tareas_programadas.detectar_avisos_justicia_web", return_value=0), \
         patch("blueprints.tareas_programadas.detectar_cambios_leyes_vigiladas", return_value=0), \
         patch("blueprints.tareas_programadas.verificar_bloque_temas_referenciados", return_value=[]), \
         patch("blueprints.tareas_programadas.enviar_email_alerta_avisos_oficiales_pendientes") as mock_alerta:
        resp = client.post("/tareas/vigilar-boe", headers={"X-Cron-Key": "secreta"})
    assert resp.status_code == 200
    mock_alerta.assert_not_called()


def test_vigilar_boe_usa_admin_alert_email_si_esta_configurado(client, db):
    with patch.dict(os.environ, {"CRON_SECRET_KEY": "secreta", "ADMIN_ALERT_EMAIL": "borja@example.com"}), \
         patch("blueprints.tareas_programadas.detectar_avisos_oficiales", return_value=1), \
         patch("blueprints.tareas_programadas.detectar_avisos_inap", return_value=2), \
         patch("blueprints.tareas_programadas.detectar_avisos_justicia_web", return_value=0), \
         patch("blueprints.tareas_programadas.detectar_cambios_leyes_vigiladas", return_value=0), \
         patch("blueprints.tareas_programadas.verificar_bloque_temas_referenciados", return_value=[]), \
         patch("blueprints.tareas_programadas.enviar_email_alerta_avisos_oficiales_pendientes") as mock_alerta:
        resp = client.post("/tareas/vigilar-boe", headers={"X-Cron-Key": "secreta"})
    assert resp.status_code == 200
    assert resp.get_json()["avisos_creados"] == 3
    mock_alerta.assert_called_once_with("borja@example.com", 3, 1, 2)




# ---- Fallos a medias: un reintento nunca repite el aviso a quien ya lo recibió


def _dos_usuarios_en_riesgo(db):
    for uid in ("u1", "u2"):
        db.sembrar(("usuarios", uid), {
            "email": f"{uid}@example.com",
            "racha": {"racha_actual": 5, "ultima_fecha": _fecha_hace(1)},
        })


def test_si_un_usuario_falla_el_resto_se_procesa_y_la_respuesta_es_500(client, db):
    _dos_usuarios_en_riesgo(db)

    def _envia(email, racha, nombre=""):
        if email == "u1@example.com":
            raise RuntimeError("Brevo caído")

    with patch.dict(os.environ, {"CRON_SECRET_KEY": "secreta"}), \
         patch("blueprints.tareas_programadas.enviar_email_racha_en_riesgo", side_effect=_envia) as mock_riesgo:
        resp = client.post("/tareas/recordatorios-racha", headers={"X-Cron-Key": "secreta"})

    assert resp.status_code == 500  # GitHub Actions marca el cron como fallido (y curl reintenta)
    assert resp.get_json()["usuarios_con_error"] == 1
    assert mock_riesgo.call_count == 2  # el fallo de u1 no impidió avisar a u2
    guarda = db.leer(("config", "cron_recordatorios_racha_ultimo_envio"))
    assert guarda["completo"] is False  # no se da el día por hecho
    assert guarda["enviados"] == ["u2"]


def test_el_reintento_solo_avisa_a_quien_no_lo_recibio(client, db):
    _dos_usuarios_en_riesgo(db)
    # Primera ejecución a medias: u2 ya recibió su aviso, u1 falló.
    db.sembrar(("config", "cron_recordatorios_racha_ultimo_envio"),
               {"fecha": date.today().isoformat(), "completo": False, "enviados": ["u2"]})

    with patch.dict(os.environ, {"CRON_SECRET_KEY": "secreta"}), \
         patch("blueprints.tareas_programadas.enviar_email_racha_en_riesgo") as mock_riesgo:
        resp = client.post("/tareas/recordatorios-racha", headers={"X-Cron-Key": "secreta"})

    assert resp.status_code == 200
    mock_riesgo.assert_called_once_with("u1@example.com", 5, nombre="")  # u2 NO repite
    assert db.leer(("config", "cron_recordatorios_racha_ultimo_envio"))["completo"] is True


def test_tras_completarse_el_dia_no_se_vuelve_a_ejecutar(client, db):
    _dos_usuarios_en_riesgo(db)
    with patch.dict(os.environ, {"CRON_SECRET_KEY": "secreta"}), \
         patch("blueprints.tareas_programadas.enviar_email_racha_en_riesgo") as mock_riesgo:
        client.post("/tareas/recordatorios-racha", headers={"X-Cron-Key": "secreta"})
        segunda = client.post("/tareas/recordatorios-racha", headers={"X-Cron-Key": "secreta"})

    assert mock_riesgo.call_count == 2
    assert "ya enviado" in segunda.get_json()["mensaje"].lower()


def test_activacion_tambien_aisla_el_fallo_de_un_usuario(client, db):
    for uid in ("a1", "a2"):
        db.sembrar(("usuarios", uid), {
            "email": f"{uid}@example.com",
            "fecha_creacion": (datetime.now() - timedelta(days=2)).isoformat(),
        })

    def _envia(email, nombre=""):
        if email == "a1@example.com":
            raise RuntimeError("fallo")

    with patch.dict(os.environ, {"CRON_SECRET_KEY": "secreta"}), \
         patch("blueprints.tareas_programadas.enviar_email_activar_oposicion", side_effect=_envia) as mock_envio:
        resp = client.post("/tareas/recordatorios-activacion", headers={"X-Cron-Key": "secreta"})

    assert resp.status_code == 500
    assert mock_envio.call_count == 2
    assert db.leer(("config", "cron_recordatorios_activacion_ultimo_envio"))["enviados"] == ["a2"]


# ============================================================
# /tareas/recordatorios-primeros-dias
# ============================================================

def _lanzar_primeros_dias(client):
    with patch.dict(os.environ, {"CRON_SECRET_KEY": "secreta"}), \
         patch("blueprints.tareas_programadas.enviar_email_primeros_pasos") as mock_email:
        resp = client.post("/tareas/recordatorios-primeros-dias", headers={"X-Cron-Key": "secreta"})
    return resp, mock_email


def _usuario_primeros_dias(db, uid="u1", dias=1, subs=None, **extra):
    db.sembrar(("usuarios", uid), {
        "email": f"{uid}@example.com", "nombre": "Ana", "fecha_creacion": _registrado_hace(dias),
        "suscripciones": {"GACE": {"plan": "gratis", "prueba_fin": "2027-01-01"}} if subs is None else subs, **extra})


def test_primeros_dias_sin_clave_devuelve_401(client):
    with patch.dict(os.environ, {}, clear=False):
        os.environ.pop("CRON_SECRET_KEY", None)
        resp = client.post("/tareas/recordatorios-primeros-dias", headers={"X-Cron-Key": "x"})
    assert resp.status_code == 401


def test_primeros_dias_dia_1_sin_ningun_test_invita_al_primer_test(client, db):
    _usuario_primeros_dias(db, dias=1)
    resp, mock_email = _lanzar_primeros_dias(client)
    assert resp.get_json() == {"avisados": 1}
    args, kw = mock_email.call_args
    assert args == ("u1@example.com", 1, False) and kw["nombre"] == "Ana" and "GACE" in kw["oposicion_nombre"]


def test_primeros_dias_dia_3_con_test_hecho_manda_la_variante_de_repasar_fallos(client, db):
    _usuario_primeros_dias(db, dias=3)
    db.sembrar(("usuarios", "u1", "tests", "t1"), {"estado": "finalizado", "fecha": _registrado_hace(2)})
    resp, mock_email = _lanzar_primeros_dias(client)
    assert resp.get_json() == {"avisados": 1}
    assert mock_email.call_args.args == ("u1@example.com", 3, True)


def test_primeros_dias_no_avisa_fuera_de_los_dias_ni_sin_oposicion_ni_a_quien_paga(client, db):
    _usuario_primeros_dias(db, "u_dia2", dias=2)
    _usuario_primeros_dias(db, "u_sin_op", dias=1, subs={})
    _usuario_primeros_dias(db, "u_paga", dias=1, subs={"AGE": {
        "plan": "premium", "stripe_subscription_id": "sub_1", "subscription_status": "active"}})
    resp, mock_email = _lanzar_primeros_dias(client)
    assert resp.get_json() == {"avisados": 0}
    mock_email.assert_not_called()


def test_primeros_dias_un_test_sin_terminar_no_cuenta_como_hecho(client, db):
    _usuario_primeros_dias(db, dias=1)
    db.sembrar(("usuarios", "u1", "tests", "t1"), {"estado": "en_progreso", "fecha": _registrado_hace(0)})
    resp, mock_email = _lanzar_primeros_dias(client)
    assert mock_email.call_args.args[2] is False


def test_primeros_dias_ya_enviado_hoy_no_repite(client, db):
    _usuario_primeros_dias(db, dias=1)
    db.sembrar(("config", "cron_recordatorios_primeros_dias_ultimo_envio"), {"fecha": date.today().isoformat()})
    resp, mock_email = _lanzar_primeros_dias(client)
    assert "ya enviado" in resp.get_json()["mensaje"].lower()
    mock_email.assert_not_called()


def test_primeros_pasos_no_llega_a_cuentas_que_solo_tienen_oposiciones_privadas(db):
    from datetime import date, timedelta

    ayer = (date.today() - timedelta(days=1)).isoformat() + "T10:00:00"
    db.sembrar(("usuarios", "p1"), {"email": "p1@x.com", "fecha_creacion": ayer, "suscripciones": {"AUXILIAR_ROZAS": {"plan": "gratis"}}})
    db.sembrar(("usuarios", "p2"), {"email": "p2@x.com", "fecha_creacion": ayer, "suscripciones": {"AGE": {"plan": "gratis"}}})
    from blueprints import tareas_programadas as tp

    with patch("blueprints.tareas_programadas.enviar_email_primeros_pasos") as mock_email:
        enviados = [tp._recordatorio_primeros_dias_usuario(db.collection("usuarios").document(uid).get(), date.today()) for uid in ("p1", "p2")]
    assert enviados == [False, True] and mock_email.call_count == 1
