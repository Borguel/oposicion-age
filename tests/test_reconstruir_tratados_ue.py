import reconstruir_tratados_ue as r

ART = {"15": {"enc": [], "texto": "1. El Consejo Europeo dará a la Unión los impulsos necesarios.\n2. Estará compuesto por los Jefes de Estado."},
       "16": {"enc": ["TÍTULO III"], "texto": "El Consejo ejercerá conjuntamente con el Parlamento Europeo la función legislativa."}}


def _f(i, txt, titulo="Tratado de la Unión Europea (TUE)"):
    return {"id": i, "titulo": titulo, "texto": txt}


def test_articulos_oficiales_cargados_y_sin_ruido():
    t = r.cargar_articulos()
    assert len(t["TUE"]) == 55 and len(t["TFUE"]) == 358
    for nombre in t:
        for num, a in t[nombre].items():
            assert "/TXT" not in a["texto"] and "C 202/" not in a["texto"], (nombre, num)  # sin pies de página ni cabeceras del DOUE
    assert "se reunirá dos veces por semestre por convocatoria" in t["TUE"]["15"]["texto"]  # sin palabras partidas


def test_reconstruye_los_mismos_articulos_con_texto_limpio():
    sucio = [_f("sub_div_001", "Artículo 15\n1. El Consejo Europeo dará a la Unión los impul sos necesarios.\nES 7.6.2016 Diario Oficial de la Unión Europea C 202/23\n"),
             _f("sub_div_002", "Artículo 16\nEl Consejo ejercerá conjuntamente con el Parlamento Eu ropeo la función legislativa.")]
    acc, motivo = r.planificar_grupo(sucio, ART)
    assert motivo is None
    texto = "\n".join(a["texto"] for a in acc if "texto" in a)
    assert "impulsos" in texto and "Diario Oficial" not in texto and "TÍTULO III" in texto and "Artículo 16" in texto
    assert [(x["tipo"], x["ficha"]) for x in acc] == [("reescribir", "sub_div_001"), ("borrar", "sub_div_002")]  # caben en una ficha


def test_no_toca_lo_que_no_son_articulos_numerados_o_no_esta_en_el_oficial():
    assert r.planificar_grupo([_f("a", "PROTOCOLO (No 1)\nSobre el cometido de los Parlamentos nacionales")], ART)[1]
    assert "99" in r.planificar_grupo([_f("a", "Artículo 99\nTexto de un artículo que no existe en el oficial.")], ART)[1]


def test_trocea_en_articulos_completos():
    bloques = ["A" * 4000, "B" * 4000, "C" * 100]
    assert [len(x) for x in r.trocear(bloques, 6500)] == [4000, 4102]
