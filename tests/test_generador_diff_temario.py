"""Pruebas de generador_diff_temario.py: el mismo espíritu que
generador_preguntas_verificado.py -- generar + verificar de forma
independiente, y descartar la propuesta ENTERA (nunca "parchearla") si algo
no cuadra."""
import json
from unittest.mock import patch

from generador_diff_temario import generar_propuesta_cambio

SUBBLOQUES = [
    {"chunk_id": "c1", "titulo": "TREBEP", "texto": "El plazo para solicitarlo es de quince días hábiles desde la notificación."},
]


def _respuesta_generacion(chunk_id="c1", texto_eliminar="quince días hábiles", texto_anadir="veinte días hábiles"):
    return json.dumps({
        "chunk_id_afectado": chunk_id,
        "resumen": "El plazo pasa de quince a veinte días hábiles.",
        "texto_eliminar": texto_eliminar,
        "texto_anadir": texto_anadir,
    })


def _respuesta_verificacion(valido=True, problemas=None):
    return json.dumps({"valido": valido, "problemas": problemas or []})


def test_genera_propuesta_valida_cuando_todo_encaja():
    with patch("generador_diff_temario.call_deepseek_api", side_effect=[
        _respuesta_generacion(), _respuesta_verificacion(True),
    ]):
        propuesta = generar_propuesta_cambio("El plazo es de veinte días hábiles.", SUBBLOQUES)
    assert propuesta == {
        "chunk_id_afectado": "c1",
        "resumen": "El plazo pasa de quince a veinte días hábiles.",
        "texto_eliminar": "quince días hábiles",
        "texto_anadir": "veinte días hábiles",
        "requiere_revision": False,
    }


def test_descarta_sin_verificar_si_texto_eliminar_no_es_literal():
    # El LLM "resume" en vez de copiar textualmente -- no debe ni gastar la
    # segunda llamada de verificación.
    with patch("generador_diff_temario.call_deepseek_api", side_effect=[
        _respuesta_generacion(texto_eliminar="un plazo de dos semanas"),
    ]) as mock_llamada:
        propuesta = generar_propuesta_cambio("El plazo es de veinte días hábiles.", SUBBLOQUES)
    assert propuesta is None
    mock_llamada.assert_called_once()  # nunca llegó a la verificación


def test_descarta_si_la_verificacion_independiente_rechaza():
    with patch("generador_diff_temario.call_deepseek_api", side_effect=[
        _respuesta_generacion(), _respuesta_verificacion(False, ["texto_anadir no coincide con el texto vigente"]),
    ]):
        propuesta = generar_propuesta_cambio("El plazo es de veinte días hábiles.", SUBBLOQUES)
    assert propuesta is None


def test_descarta_si_el_chunk_afectado_no_existe_entre_los_candidatos():
    with patch("generador_diff_temario.call_deepseek_api", side_effect=[
        _respuesta_generacion(chunk_id="chunk_inventado"),
    ]):
        propuesta = generar_propuesta_cambio("El plazo es de veinte días hábiles.", SUBBLOQUES)
    assert propuesta is None


def test_sin_subbloques_candidatos_no_llama_a_deepseek():
    with patch("generador_diff_temario.call_deepseek_api") as mock_llamada:
        propuesta = generar_propuesta_cambio("texto nuevo", [])
    assert propuesta is None
    mock_llamada.assert_not_called()


def test_el_nombre_de_la_ley_llega_a_los_dos_prompts():
    with patch("generador_diff_temario.call_deepseek_api", side_effect=[
        _respuesta_generacion(), _respuesta_verificacion(True),
    ]) as mock_api:
        generar_propuesta_cambio("El plazo es de veinte días hábiles.", SUBBLOQUES, "Ley 1/2005 de prueba")
    for llamada in mock_api.call_args_list:
        contenido_usuario = llamada.kwargs["messages"][1]["content"]
        assert "Ley 1/2005 de prueba" in contenido_usuario


def test_si_el_encabezado_del_articulo_cambia_la_propuesta_requiere_revision():
    # Caso real: art. 47 de la Ley 1/2005 casado con el art. 47 (Red Natura
    # 2000) de la Ley 42/2007 que recoge el temario.
    chunk = [{"chunk_id": "c1", "titulo": "Biodiversidad",
              "texto": "Artículo 47.  Coherencia y conectividad de la Red.\nCon el fin de mejorar la coherencia ecológica."}]
    with patch("generador_diff_temario.call_deepseek_api", side_effect=[
        _respuesta_generacion(
            texto_eliminar="Artículo 47.  Coherencia y conectividad de la Red.",
            texto_anadir="Artículo 47.  Acreditación de los verificadores.",
        ),
        _respuesta_verificacion(True),
    ]):
        propuesta = generar_propuesta_cambio("Artículo 47. Acreditación de los verificadores.", chunk)
    assert propuesta["requiere_revision"] is True


def test_si_el_encabezado_no_cambia_no_requiere_revision():
    chunk = [{"chunk_id": "c1", "titulo": "ET", "texto": "Artículo 14.  Periodo de prueba.\nNo podrá exceder de seis meses."}]
    with patch("generador_diff_temario.call_deepseek_api", side_effect=[
        _respuesta_generacion(
            texto_eliminar="Artículo 14.  Periodo de prueba.\nNo podrá exceder de seis meses.",
            texto_anadir="Artículo 14. Período de prueba.\nNo podrá exceder de dos meses.",
        ),
        _respuesta_verificacion(True),
    ]):
        propuesta = generar_propuesta_cambio("Artículo 14. Período de prueba.", chunk)
    assert propuesta["requiere_revision"] is False


def test_el_motivo_del_descarte_distingue_sin_coincidencia_de_no_procesado():
    descartes = []
    with patch("generador_diff_temario.call_deepseek_api", side_effect=[_respuesta_generacion(chunk_id="")]):
        assert generar_propuesta_cambio("Artículo 21 bis.", SUBBLOQUES, "ET", descartes) is None
    assert descartes == ["sin_coincidencia"]

    descartes = []
    with patch("generador_diff_temario.call_deepseek_api", side_effect=[_respuesta_generacion(), _respuesta_verificacion(False, ["x"])]):
        assert generar_propuesta_cambio("El plazo es de veinte días hábiles.", SUBBLOQUES, "ET", descartes) is None
    assert descartes == ["no_procesado"]
