import limpiar_guiones_blandos_temario as g


def test_quita_el_guion_blando_y_une_la_palabra_partida_a_fin_de_linea():
    limpio, n = g.analizar_texto("el presente artícu\u00adlo y la trami\u00ad\ntación del expediente")
    assert limpio == "el presente artículo y la tramitación del expediente" and n == 2


def test_sin_guiones_no_toca_nada_y_es_idempotente():
    t = "texto normal sin nada raro"
    assert g.analizar_texto(t) == (t, 0)
    limpio, _ = g.analizar_texto("una pala\u00adbra")
    assert g.analizar_texto(limpio) == (limpio, 0)


def test_la_comprobacion_de_seguridad_rechaza_perdidas_grandes():
    assert g.es_seguro("a" * 100, "a" * 99) and not g.es_seguro("a" * 100, "a" * 80) and not g.es_seguro("abc", "  ")
