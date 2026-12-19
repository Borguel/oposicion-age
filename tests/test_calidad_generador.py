"""Filtros de calidad del generador de tests (auditoría de 12-2026): sin notas de historia legislativa del BOE, sin artículos
suprimidos y sin enunciados que dependen de «el artículo anterior» o preguntan por la historia legislativa."""
import random

import generador_preguntas_verificado as g


def _preg(enunciado, opciones=None):
    return {"pregunta": enunciado, "opciones": opciones or {"A": "a", "B": "b", "C": "c", "D": "d"}}


def test_defecto_remision_articulo_anterior():
    assert g._defecto_enunciado(_preg("Conforme al artículo anterior de la Ley 1/2000, ¿qué ocurre?")) == "remision_al_texto"
    assert g._defecto_enunciado(_preg("¿Qué dice el apartado siguiente?")) == "remision_al_texto"
    assert g._defecto_enunciado(_preg("Según el texto, ¿qué plazo hay?")) == "remision_al_texto"


def test_defecto_remision_en_opcion():
    assert g._defecto_enunciado(_preg("¿Qué prevé?", {"A": "Sin perjuicio del artículo anterior", "B": "b", "C": "c", "D": "d"}))


def test_texto_refundido_no_es_defecto():
    assert g._defecto_enunciado(_preg("Según el texto refundido de la Ley de Haciendas Locales, ¿qué plazo se fija?")) is None
    assert g._defecto_enunciado(_preg("Según el artículo 24 del texto articulado, ¿cuál es el plazo?")) is None


def test_defecto_historia_legislativa():
    assert g._defecto_enunciado(_preg("¿Cuál es la situación del artículo 467 tras la modificación operada por el Real Decreto-ley 6/2023?")) == "historia_legislativa"
    assert g._defecto_enunciado(_preg("¿Qué dice?", {"A": "Ref. BOE-A-2023-1", "B": "b", "C": "c", "D": "d"})) == "historia_legislativa"


def test_pregunta_normal_pasa():
    assert g._defecto_enunciado(_preg("Según el artículo 14 de la Constitución Española, ¿qué principio se reconoce?")) is None


def test_texto_util_quita_notas_y_descarta_suprimidos():
    art = ("Artículo 5. Los plazos señalados por días se contarán a partir del día siguiente a aquel en que tenga lugar la notificación "
           "o publicación del acto de que se trate.\nSe modifica el apartado 2 por el art. 128.1 del Real Decreto-ley 6/2023, de 19 de diciembre. Ref. BOE-A-2023-25758#a1-40")
    limpio = g._texto_ancla_util(art)
    assert limpio and "Ref. BOE" not in limpio and "Se modifica" not in limpio and "plazos señalados" in limpio
    assert g._texto_ancla_util("Artículo 25. (Suprimido)") is None
    assert g._texto_ancla_util("Artículo 467.\nSe deja sin contenido el artículo 467.") is None
    assert g._texto_ancla_util("Artículo 9. ") is None
    assert g._texto_ancla_util("Artículo 9. (Suprimido)") is None


def test_elegir_ancla_salta_articulos_suprimidos():
    random.seed(1)
    sub = {"etiqueta": "f1", "titulo": "Ley X", "texto": (
        "Artículo 1. Esta ley tiene por objeto regular el procedimiento administrativo común de las administraciones públicas.\n"
        "Artículo 2. (Suprimido)\n"
        "Artículo 3. Los plazos señalados por días se contarán a partir del día siguiente a la notificación del acto.\n"
        "Se modifica por el art. 3 de la Ley 1/2020. Ref. BOE-A-2020-1")}
    for _ in range(30):
        anclas = g._elegir_ancla_legal([sub], set(), False)
        assert anclas and anclas[0]["articulo"] in ("Artículo 1", "Artículo 3")
        assert "Ref. BOE" not in anclas[0]["texto_legal"]


def test_elegir_ancla_todo_suprimido_devuelve_none():
    sub = {"etiqueta": "f1", "titulo": "Ley X", "texto": "Artículo 2. (Suprimido)\nArtículo 3. (Derogado)"}
    assert g._elegir_ancla_legal([sub], set(), False) is None


def test_ancla_descriptiva_sin_articulos_sigue_funcionando():
    sub = {"etiqueta": "f1", "titulo": "Ofimática", "texto": "Word permite aplicar estilos de párrafo y crear tablas de contenido automáticas a partir de los títulos."}
    anclas = g._elegir_ancla_legal([sub], set(), False)
    assert anclas and anclas[0]["articulo"] is None
