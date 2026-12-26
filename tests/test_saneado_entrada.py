"""Lo que manda el navegador se guarda solo con la forma esperada."""
from unittest.mock import patch

import pytest

import push_utils
from conftest import sembrar_usuario_activo
from gestion_cuenta import exportar_datos_usuario
from publicacion_estatica_boe import url_inap_aviso
from registro_progreso_usuario import activar_oposicion_usuario
from saneado_entrada import (
    id_seguro, imagen_segura, nombre_archivo_seguro, numero_seguro, pagina_segura, preguntas_seguras, respuestas_seguras,
    url_http_segura,
)

CABECERAS = {"Authorization": "Bearer x"}
MALA = {
    "pregunta": "¿Qué <b>dice</b> el \"artículo\" 1?",
    "opciones": {"A": "uno", "B": "dos", "<img src=x onerror=alert(1)>": "tres"},
    "respuesta_correcta": "A",
    "imagen": "x\" onerror=\"alert(1)",
    "tema_id": "bloque_01-tema_01\"><script>",
}


def _comprobar_limpia(p):
    assert set(p["opciones"]) == {"A", "B"}
    assert p["imagen"] == ""
    assert not set(p["tema_id"]) & set("<>\"")
    # El enunciado no se toca: se compara literalmente con el banco oficial.
    assert p["pregunta"] == MALA["pregunta"]


def test_preguntas_seguras_deja_igual_una_pregunta_normal():
    buena = {
        "pregunta": "P", "opciones": {"A": "a", "B": "b", "C": "c", "D": "d"}, "respuesta_correcta": "B",
        "explicacion": "Porque sí", "tema_id": "bloque_01-tema_02", "imagen": "/assets/psicotecnico-metro/gen_caras_66.png",
        "examen": "2024",
    }
    assert preguntas_seguras([buena]) == [buena]


def test_preguntas_seguras_limpia_y_conserva_las_posiciones():
    salida = preguntas_seguras([MALA, "no soy una pregunta", {"pregunta": "P2"}])
    _comprobar_limpia(salida[0])
    assert salida[1] == {} and salida[2]["pregunta"] == "P2"
    assert preguntas_seguras(None) == [] and preguntas_seguras({"a": 1}) == []
    assert len(preguntas_seguras([{}] * 5000)) == 500


@pytest.mark.parametrize("valor, esperado", [
    ("0b6e1d7e-1111-4222-8333-944455556666", True), ("t1", True), ("a/b", False), ("a\"b", False), ("", False), (None, False),
    ("x" * 81, False), (["t1"], False),
])
def test_id_seguro(valor, esperado):
    assert bool(id_seguro(valor)) is esperado


def test_otras_validaciones():
    assert nombre_archivo_seguro('tema" onmouseover="x.pdf') == "tema onmouseover=x.pdf"
    assert nombre_archivo_seguro("Año 2026 (L'Hospitalet).pdf") == "Año 2026 (L'Hospitalet).pdf"
    assert nombre_archivo_seguro(None) == "documento.pdf"
    assert pagina_segura("/test-oficial/") == "/test-oficial/"
    assert pagina_segura("//otro.com") == pagina_segura("javascript:alert(1)") == pagina_segura(None) == ""
    assert imagen_segura("/assets/../x.png") == imagen_segura("https://otro.com/a.png") == ""
    assert respuestas_seguras(["A", None, "", "<b>", 3]) == ["A", None, None, None, None]
    assert numero_seguro("<b>") == 0 and numero_seguro(12.5) == 12.5 and numero_seguro(None, None) is None
    assert url_http_segura("https://www.boe.es/a?b=1&c=2") == "https://www.boe.es/a?b=1&c=2"
    assert url_http_segura("javascript:alert(1)") == url_http_segura(None) == ""


def test_guardar_test_no_almacena_contenido_manipulado(client, db, usuario_autenticado):
    sembrar_usuario_activo(db, "u1", plan="basico")
    usuario_autenticado()
    resp = client.post("/guardar-test?oposicion=AGE", headers=CABECERAS, json={
        "contenido": [MALA], "respuestas": ["A"], "metadatos": {"tipo": "repetido\"><img>", "tiempo": "<b>"}, "test_id": "t1",
    })
    assert resp.status_code == 200
    guardado = db.leer(("usuarios", "u1", "tests", "t1"))
    _comprobar_limpia(guardado["preguntas"][0])
    assert guardado["aciertos"] == 1 and guardado["tiempo"] == 0
    assert not set(guardado["tipo"]) & set("<>\"")


def test_autosave_no_almacena_contenido_manipulado(client, db, usuario_autenticado):
    sembrar_usuario_activo(db, "u1", plan="basico")
    usuario_autenticado()
    cuerpo = {"test_id": "t1", "contenido": [MALA], "pagina_origen": "javascript:alert(1)", "respuestas_usuario": ["A"]}
    assert client.post("/autosave-test", headers=CABECERAS, json=cuerpo).status_code == 200
    guardado = db.leer(("usuarios", "u1", "tests", "t1"))
    _comprobar_limpia(guardado["contenido"][0])
    assert guardado["pagina_origen"] == "" and guardado["respuestas_usuario"] == ["A"]
    assert client.post("/autosave-test", headers=CABECERAS, json={**cuerpo, "test_id": "a\"b"}).status_code == 400


@pytest.mark.parametrize("oposicion", ["METRO", "AUXILIAR_ROZAS"])
def test_una_oposicion_privada_no_se_puede_autoactivar(client, db, usuario_autenticado, oposicion):
    db.sembrar(("usuarios", "u1"), {"suscripciones": {}})
    usuario_autenticado(email_verified=True)
    resp = client.post("/activar-oposicion", json={"oposicion": oposicion}, headers=CABECERAS)
    assert resp.status_code == 400
    assert oposicion not in (db.leer(("usuarios", "u1")).get("suscripciones") or {})


def test_la_demo_publica_no_sirve_oposiciones_privadas(client):
    with patch("blueprints.test_ia.obtener_preguntas_examenes_oficiales", return_value=[]) as banco:
        client.get("/demo/test-oficial?oposicion=METRO")
    assert banco.call_args[0][1] == "AGE"


@pytest.mark.parametrize("endpoint, valido", [
    ("https://fcm.googleapis.com/fcm/send/abc", True),
    ("https://updates.push.services.mozilla.com/wpush/v2/abc", True),
    ("https://web.push.apple.com/abc", True),
    ("https://db5p.notify.windows.com/w/?token=abc", True),
    ("http://fcm.googleapis.com/abc", False),
    ("https://169.254.169.254/latest", False),
    ("https://fcm.googleapis.com.otro.com/a", False),
    ("https://fcm.googleapis.com@otro.com/a", False),
    ("https://fcm.googleapis.com:8080/a", False),
    ("https://otro.com/#fcm.googleapis.com", False),
    (None, False),
])
def test_solo_se_admiten_servicios_push_conocidos(endpoint, valido):
    assert push_utils.endpoint_push_valido(endpoint) is valido


def test_no_se_llama_a_un_destino_push_ajeno_aunque_ya_estuviera_guardado():
    with patch.object(push_utils, "push_disponible", return_value=True), patch.object(push_utils.requests, "post") as post:
        sub = {"endpoint": "https://otro.com/a", "keys": {"p256dh": "x", "auth": "y"}}
        assert push_utils.enviar_push(sub, "t", "c") is None
    post.assert_not_called()


def test_maximo_de_suscripciones_push(db):
    db.sembrar(("usuarios", "u1"), {})
    for i in range(15):
        push_utils.guardar_suscripcion(
            db, "u1", {"endpoint": f"https://fcm.googleapis.com/{i}", "keys": {"p256dh": "x", "auth": "y"}})
    guardadas = db.leer(("usuarios", "u1"))["push_subscriptions"]
    assert len(guardadas) == 10 and guardadas[-1]["endpoint"].endswith("/14")


def test_la_marca_de_prueba_gastada_no_guarda_el_correo(db):
    activar_oposicion_usuario(db, "u1", "AGE", email="persona@example.org", email_verificado=True)
    marcas = [d.to_dict() for d in db.collection("pruebas_gratuitas_concedidas").stream()]
    assert len(marcas) == 1
    assert "persona" not in str(marcas)


def test_la_exportacion_no_incluye_notas_internas(db):
    db.sembrar(("usuarios", "u1"), {
        "nombre": "Ana", "notas_admin": "nota", "notas_lista": [{"texto": "nota", "autor": "equipo@example.org"}],
        "admin_override": {"cambio": "premium", "motivo": "m", "fecha": "f", "email_admin": "equipo@example.org"},
    })
    perfil = exportar_datos_usuario(db, "u1")["perfil"]
    assert perfil["nombre"] == "Ana" and perfil["admin_override"] == {"cambio": "premium", "motivo": "m", "fecha": "f"}
    assert "equipo@example.org" not in str(perfil) and "notas_admin" not in perfil


def test_un_aviso_no_enlaza_a_direcciones_que_no_son_web():
    assert not url_inap_aviso({"url_inap": "javascript:alert(1)"}).startswith("javascript")
