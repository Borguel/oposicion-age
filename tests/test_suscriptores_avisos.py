"""«Avísame de la convocatoria»: consentimiento, doble confirmación, baja y
envío de avisos a quien los pidió (RGPD/LSSI). Ver suscriptores_avisos.py."""
import time
from datetime import datetime, timedelta
from unittest.mock import patch

import pytest

import suscriptores_avisos as sa

EMAIL = "Persona@Example.com"
SID = sa.id_suscriptor(EMAIL)
OK = {"email": EMAIL, "oposiciones": ["GACE"], "consentimiento": True, "origen": "/oposicion-gace/"}


@pytest.fixture(autouse=True)
def _sin_brevo():
    with patch("blueprints.avisos_suscripcion.enviar_email_confirmar_avisos") as conf, \
         patch("blueprints.avisos_suscripcion.anadir_a_listas_avisos") as anadir, \
         patch("blueprints.avisos_suscripcion.quitar_de_listas_avisos") as quitar:
        sa_mocks = {"confirmar": conf, "anadir": anadir, "quitar": quitar}
        yield sa_mocks


def _doc(db):
    return db.leer((sa.COLECCION, SID))


def _suscribir(client, **cambios):
    return client.post("/avisos-convocatoria/suscribir", json={**OK, **cambios})


# ---------------------------------------------------------------- solicitud

def test_sin_consentimiento_no_se_guarda_nada(client, db, _sin_brevo):
    for valor in (False, None, "true", 1):
        r = _suscribir(client, consentimiento=valor)
        assert r.status_code == 400
    assert _doc(db) is None
    _sin_brevo["confirmar"].assert_not_called()


def test_correo_invalido_u_oposicion_desconocida_se_rechazan(client, db):
    assert _suscribir(client, email="no-es-correo").status_code == 400
    assert _suscribir(client, email="a" * 250 + "@x.com").status_code == 400
    assert _suscribir(client, oposiciones=["METRO", "OTRA"]).status_code == 400
    assert _suscribir(client, oposiciones="GACE").status_code == 400
    assert _doc(db) is None


def test_la_solicitud_queda_pendiente_con_prueba_de_consentimiento_y_sin_ip_en_claro(client, db, _sin_brevo):
    r = _suscribir(client)
    assert r.status_code == 200
    d = _doc(db)
    assert d["estado"] == "pendiente" and d["email"] == "persona@example.com" and d["oposiciones"] == ["GACE"]
    c = d["consentimiento"]
    assert c["version_texto"] == sa.VERSION_TEXTO_CONSENTIMIENTO and c["origen"] == "/oposicion-gace/"
    assert c["fecha"] and c["ip_hash"] and "127.0.0.1" not in str(d)
    destinatario, enlace = _sin_brevo["confirmar"].call_args.args
    assert destinatario == "persona@example.com" and f"e={SID}" in enlace and "/avisos-convocatoria/confirmar/" in enlace


def test_el_honeypot_responde_igual_y_no_guarda(client, db, _sin_brevo):
    r = _suscribir(client, web="http://spam")
    assert r.status_code == 200 and r.get_json()["mensaje"]
    assert _doc(db) is None
    _sin_brevo["confirmar"].assert_not_called()


def test_misma_respuesta_exista_o_no_y_sin_reenvio_en_10_minutos(client, db, _sin_brevo):
    r1 = _suscribir(client).get_json()
    r2 = _suscribir(client).get_json()
    assert r1 == r2
    assert _sin_brevo["confirmar"].call_count == 1  # el segundo intento cae en la espera


def test_ya_confirmado_no_reenvia_correo_y_responde_igual(client, db, _sin_brevo):
    _suscribir(client)
    token = sa.token_confirmacion(SID)
    client.post("/avisos-convocatoria/confirmar", json={"e": SID, "t": token})
    _sin_brevo["confirmar"].reset_mock()
    r = _suscribir(client)
    assert r.status_code == 200 and r.get_json()["mensaje"]
    _sin_brevo["confirmar"].assert_not_called()


def test_sin_secreto_configurado_no_se_envia_ningun_enlace(client, db, _sin_brevo, monkeypatch):
    monkeypatch.delenv("AVISOS_HMAC_SECRET")
    r = _suscribir(client)
    assert r.status_code == 503
    _sin_brevo["confirmar"].assert_not_called()


# ------------------------------------------------------------- confirmación

def test_confirmar_con_token_valido_activa_y_sincroniza_con_brevo(client, db, _sin_brevo):
    _suscribir(client, oposiciones=["GACE", "AGE"])
    r = client.post("/avisos-convocatoria/confirmar", json={"e": SID, "t": sa.token_confirmacion(SID)})
    assert r.status_code == 200
    d = _doc(db)
    assert d["estado"] == "confirmado" and d["fecha_confirmacion"]
    _sin_brevo["anadir"].assert_called_once_with("persona@example.com", ["AGE", "GACE"])
    # idempotente
    r2 = client.post("/avisos-convocatoria/confirmar", json={"e": SID, "t": sa.token_confirmacion(SID)})
    assert r2.status_code == 200 and r2.get_json()["estado"] == "ya_confirmada"
    assert _sin_brevo["anadir"].call_count == 1


def test_tokens_manipulados_caducados_o_de_otra_persona_no_confirman(client, db, _sin_brevo):
    _suscribir(client)
    otro = sa.id_suscriptor("otra@example.com")
    caducado = sa.token_confirmacion(SID, ahora=time.time() - 3 * 24 * 3600)
    for e, t in [(SID, "basura"), (SID, ""), (SID, caducado), (otro, sa.token_confirmacion(SID)),
                 (SID, sa.token_baja(SID)), (SID, sa.token_confirmacion(SID) + "0")]:
        r = client.post("/avisos-convocatoria/confirmar", json={"e": e, "t": t})
        assert r.status_code == 400, (e, t)
    assert _doc(db)["estado"] == "pendiente"
    _sin_brevo["anadir"].assert_not_called()


# --------------------------------------------------------------------- baja

def test_la_baja_borra_el_correo_en_claro_y_saca_de_brevo(client, db, _sin_brevo):
    _suscribir(client)
    client.post("/avisos-convocatoria/confirmar", json={"e": SID, "t": sa.token_confirmacion(SID)})
    r = client.post("/avisos-convocatoria/baja", json={"e": SID, "t": sa.token_baja(SID)})
    assert r.status_code == 200
    d = _doc(db)
    assert d["estado"] == "baja" and "email" not in d and "consentimiento" not in d
    _sin_brevo["quitar"].assert_called_once_with("persona@example.com")
    # idempotente
    assert client.post("/avisos-convocatoria/baja", json={"e": SID, "t": sa.token_baja(SID)}).status_code == 200


def test_baja_con_token_invalido_no_hace_nada(client, db, _sin_brevo):
    _suscribir(client)
    r = client.post("/avisos-convocatoria/baja", json={"e": SID, "t": "x"})
    assert r.status_code == 400 and _doc(db)["estado"] == "pendiente"
    _sin_brevo["quitar"].assert_not_called()


def test_baja_con_un_clic_de_la_cabecera_list_unsubscribe(client, db, _sin_brevo):
    _suscribir(client)
    cab = sa.cabeceras_baja_un_clic(SID)
    assert cab["List-Unsubscribe-Post"] == "List-Unsubscribe=One-Click"
    url = cab["List-Unsubscribe"].strip("<>").split("onrender.com", 1)[1]
    assert client.post(url).status_code == 200
    assert _doc(db)["estado"] == "baja"


def test_quien_se_dio_de_baja_no_recibe_avisos_hasta_confirmar_de_nuevo(client, db, _sin_brevo):
    _suscribir(client)
    client.post("/avisos-convocatoria/confirmar", json={"e": SID, "t": sa.token_confirmacion(SID)})
    client.post("/avisos-convocatoria/baja", json={"e": SID, "t": sa.token_baja(SID)})
    _suscribir(client)  # vuelve a pedirlo, aún sin confirmar
    assert _doc(db)["estado"] == "pendiente"
    assert sa.suscriptores_confirmados(db, ["GACE"]) == []


# ------------------------------------------------------- envío de los avisos

def _confirmado(db, email, oposiciones, estado="confirmado"):
    db.sembrar((sa.COLECCION, sa.id_suscriptor(email)), {"email": email, "estado": estado, "oposiciones": oposiciones})


def test_los_avisos_solo_llegan_a_confirmados_de_esa_oposicion_y_sin_duplicar_usuarios(db):
    import publicacion_estatica_boe as pub

    _confirmado(db, "gace@x.com", ["GACE"])
    _confirmado(db, "age@x.com", ["AGE"])
    _confirmado(db, "pendiente@x.com", ["GACE"], estado="pendiente")
    _confirmado(db, "baja@x.com", ["GACE"], estado="baja")
    _confirmado(db, "usuario@x.com", ["GACE"])
    db.sembrar(("usuarios", "u1"), {"email": "Usuario@x.com", "suscripciones": {"GACE": {}}})
    aviso = {"titulo": "Convocatoria", "url_boe": "https://boe", "oposiciones": ["GACE"], "tipo": "convocatoria"}

    with patch.object(pub, "enviar_email_aviso_oficial") as mock_envio:
        enviados = pub.notificar_usuarios_aviso_oficial(db, aviso)

    destinos = {c.args[0] for c in mock_envio.call_args_list}
    assert destinos == {"gace@x.com", "Usuario@x.com"}  # age, pendiente, baja y el duplicado del usuario, fuera
    assert enviados == 2
    para_suscriptor = next(c for c in mock_envio.call_args_list if c.args[0] == "gace@x.com")
    assert "/avisos-convocatoria/baja/" in para_suscriptor.kwargs["enlace_baja"]
    assert para_suscriptor.kwargs["cabeceras"]["List-Unsubscribe-Post"] == "List-Unsubscribe=One-Click"


def test_el_correo_de_aviso_incluye_baja_y_cabeceras_solo_para_suscriptores():
    import email_utils

    with patch.object(email_utils, "_enviar") as mock:
        email_utils.enviar_email_aviso_oficial("a@x.com", "T", "Convocatoria", "https://boe", "", "GACE",
                                               enlace_baja="https://web/baja", cabeceras={"List-Unsubscribe": "<x>"})
        email_utils.enviar_email_aviso_oficial("b@x.com", "T", "Convocatoria", "https://boe", "", "GACE")
    con, sin = mock.call_args_list
    assert "https://web/baja" in con.kwargs["html"] and con.kwargs["cabeceras"] == {"List-Unsubscribe": "<x>"}
    assert "Darme de baja" not in sin.kwargs["html"]


def test_el_envio_de_cabeceras_llega_a_brevo():
    import email_utils

    capturado = {}

    class R:
        status_code = 201
        text = ""

    def post(url, headers=None, json=None, timeout=None):
        capturado.update(json)
        return R()

    with patch.object(email_utils.requests, "post", post):
        email_utils._enviar("a@x.com", "prueba", asunto="s", html="<p>h</p>", cabeceras={"List-Unsubscribe": "<x>"})
    assert capturado["headers"] == {"List-Unsubscribe": "<x>"}


# ------------------------------------------------------------ mantenimiento

def test_los_pendientes_de_mas_de_7_dias_se_borran_y_los_demas_no(db):
    viejo = (datetime.utcnow() - timedelta(days=8)).isoformat()
    reciente = (datetime.utcnow() - timedelta(days=2)).isoformat()
    db.sembrar((sa.COLECCION, "viejo"), {"estado": "pendiente", "fecha_alta": viejo, "email": "v@x.com"})
    db.sembrar((sa.COLECCION, "reciente"), {"estado": "pendiente", "fecha_alta": reciente, "email": "r@x.com"})
    db.sembrar((sa.COLECCION, "conf"), {"estado": "confirmado", "fecha_alta": viejo, "email": "c@x.com"})
    assert sa.limpiar_pendientes(db) == 1
    assert db.leer((sa.COLECCION, "viejo")) is None
    assert db.leer((sa.COLECCION, "reciente")) and db.leer((sa.COLECCION, "conf"))


def test_el_informe_semanal_cuenta_los_suscriptores(db):
    import informe_semanal

    db.sembrar((sa.COLECCION, "a"), {"estado": "confirmado", "email": "a@x.com", "oposiciones": ["AGE"],
                                     "fecha_confirmacion": datetime.utcnow().isoformat()})
    _, datos = informe_semanal.construir_informe(db)
    assert any("1 confirmados (+1 esta semana)" in d for d in datos)


def test_las_listas_de_brevo_de_avisos_no_se_mezclan_con_las_de_usuarios():
    import marketing_utils as mu

    assert not set(mu.LISTAS_AVISOS_OPOSICION.values()) & set(mu.LISTAS_OPOSICION.values())
    assert mu.LISTA_AVISOS_GENERAL not in mu.LISTAS_ESTADO.values()


def test_brevo_alta_y_baja_usan_listas_propias_sin_bloquear_los_correos_transaccionales(monkeypatch):
    import marketing_utils as mu

    llamadas = []

    class R:
        status_code = 201
        text = ""

        def json(self):
            return {"lists": [], "id": 7}

        def raise_for_status(self):
            pass

    monkeypatch.setattr(mu, "_cache_listas", {})
    monkeypatch.setattr(mu.requests, "get", lambda *a, **k: R())
    monkeypatch.setattr(mu.requests, "post", lambda url, **k: (llamadas.append(("post", url, k["json"])), R())[1])
    monkeypatch.setattr(mu.requests, "put", lambda url, **k: (llamadas.append(("put", url, k["json"])), R())[1])

    mu.anadir_a_listas_avisos("a@x.com", ["GACE"])
    mu.quitar_de_listas_avisos("a@x.com")

    alta = next(l for l in llamadas if l[0] == "post" and l[1] == mu.BREVO_CONTACTS_URL)
    assert alta[2]["email"] == "a@x.com" and len(alta[2]["listIds"]) == 2
    baja = next(l for l in llamadas if l[0] == "put")
    assert baja[1].endswith("/a%40x.com") and baja[2]["unlinkListIds"] and "emailBlacklisted" not in baja[2]


# ------------------------------------------------------------ panel de admin

def _admin_headers():
    return {"Authorization": "Bearer token-admin"}


def _como_admin(permisos=None):
    from contextlib import contextmanager

    @contextmanager
    def ctx():
        datos = {"uid": "a1", "email": "admin@x.com", "admin": True} if permisos is None else {"uid": "m1", "email": "m@x.com", "permisos": permisos}
        with patch("auth_utils.firebase_auth.verify_id_token", return_value=datos):
            yield
    return ctx()


def _sembrar_panel(db):
    db.sembrar((sa.COLECCION, "c1"), {"email": "c1@x.com", "estado": "confirmado", "oposiciones": ["GACE", "AGE"],
                                      "fecha_confirmacion": "2026-12-02T10:00:00", "fecha_alta": "2026-12-02T09:00:00",
                                      "consentimiento": {"origen": "/oposicion-gace/"}})
    db.sembrar((sa.COLECCION, "p1"), {"email": "p1@x.com", "estado": "pendiente", "oposiciones": ["AUXILIAR"], "fecha_alta": "2026-12-01T09:00:00"})
    db.sembrar((sa.COLECCION, "b1"), {"estado": "baja", "fecha_baja": "2026-12-01T12:00:00"})


def test_el_panel_lista_confirmados_y_pendientes_y_solo_cuenta_las_bajas(client, db):
    _sembrar_panel(db)
    with _como_admin():
        d = client.get("/admin/api/suscriptores-avisos", headers=_admin_headers()).get_json()
    assert d["contadores"] == {"confirmado": 1, "pendiente": 1, "baja": 1}
    assert d["por_oposicion"] == {"AGE": 1, "GACE": 1, "AUXILIAR": 0, "AUXILIO_JUDICIAL": 0, "TRAMITACION_PROCESAL": 0, "GESTION_PROCESAL": 0}
    assert [f["email"] for f in d["suscriptores"]] == ["c1@x.com", "p1@x.com"]
    assert "b1" not in str(d["suscriptores"])


def test_el_panel_exige_permiso_de_usuarios(client, db):
    with _como_admin(permisos=["reportes"]):
        assert client.get("/admin/api/suscriptores-avisos", headers=_admin_headers()).status_code == 403
        assert client.get("/admin/api/suscriptores-avisos/export", headers=_admin_headers()).status_code == 403
    with _como_admin(permisos=["usuarios"]):
        assert client.get("/admin/api/suscriptores-avisos", headers=_admin_headers()).status_code == 200


def test_la_exportacion_incluye_solo_confirmados_y_queda_auditada(client, db):
    _sembrar_panel(db)
    with _como_admin():
        r = client.get("/admin/api/suscriptores-avisos/export", headers=_admin_headers())
    texto = r.get_data(as_text=True)
    assert "c1@x.com" in texto and "p1@x.com" not in texto and "GACE AGE" in texto
    assert any((d or {}).get("accion") == "suscriptores_avisos_export" for d in db.collection("admin_auditoria").stream() for d in [d.to_dict()])


def test_borrar_un_suscriptor_borra_el_correo_y_lo_saca_de_brevo(client, db):
    _sembrar_panel(db)
    with _como_admin(), patch("marketing_utils.quitar_de_listas_avisos") as quitar:
        r = client.delete("/admin/api/suscriptores-avisos/c1", headers=_admin_headers())
        r404 = client.delete("/admin/api/suscriptores-avisos/nope", headers=_admin_headers())
    assert r.status_code == 200 and r404.status_code == 404
    assert db.leer((sa.COLECCION, "c1"))["estado"] == "baja" and "email" not in db.leer((sa.COLECCION, "c1"))
    quitar.assert_called_once_with("c1@x.com")
