"""GET /widget-stats: tres cifras anónimas con caché de una hora, y guardado de la última visita."""
from datetime import datetime, timedelta
from unittest.mock import MagicMock, patch

import pytest

import widget_stats
from blueprints import widget_stats as bp_widget
from registro_progreso_usuario import _visita_por_renovar, inicializar_estadisticas_usuario


def hace(**kw):
    return (datetime.utcnow() - timedelta(**kw)).isoformat()


def sub(plan="premium", stripe="sub_1", estado="active"):
    return {"plan": plan, "stripe_subscription_id": stripe, "subscription_status": estado}


@pytest.fixture(autouse=True)
def _reset(monkeypatch):
    monkeypatch.setattr(bp_widget, "_ultimo_bueno", None)
    # por defecto nadie es admin (sin llamar a Firebase Auth de verdad)
    monkeypatch.setattr(widget_stats, "_es_cuenta_admin", lambda uid: False)


def sembrar(db):
    db.sembrar(("usuarios", "activo"), {"fecha_creacion": hace(days=10), "ultima_visita": hace(days=2),
                                        "suscripciones": {"AGE": sub(), "GACE": sub("basico", "sub_2")}})
    db.sembrar(("usuarios", "nuevo"), {"fecha_creacion": hace(hours=12), "ultima_visita": hace(hours=1)})
    db.sembrar(("usuarios", "inactivo"), {"fecha_creacion": hace(days=30), "ultima_visita": hace(days=10)})
    db.sembrar(("usuarios", "antiguo"), {"fecha_creacion": hace(days=20), "ultima_actividad": hace(days=3)})
    db.sembrar(("usuarios", "prueba"), {"fecha_creacion": hace(days=5), "ultima_visita": hace(days=1),
                                        "suscripciones": {"AGE": {"plan": "premium", "prueba_fin": hace(days=-2)}}})
    db.sembrar(("usuarios", "en_prueba_stripe"), {"fecha_creacion": hace(days=5), "suscripciones": {"AGE": sub(estado="trialing")}})
    db.sembrar(("usuarios", "regalado"), {"fecha_creacion": hace(days=5), "suscripciones": {"AGE": sub(stripe=None)}})
    db.sembrar(("usuarios", "admin"), {"fecha_creacion": hace(days=50), "suscripciones": {"AGE": sub()}})


def test_calcular_cuenta_registrados_activos_y_de_pago(db, monkeypatch):
    sembrar(db)
    monkeypatch.setattr(widget_stats, "_es_cuenta_admin", lambda uid: uid == "admin")
    r = widget_stats.calcular(db)
    assert r == {"registrados": 8,
                 # activo (visita hace 2 d), antiguo (solo ultima_actividad hace 3 d), prueba (visita hace 1 d, alta hace 5 d)
                 "activos_7d": 3,
                 # «activo» cuenta una sola vez aunque pague dos oposiciones; no cuentan trialing, sin Stripe ni admin
                 "de_pago": 1}


def test_registrado_hace_menos_de_un_dia_no_cuenta_como_activo(db):
    db.sembrar(("usuarios", "u"), {"fecha_creacion": hace(hours=23), "ultima_visita": hace(minutes=5)})
    assert widget_stats.calcular(db)["activos_7d"] == 0
    db.sembrar(("usuarios", "v"), {"fecha_creacion": hace(hours=25), "ultima_visita": hace(minutes=5)})
    assert widget_stats.calcular(db)["activos_7d"] == 1


def test_la_ruta_devuelve_solo_las_tres_cifras_enteras(client, db):
    sembrar(db)
    r = client.get("/widget-stats")
    assert r.status_code == 200
    cuerpo = r.get_json()
    assert set(cuerpo) == {"registrados", "activos_7d", "de_pago"}
    assert all(isinstance(v, int) for v in cuerpo.values())
    assert "max-age=3600" in r.headers["Cache-Control"]
    # nada personal en la respuesta
    texto = r.get_data(as_text=True)
    for dato in ("activo", "admin", "@", "uid", "email"):
        assert dato not in texto.replace("activos_7d", "")


def test_la_ruta_cachea_una_hora_y_se_recalcula_al_limpiar_la_cache(client, db):
    from utils import _limpiar_cache_temario
    db.sembrar(("usuarios", "a"), {"fecha_creacion": hace(days=10), "ultima_visita": hace(days=1)})
    assert client.get("/widget-stats").get_json()["registrados"] == 1
    db.sembrar(("usuarios", "b"), {"fecha_creacion": hace(days=10)})
    assert client.get("/widget-stats").get_json()["registrados"] == 1  # caché
    _limpiar_cache_temario()
    assert client.get("/widget-stats").get_json()["registrados"] == 2


def test_si_firestore_falla_sirve_el_ultimo_valor_bueno_o_503(client, db):
    from utils import _limpiar_cache_temario
    with patch.object(widget_stats, "calcular", side_effect=RuntimeError("firestore caído")):
        assert client.get("/widget-stats").status_code == 503
    db.sembrar(("usuarios", "a"), {"fecha_creacion": hace(days=10)})
    assert client.get("/widget-stats").get_json()["registrados"] == 1
    _limpiar_cache_temario()
    with patch.object(widget_stats, "calcular", side_effect=RuntimeError("firestore caído")):
        r = client.get("/widget-stats")
    assert r.status_code == 200 and r.get_json()["registrados"] == 1


def test_una_comprobacion_de_admin_que_falla_cuenta_como_usuario_normal(monkeypatch):
    monkeypatch.undo()
    with patch.object(widget_stats.firebase_auth, "get_user", side_effect=RuntimeError("sin red")):
        assert widget_stats._es_cuenta_admin("x") is False
    admin = MagicMock(custom_claims={"admin": True})
    with patch.object(widget_stats.firebase_auth, "get_user", return_value=admin):
        assert widget_stats._es_cuenta_admin("x") is True


# ---- última visita ----
def test_se_guarda_la_ultima_visita_al_crear_la_cuenta_y_como_mucho_una_vez_por_hora(db):
    inicializar_estadisticas_usuario(db, "u1", email="u1@example.com", email_verificado=False)
    primera = db.leer(("usuarios", "u1"))["ultima_visita"]
    assert primera
    # menos de una hora después: no se reescribe
    inicializar_estadisticas_usuario(db, "u1", email="u1@example.com", email_verificado=False)
    assert db.leer(("usuarios", "u1"))["ultima_visita"] == primera
    # con una visita de hace más de una hora, sí
    db.sembrar(("usuarios", "u1"), {**db.leer(("usuarios", "u1")), "ultima_visita": hace(hours=2)})
    inicializar_estadisticas_usuario(db, "u1", email="u1@example.com", email_verificado=False)
    assert db.leer(("usuarios", "u1"))["ultima_visita"] > hace(hours=1)


def test_un_usuario_antiguo_sin_ultima_visita_empieza_a_guardarla(db):
    db.sembrar(("usuarios", "viejo"), {"email": "v@example.com", "suscripciones": {}, "fecha_creacion": hace(days=40)})
    inicializar_estadisticas_usuario(db, "viejo", email="v@example.com", email_verificado=False)
    assert db.leer(("usuarios", "viejo"))["ultima_visita"]


def test_visita_por_renovar():
    assert _visita_por_renovar(None) and _visita_por_renovar("basura")
    assert not _visita_por_renovar(hace(minutes=10))
    assert _visita_por_renovar(hace(hours=1, minutes=1))
