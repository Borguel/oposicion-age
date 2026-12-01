"""Informe semanal (informe_semanal.py + POST /tareas/informe-semanal)."""
import os
from datetime import datetime, timedelta
from unittest.mock import patch

import pytest

import informe_semanal


@pytest.fixture(autouse=True)
def _sin_leyes_vigiladas_en_el_informe_de_coherencia():
    # Con una base de datos vacía, cada ley vigilada saldría como "el tema no
    # existe"; estos tests no hablan de eso.
    with patch("exportar_temario.LEYES_VIGILADAS", {}):
        yield


def _ahora(dias=0):
    return (datetime.utcnow() - timedelta(days=dias)).isoformat()


def test_sin_nada_pendiente_es_todo_en_orden(db):
    accionables, datos = informe_semanal.construir_informe(db)

    assert accionables == []
    assert any("Gasto estimado en IA" in d for d in datos)


def test_lista_lo_que_hay_que_mirar(db):
    db.sembrar(("cambios_temario_propuestos", "p1"), {"estado": "pendiente", "fecha_deteccion": _ahora()})
    db.sembrar(("cambios_temario_propuestos", "p2"), {"estado": "pendiente", "requiere_revision": True, "fecha_deteccion": _ahora()})
    db.sembrar(("cambios_temario_propuestos", "p3"), {"estado": "aprobado", "automatico": True, "fecha_revision": _ahora(2)})
    db.sembrar(("cambios_temario_propuestos", "p4"), {"estado": "aprobado", "automatico": True, "fecha_revision": _ahora(20)})
    db.sembrar(("avisos_oficiales", "a1"), {"estado": "pendiente", "titulo": "X"})
    db.sembrar(("config", "vigilancia_boe_salud"), {"dias_seguidos_con_problemas": 3, "problemas": ["BOE caído"]})
    informe_semanal.registrar_evento(db, "stripe_corregidas", 2)

    accionables, datos = informe_semanal.construir_informe(db)
    texto = " | ".join(accionables)

    assert "1 cambio(s) de temario esperan tu decisión" in texto and "revisar con cuidado" in texto
    assert "1 cambio(s) de temario pendientes de aprobar" in texto
    assert "1 aviso(s) oficial(es)" in texto
    assert "3 días con problemas" in texto
    assert "corrigió 2 suscripción(es)" in texto
    assert "Cambios de temario aplicados solos esta semana: 1." in datos  # el de hace 20 días no cuenta


def test_el_tope_de_ia_alcanzado_esta_semana_se_avisa(db):
    hoy = datetime.utcnow().strftime("%Y-%m-%d")
    db.sembrar(("config", "coste_ia_global"), {"dias": {hoy: {"coste": 31.0, "aviso_100": True}}})

    accionables, _ = informe_semanal.construir_informe(db)

    assert any("tope diario de gasto en IA" in a for a in accionables)


def test_el_endpoint_envia_el_informe_una_sola_vez_al_dia(client, db):
    with patch.dict(os.environ, {"CRON_SECRET_KEY": "secreta"}), \
         patch("blueprints.tareas_programadas.enviar_email_informe_semanal") as mock_email:
        sin_clave = client.post("/tareas/informe-semanal")
        primera = client.post("/tareas/informe-semanal", headers={"X-Cron-Key": "secreta"})
        segunda = client.post("/tareas/informe-semanal", headers={"X-Cron-Key": "secreta"})

    assert sin_clave.status_code == 401
    assert primera.status_code == 200 and primera.get_json()["accionables"] == 0
    assert "ya enviado" in segunda.get_json()["mensaje"].lower()
    assert mock_email.call_count == 1
    destinatario, accionables, datos = mock_email.call_args.args
    assert destinatario == "test@example.com" and accionables == []


def test_el_correo_distingue_todo_en_orden_de_hay_cosas_que_mirar():
    import email_utils
    from unittest.mock import MagicMock

    def _enviar(accionables):
        with patch("email_utils.requests.post", return_value=MagicMock(status_code=201, text="")) as post:
            email_utils.enviar_email_informe_semanal("a@x.com", accionables, ["Dato <b>"])
        return post.call_args.kwargs["json"]

    ok = _enviar([])
    assert "todo en orden" in ok["subject"] and "Todo en orden" in ok["htmlContent"]
    algo = _enviar(["Revisa X", "Revisa Y"])
    assert "2 cosas que mirar" in algo["subject"] and "Revisa X" in algo["htmlContent"]
    assert "Dato &lt;b&gt;" in algo["htmlContent"]  # escapado


def _pregunta_marcada(db):
    from banco_preguntas_ia import guardar_pregunta_generada, marcar_preguntas_a_revisar

    guardar_pregunta_generada(db, "GACE", {
        "pregunta": "¿Cuál es el periodo de prueba?", "opciones": {"A": "a", "B": "b", "C": "c", "D": "d"},
        "respuesta_correcta": "A", "explicacion": "x", "tema_id": "t", "tipo_pregunta": "memoria_literal",
        "fuentes": [{"norma": "ET", "articulo": "Artículo 14", "ficha": "bloque_05-tema_07-c1"}],
    })
    marcar_preguntas_a_revisar(db, "GACE", "bloque_05-tema_07-c1", "Artículo 14", "Cambió el Artículo 14 del ET")


def test_las_preguntas_marcadas_a_revisar_salen_en_el_informe_semanal(db):
    _pregunta_marcada(db)
    accionables, _ = informe_semanal.construir_informe(db)
    assert any("pregunta(s) del banco de IA" in a and "1 pregunta" in a for a in accionables)


def test_las_preguntas_marcadas_a_revisar_salen_en_pendientes(db):
    from exportar_temario import _md_pendientes

    _pregunta_marcada(db)
    md = _md_pendientes(db)[0]
    assert "Preguntas de IA a revisar (su artículo cambió): 1" in md
    assert "¿Cuál es el periodo de prueba?" in md
