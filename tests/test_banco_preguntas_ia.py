"""Pruebas del repositorio interno de preguntas ya generadas y verificadas
(banco_preguntas_ia.py) -- de momento solo almacenamiento, sin ninguna
ruta pública que lo lea."""
from unittest.mock import MagicMock

from banco_preguntas_ia import coleccion_banco_preguntas, guardar_pregunta_generada


def test_coleccion_banco_preguntas_separa_por_oposicion():
    assert coleccion_banco_preguntas("AGE") == "banco_preguntas_ia_AGE"
    assert coleccion_banco_preguntas("GACE") == "banco_preguntas_ia_GACE"


def test_coleccion_banco_preguntas_oposicion_no_valida_cae_a_la_de_defecto():
    assert coleccion_banco_preguntas("NO_EXISTE") == coleccion_banco_preguntas("AGE")


def test_guardar_pregunta_generada_escribe_los_campos_esperados(db):
    pregunta = {
        "pregunta": "¿Cuál es el plazo?",
        "opciones": {"A": "10 días", "B": "20 días", "C": "1 mes", "D": "3 meses"},
        "respuesta_correcta": "A",
        "explicacion": "El artículo fija un plazo de 10 días para este trámite.",
        "tema_id": "bloque_01-tema_01",
        "tipo_pregunta": "memoria_literal",
    }
    guardar_pregunta_generada(db, "AGE", pregunta)

    guardadas = [doc.to_dict() for doc in db.collection("banco_preguntas_ia_AGE").stream()]
    assert len(guardadas) == 1
    guardada = guardadas[0]
    assert guardada["pregunta"] == pregunta["pregunta"]
    assert guardada["opciones"] == pregunta["opciones"]
    assert guardada["respuesta_correcta"] == "A"
    assert guardada["tema_id"] == "bloque_01-tema_01"
    assert guardada["clave_normalizada"] == "¿cuál es el plazo?"
    assert guardada["fecha_generacion"]


def test_guardar_pregunta_generada_no_propaga_errores_de_firestore():
    db_roto = MagicMock()
    db_roto.collection.side_effect = RuntimeError("Firestore caído")
    # No debe lanzar -- es almacenamiento auxiliar, no debe romper la
    # generación del test del usuario si Firestore falla.
    guardar_pregunta_generada(db_roto, "AGE", {"pregunta": "x"})


def _pregunta_con_fuente(texto, articulo, ficha="bloque_05-tema_07-c1"):
    return {
        "pregunta": texto,
        "opciones": {"A": "a", "B": "b", "C": "c", "D": "d"},
        "respuesta_correcta": "A", "explicacion": "x", "tema_id": "bloque_05-tema_07", "tipo_pregunta": "memoria_literal",
        "fuentes": [{"norma": "Estatuto de los Trabajadores", "articulo": articulo, "ficha": ficha}],
    }


def test_la_pregunta_guarda_de_que_norma_articulo_y_ficha_sale(db):
    from banco_preguntas_ia import guardar_pregunta_generada

    guardar_pregunta_generada(db, "GACE", _pregunta_con_fuente("¿Plazo?", "Artículo 14"))
    (g,) = [d.to_dict() for d in db.collection("banco_preguntas_ia_GACE").stream()]
    assert g["fuentes"] == [{"norma": "Estatuto de los Trabajadores", "articulo": "Artículo 14", "ficha": "bloque_05-tema_07-c1"}]
    assert g["fichas_origen"] == ["bloque_05-tema_07-c1"]


def test_solo_se_marcan_las_preguntas_del_articulo_que_cambio(db):
    from banco_preguntas_ia import guardar_pregunta_generada, marcar_preguntas_a_revisar, preguntas_a_revisar

    guardar_pregunta_generada(db, "GACE", _pregunta_con_fuente("¿Art 14?", "Artículo 14"))
    guardar_pregunta_generada(db, "GACE", _pregunta_con_fuente("¿Art 15?", "Artículo 15"))
    guardar_pregunta_generada(db, "GACE", _pregunta_con_fuente("¿Sin número?", None))
    guardar_pregunta_generada(db, "GACE", _pregunta_con_fuente("¿Otra ficha?", "Artículo 14", ficha="bloque_05-tema_08-c9"))

    marcadas = marcar_preguntas_a_revisar(db, "GACE", "bloque_05-tema_07-c1", "Artículo 14. Duración.", "Cambió el art. 14")

    assert marcadas == 2  # la del art. 14 y la que no tiene artículo identificado
    textos = {p["pregunta"] for p in preguntas_a_revisar(db)}
    assert textos == {"¿Art 14?", "¿Sin número?"}
    # No se desactivan ni se borran: siguen en el banco.
    assert len(list(db.collection("banco_preguntas_ia_GACE").stream())) == 4
    # Marcar dos veces no duplica.
    assert marcar_preguntas_a_revisar(db, "GACE", "bloque_05-tema_07-c1", "Artículo 14.", "otra vez") == 0


def test_marcar_preguntas_no_propaga_errores():
    from unittest.mock import MagicMock

    from banco_preguntas_ia import marcar_preguntas_a_revisar

    db = MagicMock()
    db.collection.side_effect = RuntimeError("firestore caído")
    assert marcar_preguntas_a_revisar(db, "GACE", "x", "Artículo 1", "m") == 0
