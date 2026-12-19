"""Las Rozas: el examen real tiene 3 respuestas por pregunta (bases LI-01/2024, base 8.2). Las preguntas generadas se
reducen de 4 a 3 quitando UNA opción incorrecta ya verificada, sin perder coherencia entre letras, respuesta y explicación."""
import copy
import random

import oposiciones
import utils
from generador_preguntas_verificado import _verificar_y_aceptar_pregunta

def _explicacion(correcta):
    textos = {"A": "Incorrecta: confunde plazos.", "B": "Incorrecta: es otro órgano.", "C": "Incorrecta: no existe.", "D": "Incorrecta: lo dice otra ley."}
    textos[correcta] = "Correcta porque el art. 1 lo dice."
    return " ".join(f"{letra}) {texto}" for letra, texto in textos.items())


def _pregunta(correcta="B"):
    return {
        "pregunta": "¿Qué dice el artículo 1?",
        "opciones": {"A": "Texto A", "B": "Texto B", "C": "Texto C", "D": "Texto D"},
        "respuesta_correcta": correcta,
        "explicacion": _explicacion(correcta),
    }


def test_catalogo_num_opciones():
    assert oposiciones.num_opciones("AUXILIAR_ROZAS") == 3
    assert oposiciones.num_opciones("AGE") == oposiciones.num_opciones("GESTION_PROCESAL") == oposiciones.num_opciones(None) == 4


def test_reducir_deja_tres_opciones_con_la_correcta_y_la_explicacion_coherentes():
    for semilla in range(40):
        random.seed(semilla)
        original = _pregunta("B")
        p = utils.reducir_opciones_pregunta(copy.deepcopy(original), 3)
        assert list(p["opciones"]) == ["A", "B", "C"]
        assert p["opciones"][p["respuesta_correcta"]] == "Texto B"  # la correcta sigue siendo la misma opción
        segmentos = utils.parsear_explicacion_por_opcion(p["explicacion"], 3)
        assert set(segmentos) == {"A", "B", "C"}
        assert segmentos[p["respuesta_correcta"]].startswith("Correcta porque")  # el razonamiento de la correcta va con su letra
        # solo falta UNA opción incorrecta y nunca la correcta
        assert sum(1 for t in original["opciones"].values() if t in p["opciones"].values()) == 3


def test_reducir_y_barajar_mantienen_la_respuesta_correcta():
    for semilla in range(60):
        random.seed(semilla)
        p = utils.barajar_opciones_pregunta(utils.reducir_opciones_pregunta(_pregunta("A"), 3), 3)
        assert set(p["opciones"]) == {"A", "B", "C"}
        assert p["opciones"][p["respuesta_correcta"]] == "Texto A"
        segmentos = utils.parsear_explicacion_por_opcion(p["explicacion"], 3)
        assert segmentos and "Correcta porque el art. 1" in segmentos[p["respuesta_correcta"]]


def test_una_pregunta_sin_el_formato_esperado_se_deja_igual():
    p = _pregunta()
    p["explicacion"] = "La B es la correcta porque sí."
    assert utils.reducir_opciones_pregunta(copy.deepcopy(p), 3) == p
    q = _pregunta()
    q["opciones"].pop("D")
    assert utils.reducir_opciones_pregunta(copy.deepcopy(q), 3) == q


def test_el_generador_reduce_solo_en_las_oposiciones_de_tres_opciones(monkeypatch):
    import threading
    import generador_preguntas_verificado as gen

    monkeypatch.setattr(gen, "validar_pregunta", lambda p: True)
    monkeypatch.setattr(gen, "call_deepseek_api", lambda *a, **k: '{"valido": true}')
    for nombre in ("_prompt_verificacion", "_prompt_verificacion_normativo", "_prompt_verificacion_descriptivo"):
        monkeypatch.setattr(gen, nombre, lambda *a, **k: ("sistema", "usuario"))
    resultados = {}
    for oposicion, esperadas in (("AUXILIAR_ROZAS", 3), ("AGE", 4)):
        p = gen._verificar_y_aceptar_pregunta(
            _pregunta(), [], "tema_01", "literal", set(), threading.Lock(), None, None, {}, 1, oposicion=oposicion)
        resultados[oposicion] = None if p is None else len(p["opciones"])
    assert resultados == {"AUXILIAR_ROZAS": 3, "AGE": 4}


def test_en_las_demas_oposiciones_nunca_se_acepta_ni_se_baraja_una_pregunta_de_tres_opciones():
    """Una pregunta rara con 3 opciones o con explicación de 3 letras NO se trata como válida fuera de Las Rozas."""
    tres = {"pregunta": "x", "opciones": {"A": "a", "B": "b", "C": "c"}, "respuesta_correcta": "A", "explicacion": "A) uno. B) dos. C) tres."}
    assert utils.barajar_opciones_pregunta(copy.deepcopy(tres)) == tres  # 4 por defecto: se deja tal cual
    cuatro_con_explicacion_de_tres = _pregunta("A")
    cuatro_con_explicacion_de_tres["explicacion"] = "A) uno. B) dos. C) tres."
    barajada = utils.barajar_opciones_pregunta(copy.deepcopy(cuatro_con_explicacion_de_tres))
    assert len(barajada["opciones"]) == 4 and barajada["explicacion"] == "A) uno. B) dos. C) tres."  # sin errores ni cambios
    assert utils.parsear_explicacion_por_opcion("A) uno. B) dos. C) tres.") is None


def test_en_las_rozas_una_pregunta_que_no_se_puede_reducir_se_descarta(monkeypatch):
    import threading
    import generador_preguntas_verificado as gen

    monkeypatch.setattr(gen, "validar_pregunta", lambda p: True)
    monkeypatch.setattr(gen, "call_deepseek_api", lambda *a, **k: '{"valido": true}')
    for nombre in ("_prompt_verificacion", "_prompt_verificacion_normativo", "_prompt_verificacion_descriptivo"):
        monkeypatch.setattr(gen, nombre, lambda *a, **k: ("sistema", "usuario"))
    p = _pregunta()
    p["explicacion"] = "La B es la correcta porque sí."  # no se puede trocear por letra
    for oposicion, esperada_none in (("AUXILIAR_ROZAS", True), ("AGE", False)):
        resultado = gen._verificar_y_aceptar_pregunta(
            copy.deepcopy(p), [], "tema_01", "literal", set(), threading.Lock(), None, None, {}, 1, oposicion=oposicion)
        assert (resultado is None) is esperada_none
