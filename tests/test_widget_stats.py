"""GET /widget-stats: estado del panda y recuentos anónimos con caché de cinco minutos; guardado de la última visita; imágenes."""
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
    assert {k: r[k] for k in ("estado", "registrados", "activos_7d", "de_pago")} == {"estado": "registro",  # «nuevo» se creó hace 12 h
                 "registrados": 8,
                 # activo (visita hace 2 d), antiguo (solo ultima_actividad hace 3 d), prueba (visita hace 1 d, alta hace 5 d)
                 "activos_7d": 3,
                 # «activo» cuenta una sola vez aunque pague dos oposiciones; no cuentan trialing, sin Stripe ni admin
                 "de_pago": 1}


def test_registrado_hace_menos_de_un_dia_no_cuenta_como_activo(db):
    db.sembrar(("usuarios", "u"), {"fecha_creacion": hace(hours=23), "ultima_visita": hace(minutes=5)})
    assert widget_stats.calcular(db)["activos_7d"] == 0
    db.sembrar(("usuarios", "v"), {"fecha_creacion": hace(hours=25), "ultima_visita": hace(minutes=5)})
    assert widget_stats.calcular(db)["activos_7d"] == 1


def test_la_ruta_devuelve_solo_el_estado_y_recuentos(client, db):
    sembrar(db)
    r = client.get("/widget-stats")
    assert r.status_code == 200
    cuerpo = r.get_json()
    cifras = ("registrados", "activos_7d", "de_pago", "nuevos_7d", "nuevos_7d_antes", "tests_7d", "sin_test", "pruebas_acaban")
    assert set(cuerpo) == {"estado", "altas_14d", "pendientes", *cifras}
    assert cuerpo["estado"] in widget_stats.ESTADOS
    assert all(isinstance(cuerpo[k], int) for k in cifras)
    assert len(cuerpo["altas_14d"]) == 14 and all(isinstance(n, int) for n in cuerpo["altas_14d"])
    assert set(cuerpo["pendientes"]) == {"avisos", "soporte", "reportes"}
    assert "max-age=300" in r.headers["Cache-Control"]
    # nada personal en la respuesta
    texto = r.get_data(as_text=True)
    for dato in ("inactivo", "antiguo", "en_prueba", "regalado", "admin", "@", "uid", "email"):
        assert dato not in texto


def test_la_ruta_cachea_cinco_minutos_y_se_recalcula_al_limpiar_la_cache(client, db):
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


# ---- estado ----
def estado(db, ahora=None):
    return widget_stats.calcular(db, ahora)["estado"]


DIA = datetime(2026, 12, 16, 11, 0)  # 12:00 en España (CET)


def haceA(ahora, **kw):
    return (ahora - timedelta(**kw)).isoformat()


def test_estado_reposo_de_dia_sin_nada(db):
    db.sembrar(("usuarios", "u"), {"fecha_creacion": haceA(DIA, days=9), "ultima_visita": haceA(DIA, hours=5)})
    assert estado(db, DIA) == "reposo"


def test_estado_visita_si_alguien_ha_entrado_en_la_ultima_hora(db):
    db.sembrar(("usuarios", "u"), {"fecha_creacion": haceA(DIA, days=9), "ultima_visita": haceA(DIA, minutes=20)})
    assert estado(db, DIA) == "visita"


def test_estado_registro_si_hay_una_cuenta_de_las_ultimas_24_horas(db):
    db.sembrar(("usuarios", "u"), {"fecha_creacion": haceA(DIA, hours=20), "ultima_visita": haceA(DIA, minutes=5)})
    assert estado(db, DIA) == "registro"  # gana a visita
    db.reset()
    db.sembrar(("usuarios", "u"), {"fecha_creacion": haceA(DIA, hours=25)})
    assert estado(db, DIA) == "reposo"


def test_estado_suscripcion_si_se_actualizo_un_pago_real_en_24_horas(db):
    reciente = {**sub(), "plan_updated_at": haceA(DIA, hours=3)}
    db.sembrar(("usuarios", "u"), {"fecha_creacion": haceA(DIA, hours=20), "suscripciones": {"AGE": reciente}})
    assert estado(db, DIA) == "suscripcion"  # gana a registro
    db.reset()
    antigua = {**sub(), "plan_updated_at": haceA(DIA, days=3)}
    db.sembrar(("usuarios", "u"), {"fecha_creacion": haceA(DIA, days=9), "suscripciones": {"AGE": antigua}})
    assert estado(db, DIA) == "reposo"


def test_estado_suscripcion_no_cuenta_cuentas_admin_ni_planes_sin_stripe(db, monkeypatch):
    monkeypatch.setattr(widget_stats, "_es_cuenta_admin", lambda uid: uid == "admin")
    db.sembrar(("usuarios", "admin"), {"fecha_creacion": haceA(DIA, days=90),
                                       "suscripciones": {"AGE": {**sub(), "plan_updated_at": haceA(DIA, hours=1)}}})
    db.sembrar(("usuarios", "regalo"), {"fecha_creacion": haceA(DIA, days=90),
                                        "suscripciones": {"AGE": {**sub(stripe=None), "plan_updated_at": haceA(DIA, hours=1)}}})
    assert estado(db, DIA) == "reposo"


@pytest.mark.parametrize("coleccion,datos", [
    ("mensajes_soporte", {"estado": "pendiente"}),
    ("avisos_oficiales", {"estado": "pendiente"}),
    ("errores_generacion", {"fuente": "usuario_admin"}),  # sin estado = pendiente, como en el panel admin
])
def test_estado_alerta_gana_a_todo_si_hay_pendientes(db, coleccion, datos):
    db.sembrar(("usuarios", "u"), {"fecha_creacion": haceA(DIA, hours=2), "ultima_visita": haceA(DIA, minutes=1),
                                   "suscripciones": {"AGE": {**sub(), "plan_updated_at": haceA(DIA, hours=1)}}})
    db.sembrar((coleccion, "x"), datos)
    assert estado(db, DIA) == "alerta"


def test_estado_alerta_no_salta_con_asuntos_ya_resueltos(db):
    db.sembrar(("mensajes_soporte", "x"), {"estado": "resuelto"})
    db.sembrar(("errores_generacion", "y"), {"fuente": "usuario_admin", "estado": "revisado"})
    db.sembrar(("errores_generacion", "z"), {"fuente": "otra", "estado": "pendiente"})
    assert estado(db, DIA) == "reposo"


def test_estado_dormido_de_noche_en_espana_y_solo_si_no_hay_nada_mas(db):
    noche = datetime(2026, 12, 16, 1, 30)  # 02:30 en España (CET)
    assert estado(db, noche) == "dormido"
    # justo antes de las 7:00 y a las 7:00 (hora española)
    assert estado(db, datetime(2026, 12, 16, 5, 59)) == "dormido"
    assert estado(db, datetime(2026, 12, 16, 6, 0)) == "reposo"
    db.sembrar(("usuarios", "u"), {"fecha_creacion": haceA(noche, days=9), "ultima_visita": haceA(noche, minutes=10)})
    assert estado(db, noche) == "visita"


def test_dormido_respeta_el_horario_de_verano(db):
    # 14-07-2026 22:30 UTC = 00:30 en España (CEST): ya es de noche; a las 23:30 UTC del invierno sería 00:30 CET también
    assert estado(db, datetime(2026, 7, 14, 22, 30)) == "dormido"
    assert estado(db, datetime(2026, 7, 14, 21, 30)) == "reposo"  # 23:30 en España


# ---- novedades, uso, pruebas y pendientes ----
def test_nuevos_de_la_semana_la_anterior_y_altas_por_dia(db):
    for i, dias in enumerate((0, 2, 2, 6, 8, 13, 20)):
        db.sembrar(("usuarios", f"u{i}"), {"fecha_creacion": haceA(DIA, days=dias)})
    db.sembrar(("usuarios", "sin_fecha"), {})
    r = widget_stats.calcular(db, DIA)
    assert (r["nuevos_7d"], r["nuevos_7d_antes"]) == (4, 2)
    assert r["altas_14d"] == [1, 0, 0, 0, 0, 1, 0, 1, 0, 0, 0, 2, 0, 1]


def test_las_altas_por_dia_usan_el_dia_de_espana(db):
    # 15-12 a las 23:30 UTC ya es día 16 en España
    db.sembrar(("usuarios", "u"), {"fecha_creacion": datetime(2026, 12, 15, 23, 30).isoformat()})
    assert widget_stats.calcular(db, DIA)["altas_14d"][-2:] == [0, 1]


def test_tests_de_la_semana_y_registrados_que_nunca_han_hecho_uno(db):
    db.sembrar(("usuarios", "a"), {"estadisticas": {
        "AGE": {"historial_tests": [{"fecha": haceA(DIA, days=1)}, {"fecha": haceA(DIA, days=9)}]},
        "GACE": {"historial_tests": [{"fecha": haceA(DIA, days=3)}]}}})
    db.sembrar(("usuarios", "test_sin_fecha"), {"estadisticas": {"AGE": {"historial_tests": [{}]}}})
    db.sembrar(("usuarios", "vacio"), {"estadisticas": {"AGE": {"historial_tests": []}}})
    db.sembrar(("usuarios", "nada"), {})
    r = widget_stats.calcular(db, DIA)
    assert (r["tests_7d"], r["sin_test"]) == (2, 2)


def test_pruebas_que_acaban_pronto(db):
    def prueba(**kw):
        return {"plan": "gratis", "prueba_fin": (DIA + timedelta(**kw)).isoformat()}
    db.sembrar(("usuarios", "pronto"), {"suscripciones": {"AGE": prueba(days=2)}})
    db.sembrar(("usuarios", "lejos"), {"suscripciones": {"AGE": prueba(days=5)}})
    db.sembrar(("usuarios", "acabada"), {"suscripciones": {"AGE": prueba(days=-1)}})
    db.sembrar(("usuarios", "le_queda_otra"), {"suscripciones": {"AGE": prueba(days=1), "GACE": prueba(days=6)}})
    db.sembrar(("usuarios", "ya_paga"), {"suscripciones": {"AGE": prueba(days=1), "GACE": sub()}})
    assert widget_stats.calcular(db, DIA)["pruebas_acaban"] == 1


def test_pendientes_por_bandeja(db):
    db.sembrar(("avisos_oficiales", "a"), {"estado": "pendiente"})
    db.sembrar(("avisos_oficiales", "b"), {"estado": "pendiente"})
    db.sembrar(("mensajes_soporte", "c"), {"estado": "resuelto"})
    db.sembrar(("errores_generacion", "d"), {"fuente": "usuario_admin"})
    r = widget_stats.calcular(db, DIA)
    assert r["pendientes"] == {"avisos": 2, "soporte": 0, "reportes": 1} and r["estado"] == "alerta"


# ---- imágenes del panda ----
PANDAS = ["panda-alerta-poster.webp", "panda-aviso-poster.webp", "panda-dormido-poster.webp",
          "panda-registro-poster.webp", "panda-reposo-poster.webp"]


@pytest.mark.parametrize("nombre", PANDAS)
def test_las_imagenes_del_panda_se_sirven_como_webp_con_cache(client, nombre):
    r = client.get(f"/static/panda/{nombre}")
    assert r.status_code == 200
    assert r.mimetype == "image/webp"
    assert r.data[:4] == b"RIFF" and r.data[8:12] == b"WEBP"
    assert "max-age=86400" in r.headers["Cache-Control"]


VIDEOS = ["panda-alerta.webm", "panda-aviso.webm", "panda-dormido.webm", "panda-registro.webm", "panda-reposo.webm"]


@pytest.mark.parametrize("nombre", VIDEOS)
def test_los_videos_del_panda_se_sirven_como_webm(client, nombre):
    r = client.get(f"/static/panda/{nombre}")
    assert r.status_code == 200
    assert r.mimetype == "video/webm"
    assert r.data[:4] == b"\x1a\x45\xdf\xa3"  # cabecera EBML de WebM
    assert "max-age=86400" in r.headers["Cache-Control"]


def test_el_avatar_del_panda_se_sirve_como_webp(client):
    r = client.get("/static/panda/panda-avatar.webp")
    assert r.status_code == 200 and r.mimetype == "image/webp"
