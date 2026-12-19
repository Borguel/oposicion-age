"""El analizador automático de la auditoría de tests detecta lo que debe (formato, longitud, historia legislativa) y no se queja de lo correcto."""
import auditar_tests_oposiciones as a


def _p(**kw):
    base = {"pregunta": "¿Qué órgano ejerce el control de constitucionalidad?",
            "opciones": {"A": "El Tribunal de Cuentas", "B": "El Tribunal Constitucional", "C": "El Consejo de Estado", "D": "El Defensor del Pueblo"},
            "respuesta_correcta": "B",
            "explicacion": "A) Incorrecta: controla cuentas. B) Correcta: art. 161 CE. C) Incorrecta: es consultivo. D) Incorrecta: defiende derechos."}
    base.update(kw)
    return base


def test_una_pregunta_correcta_no_da_avisos():
    assert a.analizar(_p(), "AGE") == []


def test_detecta_historia_legislativa_formato_y_correcta_mas_larga():
    mala = _p(pregunta="¿Qué norma modificó el apartado 2 mediante su artículo 128.1?")
    assert any("historia_legislativa" in x for x in a.analizar(mala, "AGE"))
    tres_en_oposicion_de_cuatro = _p(opciones={"A": "a", "B": "b", "C": "c"})
    assert any("opciones" in x for x in a.analizar(tres_en_oposicion_de_cuatro, "AGE"))
    larga = _p(opciones={"A": "Uno", "B": "El Tribunal Constitucional, que además resuelve recursos de amparo y conflictos", "C": "Tres", "D": "Cuatro"})
    assert any("más larga" in x for x in a.analizar(larga, "AGE"))


def test_las_rozas_exige_tres_opciones_y_explicacion_de_tres_letras():
    p = {"pregunta": "¿Cuántos senadores?", "opciones": {"A": "Tres senadores", "B": "Cuatro senadores", "C": "Dos senadores"}, "respuesta_correcta": "B",
         "explicacion": "A) Incorrecta. B) Correcta. C) Incorrecta."}
    assert a.analizar(p, "AUXILIAR_ROZAS") == []
    assert a.analizar(p, "AGE")  # en una oposición de 4 opciones, esto es un fallo
